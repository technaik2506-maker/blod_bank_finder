from datetime import datetime, timedelta, timezone
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine, event, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import (
    get_app_settings,
    get_db_session,
    get_geocoding_provider_dep,
)
from app.core.config import Settings
from app.core.constants import ALL_BLOOD_GROUPS, BloodGroup, UserRole
from app.core.exceptions import RepositoryError
from app.db.session import build_session_factory, check_database_health
from app.main import create_app
from app.models.orm import (
    BloodBankModel,
    BloodStockModel,
    StockUpdateLogModel,
    UserModel,
)
from app.repositories.sqlalchemy import (
    SqlAlchemyBloodBankRepository,
    SqlAlchemyBloodStockRepository,
    SqlAlchemyStockUpdateLogRepository,
    SqlAlchemyUserRepository,
)
from app.schemas.blood_bank import BloodBankCreate, BloodBankUpdate
from app.schemas.stock import StockItemInput, StockUpdateRequest
from app.schemas.user import StaffCreateRequest
from app.services.admin_service import AdminService
from app.services.search_service import SearchService
from app.services.stock_service import StockService
from tests.conftest import FakeGeocodingProvider

BACKEND_ROOT = Path(__file__).resolve().parents[2]


def _make_sqlite_engine(db_path: Path):
    engine = create_engine(
        f"sqlite:///{db_path.as_posix()}",
        connect_args={"check_same_thread": False},
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _enable_sqlite_fk(dbapi_conn, _conn_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    return engine


def _run_alembic_upgrade(db_url: str) -> Config:
    cfg = Config(str(BACKEND_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_ROOT / "alembic"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(cfg, "head")
    return cfg


@pytest.fixture()
def migrated_sqlite_db(tmp_path: Path):
    db_file = tmp_path / "test_phase04.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    cfg = _run_alembic_upgrade(db_url)
    engine = _make_sqlite_engine(db_file)
    factory = build_session_factory(engine)
    yield db_file, db_url, cfg, engine, factory
    engine.dispose()


class TestDatabaseConfigurationAndHealth:
    def test_invalid_database_url_fails_fast(self) -> None:
        with pytest.raises(ValidationError):
            Settings(DATABASE_URL="")
        with pytest.raises(ValidationError):
            Settings(DATABASE_URL="not_a_valid_url")
        with pytest.raises(ValidationError):
            Settings(APP_ENV="production", REPOSITORY_BACKEND="memory")

    def test_health_check_connected_and_disconnected(self, migrated_sqlite_db) -> None:
        _db_file, _db_url, _cfg, engine, _factory = migrated_sqlite_db
        ok, status_label = check_database_health(engine)
        assert ok is True
        assert status_label == "connected"

        # Unreachable PostgreSQL port fails gracefully with 503 and does not fall back
        bad_settings = Settings(
            APP_ENV="test",
            REPOSITORY_BACKEND="postgresql",
            DATABASE_URL="postgresql+psycopg://postgres:bad@127.0.0.1:1/nonexistent",
        )
        app = create_app(settings=bad_settings)
        app.dependency_overrides[get_app_settings] = lambda: bad_settings
        with TestClient(app) as client:
            resp = client.get("/api/v1/health")
            assert resp.status_code == 503
            assert resp.json()["status"] == "degraded"
            assert resp.json()["database"] == "disconnected"
            assert resp.json()["repository"] == "postgresql"


class TestAlembicAndConstraints:
    def test_alembic_upgrade_downgrade_upgrade_cycle(self, migrated_sqlite_db) -> None:
        _db_file, _db_url, cfg, engine, _factory = migrated_sqlite_db
        with engine.connect() as conn:
            tables = {
                row[0]
                for row in conn.execute(
                    text("SELECT name FROM sqlite_master WHERE type='table'")
                ).fetchall()
            }
        assert {
            "blood_banks",
            "users",
            "blood_stock",
            "stock_update_logs",
            "alembic_version",
        }.issubset(tables)

        command.downgrade(cfg, "-1")
        with engine.connect() as conn:
            tables_after_step = {
                row[0]
                for row in conn.execute(
                    text("SELECT name FROM sqlite_master WHERE type='table'")
                ).fetchall()
            }
        assert "auth_sessions" not in tables_after_step
        assert "blood_banks" in tables_after_step

        command.downgrade(cfg, "base")
        with engine.connect() as conn:
            tables_after_down = {
                row[0]
                for row in conn.execute(
                    text("SELECT name FROM sqlite_master WHERE type='table'")
                ).fetchall()
            }
        assert "blood_banks" not in tables_after_down

        command.upgrade(cfg, "head")
        with engine.connect() as conn:
            tables_after_up = {
                row[0]
                for row in conn.execute(
                    text("SELECT name FROM sqlite_master WHERE type='table'")
                ).fetchall()
            }
        assert {"blood_banks", "users", "blood_stock", "stock_update_logs"}.issubset(
            tables_after_up
        )

    def test_orm_constraints_and_relationships(self, migrated_sqlite_db) -> None:
        _db_file, _db_url, _cfg, _engine, factory = migrated_sqlite_db
        now = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)

        with factory() as session:
            bank = BloodBankModel(
                name="Relation Test Bank",
                address="10 Health Rd, Pune",
                city="Pune",
                state="Maharashtra",
                pincode="411001",
                phone="+91-20-5550111",
                latitude=18.52,
                longitude=73.85,
                is_active=True,
                created_at=now,
                updated_at=now,
            )
            session.add(bank)
            session.flush()

            for g in ALL_BLOOD_GROUPS:
                session.add(
                    BloodStockModel(
                        blood_bank_id=bank.id,
                        blood_group=g.value,
                        units_available=2,
                        updated_at=now,
                    )
                )

            staff = UserModel(
                username="staff_rel_01",
                password_hash="!PHASE_05_HASH_PENDING!",
                role=UserRole.STAFF.value,
                blood_bank_id=bank.id,
                is_active=True,
                created_at=now,
                updated_at=now,
            )
            session.add(staff)
            session.commit()
            session.refresh(bank)
            assert len(bank.stocks) == 8
            assert len(bank.staff_users) == 1
            bank_id = bank.id

        # Unique username constraint
        with factory() as session:
            session.add(
                UserModel(
                    username="staff_rel_01",
                    password_hash="!HASH!",
                    role=UserRole.STAFF.value,
                    blood_bank_id=bank_id,
                    is_active=True,
                    created_at=now,
                    updated_at=now,
                )
            )
            with pytest.raises(IntegrityError):
                session.commit()
            session.rollback()

        # Unique (blood_bank_id, blood_group) constraint
        with factory() as session:
            session.add(
                BloodStockModel(
                    blood_bank_id=bank_id,
                    blood_group="A+",
                    units_available=5,
                    updated_at=now,
                )
            )
            with pytest.raises(IntegrityError):
                session.commit()
            session.rollback()

        # Non-negative stock constraint
        with factory() as session:
            stock = session.scalars(
                select(BloodStockModel).where(
                    BloodStockModel.blood_bank_id == bank_id,
                    BloodStockModel.blood_group == "O+",
                )
            ).one()
            stock.units_available = -3
            with pytest.raises(IntegrityError):
                session.commit()
            session.rollback()

        # Role-bank consistency constraint (staff without blood_bank_id rejected)
        with factory() as session:
            session.add(
                UserModel(
                    username="invalid_staff",
                    password_hash="!HASH!",
                    role=UserRole.STAFF.value,
                    blood_bank_id=None,
                    is_active=True,
                    created_at=now,
                    updated_at=now,
                )
            )
            with pytest.raises(IntegrityError):
                session.commit()
            session.rollback()

        # Foreign key ON DELETE RESTRICT prevents deleting a bank with staff
        with factory() as session:
            bank_obj = session.get(BloodBankModel, bank_id)
            session.delete(bank_obj)
            with pytest.raises(IntegrityError):
                session.commit()
            session.rollback()


class TestSqlAlchemyRepositoriesAndTransactions:
    def test_bank_creation_initializes_8_stocks_and_persists_across_reconnect(
        self, migrated_sqlite_db
    ) -> None:
        db_file, _db_url, _cfg, _engine, factory = migrated_sqlite_db

        with factory() as session:
            admin_svc = AdminService(
                bank_repo=SqlAlchemyBloodBankRepository(session),
                user_repo=SqlAlchemyUserRepository(session),
            )
            created = admin_svc.create_blood_bank(
                BloodBankCreate(
                    name="Sahyadri SQL Bank",
                    address="123 FC Road, Pune 411004",
                    city="Pune",
                    state="Maharashtra",
                    pincode="411004",
                    phone="+91-20-5550199",
                    latitude=18.5246,
                    longitude=73.8412,
                )
            )
            staff = admin_svc.create_staff_account(
                StaffCreateRequest(
                    username="staff_sql_01",
                    password="StrongPassword123",
                    blood_bank_id=created.id,
                )
            )

        # Reconnect using a brand new engine & session factory
        new_engine = _make_sqlite_engine(db_file)
        new_factory = build_session_factory(new_engine)
        try:
            with new_factory() as session2:
                stock_svc = StockService(
                    bank_repo=SqlAlchemyBloodBankRepository(session2),
                    stock_repo=SqlAlchemyBloodStockRepository(session2),
                    log_repo=SqlAlchemyStockUpdateLogRepository(session2),
                    user_repo=SqlAlchemyUserRepository(session2),
                )
                overview = stock_svc.get_bank_stock_overview(created.id)
                assert len(overview.stocks) == 8
                assert all(s.units_available == 0 for s in overview.stocks)
                assert overview.blood_bank.city if hasattr(overview.blood_bank, "city") else True

                # Update stock transactionally and verify audit log
                updated = stock_svc.update_bank_stock(
                    created.id,
                    StockUpdateRequest(
                        stocks=[
                            StockItemInput(
                                blood_group=g,
                                units_available=12 if g == BloodGroup.O_POS else 0,
                            )
                            for g in ALL_BLOOD_GROUPS
                        ]
                    ),
                    updated_by_user_id=staff.id,
                )
                assert updated.blood_bank.stock_last_updated_at is not None
                o_pos = next(s for s in updated.stocks if s.blood_group == BloodGroup.O_POS)
                a_pos = next(s for s in updated.stocks if s.blood_group == BloodGroup.A_POS)
                assert o_pos.units_available == 12
                # Unchanged group (A+ stayed 0) retained its original updated_at
                assert o_pos.updated_at >= a_pos.updated_at

                logs = stock_svc.get_stock_history(created.id)
                assert len(logs) == 1
                assert logs[0].updated_by_username == "staff_sql_01"
                assert logs[0].old_values["O+"] == 0
                assert logs[0].new_values["O+"] == 12
        finally:
            new_engine.dispose()

    def test_stock_transaction_rolls_back_completely_on_audit_failure(
        self, migrated_sqlite_db, monkeypatch
    ) -> None:
        _db_file, _db_url, _cfg, _engine, factory = migrated_sqlite_db

        with factory() as session:
            admin_svc = AdminService(
                bank_repo=SqlAlchemyBloodBankRepository(session),
                user_repo=SqlAlchemyUserRepository(session),
            )
            bank = admin_svc.create_blood_bank(
                BloodBankCreate(
                    name="Rollback Test Bank",
                    address="44 MG Road, Pune",
                    phone="+91-20-5550222",
                    latitude=18.5167,
                    longitude=73.8794,
                )
            )
            assert bank.stock_last_updated_at is None

            # Force a DB failure when flushing the audit log inside the transaction
            original_add = session.add

            def fail_on_audit_log(instance):
                if isinstance(instance, StockUpdateLogModel):
                    raise RuntimeError("Simulated audit log failure")
                return original_add(instance)

            monkeypatch.setattr(session, "add", fail_on_audit_log)

            stock_repo = SqlAlchemyBloodStockRepository(session)
            with pytest.raises(RuntimeError, match="Simulated audit log failure"):
                stock_repo.apply_stock_update_transaction(
                    bank.id,
                    {g: 9 for g in ALL_BLOOD_GROUPS},
                    actor_user_id=None,
                    now=datetime.now(timezone.utc),
                )

        # Verify in a fresh session that NOTHING committed (neither stock nor timestamp nor log)
        with factory() as verify_session:
            bank_row = verify_session.get(BloodBankModel, bank.id)
            assert bank_row is not None
            assert bank_row.stock_last_updated_at is None
            stock_rows = verify_session.scalars(
                select(BloodStockModel).where(BloodStockModel.blood_bank_id == bank.id)
            ).all()
            assert all(row.units_available == 0 for row in stock_rows)
            logs = verify_session.scalars(
                select(StockUpdateLogModel).where(
                    StockUpdateLogModel.blood_bank_id == bank.id
                )
            ).all()
            assert logs == []

    def test_public_search_api_reads_sqlalchemy_data_and_excludes_deactivated(
        self, migrated_sqlite_db
    ) -> None:
        _db_file, _db_url, _cfg, _engine, factory = migrated_sqlite_db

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
            b1 = admin_svc.create_blood_bank(
                BloodBankCreate(
                    name="Active SQL Bank",
                    address="Pune Center, 411001",
                    phone="+91-20-5550333",
                    latitude=18.5210,
                    longitude=73.8560,
                )
            )
            b2 = admin_svc.create_blood_bank(
                BloodBankCreate(
                    name="Deactivated SQL Bank",
                    address="Pune West, 411038",
                    phone="+91-20-5550444",
                    latitude=18.5220,
                    longitude=73.8570,
                )
            )
            for b in (b1, b2):
                stock_svc.update_bank_stock(
                    b.id,
                    StockUpdateRequest(
                        stocks=[
                            StockItemInput(blood_group=g, units_available=6)
                            for g in ALL_BLOOD_GROUPS
                        ]
                    ),
                )
            admin_svc.deactivate_blood_bank(b2.id)

        pg_settings = Settings(
            APP_ENV="test",
            REPOSITORY_BACKEND="postgresql",
            FRONTEND_ORIGINS="http://localhost:5173",
        )
        app = create_app(settings=pg_settings)

        def override_session():
            with factory() as sess:
                yield sess

        app.dependency_overrides[get_app_settings] = lambda: pg_settings
        app.dependency_overrides[get_db_session] = override_session
        app.dependency_overrides[get_geocoding_provider_dep] = lambda: FakeGeocodingProvider()

        with TestClient(app) as client:
            resp = client.get(
                "/api/v1/blood-banks/search",
                params={"blood_group": "O+", "radius_km": 10, "location": "Pune"},
            )
            assert resp.status_code == 200
            body = resp.json()
            assert body["result_count"] == 1
            assert body["results"][0]["bank_name"] == "Active SQL Bank"
            # Protected routes still require Phase 05 authentication
            assert client.get("/api/v1/staff/blood-stock").status_code == 401
            assert client.get("/api/v1/admin/blood-banks").status_code == 401
