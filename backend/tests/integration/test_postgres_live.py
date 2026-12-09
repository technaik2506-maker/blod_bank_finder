import os
from datetime import datetime, timezone
from pathlib import Path
import threading
import time

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import inspect, select, text
from sqlalchemy.engine import make_url

from app.api.deps import get_app_settings, get_db_session, get_geocoding_provider_dep
from app.core.config import Settings
from app.core.constants import ALL_BLOOD_GROUPS, BloodGroup
from app.db.session import build_engine, build_session_factory, check_database_health
from app.main import create_app
from app.models.orm import (
    BloodBankModel,
    BloodStockModel,
    StockUpdateLogModel,
)
from app.repositories.sqlalchemy import (
    SqlAlchemyBloodBankRepository,
    SqlAlchemyBloodStockRepository,
    SqlAlchemyStockUpdateLogRepository,
    SqlAlchemyUserRepository,
)
from app.schemas.blood_bank import BloodBankCreate
from app.schemas.stock import StockItemInput, StockUpdateRequest
from app.schemas.user import StaffCreateRequest
from app.services.admin_service import AdminService
from app.services.stock_service import StockService
from tests.conftest import FakeGeocodingProvider

TEST_POSTGRES_URL = os.getenv("TEST_DATABASE_URL")
BACKEND_ROOT = Path(__file__).resolve().parents[2]


def _assert_safe_test_db(url_str: str) -> None:
    parsed = make_url(url_str)
    db_name = (parsed.database or "").lower()
    if "test" not in db_name:
        raise RuntimeError(
            f"Refusing to run destructive live PostgreSQL tests against database '{parsed.database}'. "
            "Use a dedicated test database whose name includes 'test'."
        )


@pytest.fixture()
def live_postgres_env():
    if not TEST_POSTGRES_URL:
        pytest.skip(
            "Live PostgreSQL server not configured (set TEST_DATABASE_URL to run)."
        )

    _assert_safe_test_db(TEST_POSTGRES_URL)
    cfg = Config(str(BACKEND_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_ROOT / "alembic"))
    cfg.attributes["sqlalchemy_url"] = TEST_POSTGRES_URL
    command.upgrade(cfg, "head")

    settings = Settings(
        REPOSITORY_BACKEND="postgresql",
        DATABASE_URL=TEST_POSTGRES_URL,
        APP_ENV="test",
    )
    engine = build_engine(settings)
    factory = build_session_factory(engine)

    # Start each test with a clean schema state in the isolated test DB
    with engine.begin() as conn:
        conn.execute(
            text(
                "TRUNCATE TABLE stock_update_logs, blood_stock, users, blood_banks RESTART IDENTITY CASCADE"
            )
        )

    try:
        yield cfg, settings, engine, factory
    finally:
        engine.dispose()


def test_live_postgresql_schema_jsonb_transactions_locking_and_search(
    live_postgres_env, monkeypatch
) -> None:
    _cfg, settings, engine, factory = live_postgres_env

    # 1. Health check & all 4 tables exist
    ok, label = check_database_health(engine)
    assert ok is True
    assert label == "connected"

    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    assert {
        "blood_banks",
        "users",
        "blood_stock",
        "stock_update_logs",
        "alembic_version",
    }.issubset(tables)

    # Verify JSONB column types on stock_update_logs
    log_cols = {col["name"]: str(col["type"]).upper() for col in inspector.get_columns("stock_update_logs")}
    assert "JSONB" in log_cols["old_values"]
    assert "JSONB" in log_cols["new_values"]

    # 2. Create active & inactive banks (verify 8 zero-stock rows initialized), create staff, update stock + JSONB audit
    with factory() as session:
        admin_svc = AdminService(
            bank_repo=SqlAlchemyBloodBankRepository(session),
            user_repo=SqlAlchemyUserRepository(session),
        )
        stock_svc = StockService(
            bank_repo=SqlAlchemyBloodBankRepository(session),
            stock_repo=SqlAlchemyBloodStockRepository(session),
            log_repo=SqlAlchemyStockUpdateLogRepository(session),
            user_repo=SqlAlchemyUserRepository(session),
        )

        active_bank = admin_svc.create_blood_bank(
            BloodBankCreate(
                name="Live PG Active Bank",
                address="10 MG Road, Pune",
                city="Pune",
                state="Maharashtra",
                pincode="411001",
                phone="+91-20-5550901",
                latitude=18.5204,
                longitude=73.8567,
            )
        )
        inactive_bank = admin_svc.create_blood_bank(
            BloodBankCreate(
                name="Live PG Inactive Bank",
                address="22 FC Road, Pune",
                phone="+91-20-5550902",
                latitude=18.5246,
                longitude=73.8412,
            )
        )
        zero_stock_bank = admin_svc.create_blood_bank(
            BloodBankCreate(
                name="Live PG Zero Stock Bank",
                address="33 Camp, Pune",
                phone="+91-20-5550903",
                latitude=18.5167,
                longitude=73.8794,
            )
        )

        overview = stock_svc.get_bank_stock_overview(active_bank.id)
        assert len(overview.stocks) == 8
        assert all(s.units_available == 0 for s in overview.stocks)

        staff = admin_svc.create_staff_account(
            StaffCreateRequest(
                username="pg_staff_01",
                password="StrongPassword123",
                blood_bank_id=active_bank.id,
            )
        )

        updated = stock_svc.update_bank_stock(
            active_bank.id,
            StockUpdateRequest(
                stocks=[
                    StockItemInput(
                        blood_group=g,
                        units_available=15 if g == BloodGroup.O_POS else 2,
                    )
                    for g in ALL_BLOOD_GROUPS
                ]
            ),
            updated_by_user_id=staff.id,
        )
        assert updated.blood_bank.stock_last_updated_at is not None

        # Populate inactive_bank stock then deactivate it
        stock_svc.update_bank_stock(
            inactive_bank.id,
            StockUpdateRequest(
                stocks=[
                    StockItemInput(blood_group=g, units_available=10)
                    for g in ALL_BLOOD_GROUPS
                ]
            ),
        )
        admin_svc.deactivate_blood_bank(inactive_bank.id)

        # Verify JSONB audit retrieval
        logs = stock_svc.get_stock_history(active_bank.id)
        assert len(logs) == 1
        assert logs[0].updated_by_username == "pg_staff_01"
        assert logs[0].old_values["O+"] == 0
        assert logs[0].new_values["O+"] == 15

    # 3. Failed audit insertion rolls back the stock update and timestamp
    with factory() as session:
        original_add = session.add

        def fail_on_audit_log(instance):
            if isinstance(instance, StockUpdateLogModel):
                raise RuntimeError("Simulated PostgreSQL audit failure")
            return original_add(instance)

        monkeypatch.setattr(session, "add", fail_on_audit_log)
        stock_repo = SqlAlchemyBloodStockRepository(session)
        with pytest.raises(RuntimeError, match="Simulated PostgreSQL audit failure"):
            stock_repo.apply_stock_update_transaction(
                zero_stock_bank.id,
                {g: 9 for g in ALL_BLOOD_GROUPS},
                actor_user_id=None,
                now=datetime.now(timezone.utc),
            )

    with factory() as verify_session:
        zero_bank_row = verify_session.get(BloodBankModel, zero_stock_bank.id)
        assert zero_bank_row is not None
        assert zero_bank_row.stock_last_updated_at is None
        zero_stocks = verify_session.scalars(
            select(BloodStockModel).where(
                BloodStockModel.blood_bank_id == zero_stock_bank.id
            )
        ).all()
        assert all(row.units_available == 0 for row in zero_stocks)

    # 4. PostgreSQL row locking (SELECT ... FOR UPDATE) blocks concurrent writer until lock releases
    lock_acquired = threading.Event()
    second_writer_finished = threading.Event()
    writer_errors: list[Exception] = []

    def lock_holder() -> None:
        with factory() as s1:
            with s1.begin():
                s1.scalars(
                    select(BloodStockModel)
                    .where(BloodStockModel.blood_bank_id == active_bank.id)
                    .with_for_update()
                ).all()
                lock_acquired.set()
                time.sleep(0.35)

    def concurrent_writer() -> None:
        try:
            lock_acquired.wait(timeout=5.0)
            with factory() as s2:
                repo2 = SqlAlchemyBloodStockRepository(s2)
                repo2.apply_stock_update_transaction(
                    active_bank.id,
                    {
                        g: 18 if g == BloodGroup.O_POS else 2
                        for g in ALL_BLOOD_GROUPS
                    },
                    actor_user_id=staff.id,
                    now=datetime.now(timezone.utc),
                )
            second_writer_finished.set()
        except Exception as exc:  # pragma: no cover
            writer_errors.append(exc)

    t1 = threading.Thread(target=lock_holder)
    t2 = threading.Thread(target=concurrent_writer)
    t1.start()
    t2.start()
    # While t1 holds FOR UPDATE lock, t2 should still be waiting
    lock_acquired.wait(timeout=5.0)
    time.sleep(0.1)
    assert not second_writer_finished.is_set()
    t1.join(timeout=5.0)
    t2.join(timeout=5.0)
    assert not writer_errors
    assert second_writer_finished.is_set()

    # 5. Persistence across full engine dispose/reconnect + Public search endpoint verification
    engine.dispose()
    reconnected_engine = build_engine(settings)
    reconnected_factory = build_session_factory(reconnected_engine)
    try:
        app = create_app(settings=settings)

        def override_session():
            with reconnected_factory() as sess:
                yield sess

        app.dependency_overrides[get_app_settings] = lambda: settings
        app.dependency_overrides[get_db_session] = override_session
        app.dependency_overrides[get_geocoding_provider_dep] = (
            lambda: FakeGeocodingProvider()
        )

        with TestClient(app) as client:
            health_resp = client.get("/api/v1/health")
            assert health_resp.status_code == 200
            assert health_resp.json()["database"] == "connected"

            search_resp = client.get(
                "/api/v1/blood-banks/search",
                params={"blood_group": "O+", "radius_km": 10, "location": "Pune"},
            )
            assert search_resp.status_code == 200
            data = search_resp.json()
            assert data["result_count"] == 1
            assert data["results"][0]["bank_name"] == "Live PG Active Bank"
            assert data["results"][0]["units_available"] == 18
    finally:
        reconnected_engine.dispose()
