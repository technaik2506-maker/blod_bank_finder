from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
from unittest.mock import patch

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select, text
from sqlalchemy.engine import make_url

from app.api.deps import get_app_settings, get_db_session, get_geocoding_provider_dep
from app.cli.create_admin import bootstrap_admin
from app.core.config import Settings
from app.core.constants import ALL_BLOOD_GROUPS
from app.core.exceptions import UnauthorizedError
from app.db.session import build_engine, build_session_factory
from app.main import create_app
from app.models.orm import BloodStockModel, StockUpdateLogModel
from app.repositories.memory import (
    InMemoryAuthSessionRepository,
    InMemoryBloodBankRepository,
    InMemoryDataStore,
    InMemoryUserRepository,
)
from app.repositories.sqlalchemy import SqlAlchemyUserRepository
from app.services.auth_service import AuthService
from tests.conftest import FakeGeocodingProvider

TEST_POSTGRES_URL = os.getenv("TEST_DATABASE_URL")
BACKEND_ROOT = Path(__file__).resolve().parents[2]


def _get_safe_test_pg_url() -> str:
    if not TEST_POSTGRES_URL:
        pytest.skip(
            "Live PostgreSQL server not configured (set TEST_DATABASE_URL to run)."
        )
    parsed = make_url(TEST_POSTGRES_URL)
    if "test" not in (parsed.database or "").lower():
        raise RuntimeError(
            f"Refusing to run destructive tests on non-test database '{parsed.database}'."
        )
    return TEST_POSTGRES_URL


@pytest.fixture()
def pg_phase07_client():
    pg_url = _get_safe_test_pg_url()

    cfg = Config(str(BACKEND_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_ROOT / "alembic"))
    cfg.attributes["sqlalchemy_url"] = pg_url
    command.upgrade(cfg, "head")

    settings = Settings(
        APP_ENV="test",
        REPOSITORY_BACKEND="postgresql",
        DATABASE_URL=pg_url,
        FRONTEND_ORIGINS="http://localhost:5173",
        JWT_ACCESS_SECRET="phase07_test_access_secret_key_32_plus_chars",
        JWT_REFRESH_SECRET="phase07_test_refresh_secret_key_32_plus_chars",
        LOGIN_RATE_LIMIT_MAX_ATTEMPTS=5,
        LOGIN_RATE_LIMIT_WINDOW_SECONDS=60,
    )
    engine = build_engine(settings)
    factory = build_session_factory(engine)

    with engine.begin() as conn:
        conn.execute(
            text(
                "TRUNCATE TABLE auth_sessions, stock_update_logs, blood_stock, users, blood_banks RESTART IDENTITY CASCADE"
            )
        )

    app = create_app(settings=settings)

    def override_session():
        with factory() as sess:
            yield sess

    app.dependency_overrides[get_app_settings] = lambda: settings
    app.dependency_overrides[get_db_session] = override_session
    app.dependency_overrides[get_geocoding_provider_dep] = lambda: FakeGeocodingProvider()

    with TestClient(app) as client:
        yield client, settings, factory

    app.dependency_overrides.clear()
    engine.dispose()


def _login(client: TestClient, username: str, password: str) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


class TestPhase07SecurityAndRegression:
    def test_validation_rejects_non_digit_phone_and_short_stripped_names(
        self, pg_phase07_client
    ) -> None:
        client, _settings, factory = pg_phase07_client
        with factory() as session:
            bootstrap_admin(
                username="p7_admin",
                password="AdminStrongPassword!99",
                user_repo=SqlAlchemyUserRepository(session),
            )
        headers = _login(client, "p7_admin", "AdminStrongPassword!99")

        bad_phone = client.post(
            "/api/v1/admin/blood-banks",
            headers=headers,
            json={
                "name": "Valid Bank Name",
                "address": "123 Valid Street, Pune",
                "phone": "---------",
                "latitude": 18.52,
                "longitude": 73.85,
            },
        )
        assert bad_phone.status_code == 422

        short_stripped_name = client.post(
            "/api/v1/admin/blood-banks",
            headers=headers,
            json={
                "name": "   ab   ",
                "address": "123 Valid Street, Pune",
                "phone": "+91-20-5550101",
                "latitude": 18.52,
                "longitude": 73.85,
            },
        )
        assert short_stripped_name.status_code == 422

        bad_coords = client.get(
            "/api/v1/blood-banks/search",
            params={"blood_group": "O+", "radius_km": 10, "latitude": 95, "longitude": 73.8},
        )
        assert bad_coords.status_code == 422

        bad_group = client.get(
            "/api/v1/blood-banks/search",
            params={"blood_group": "X+", "radius_km": 10, "location": "Pune"},
        )
        assert bad_group.status_code == 422

        bad_radius = client.get(
            "/api/v1/blood-banks/search",
            params={"blood_group": "O+", "radius_km": 15, "location": "Pune"},
        )
        assert bad_radius.status_code == 400
        assert bad_radius.json()["error"]["code"] == "INVALID_RADIUS"

    def test_idor_protection_deactivation_preserves_audit_and_concurrent_updates(
        self, pg_phase07_client
    ) -> None:
        client, _settings, factory = pg_phase07_client
        with factory() as session:
            bootstrap_admin(
                username="p7_admin2",
                password="AdminStrongPassword!99",
                user_repo=SqlAlchemyUserRepository(session),
            )
        admin_headers = _login(client, "p7_admin2", "AdminStrongPassword!99")

        bank_a = client.post(
            "/api/v1/admin/blood-banks",
            headers=admin_headers,
            json={
                "name": "Phase07 Bank Alpha",
                "address": "10 Alpha Street, Pune",
                "phone": "+91-20-5551101",
                "latitude": 18.521,
                "longitude": 73.857,
            },
        ).json()
        bank_b = client.post(
            "/api/v1/admin/blood-banks",
            headers=admin_headers,
            json={
                "name": "Phase07 Bank Beta",
                "address": "20 Beta Street, Pune",
                "phone": "+91-20-5552202",
                "latitude": 18.525,
                "longitude": 73.861,
            },
        ).json()

        staff_a_res = client.post(
            "/api/v1/admin/staff",
            headers=admin_headers,
            json={
                "username": "p7_staff_a",
                "password": "StaffPassword!99",
                "blood_bank_id": bank_a["id"],
            },
        )
        assert staff_a_res.status_code == 201
        assert "password_hash" not in staff_a_res.json()

        staff_b_res = client.post(
            "/api/v1/admin/staff",
            headers=admin_headers,
            json={
                "username": "p7_staff_b",
                "password": "StaffPassword!99",
                "blood_bank_id": bank_b["id"],
            },
        )
        assert staff_b_res.status_code == 201

        staff_a_headers = _login(client, "p7_staff_a", "StaffPassword!99")
        staff_b_headers = _login(client, "p7_staff_b", "StaffPassword!99")

        # IDOR attempt: Staff A injects blood_bank_id of Bank B into stock update body
        idor_payload = {
            "blood_bank_id": bank_b["id"],
            "stocks": [
                {"blood_group": g.value, "units_available": 11 if g.value == "O+" else 2}
                for g in ALL_BLOOD_GROUPS
            ],
        }
        put_res = client.put(
            "/api/v1/staff/blood-stock",
            headers=staff_a_headers,
            json=idor_payload,
        )
        assert put_res.status_code == 200
        # Server ignored injected bank_b ID and updated ONLY Staff A's bank_a
        assert put_res.json()["blood_bank"]["id"] == bank_a["id"]

        bank_b_overview = client.get(
            "/api/v1/staff/blood-stock", headers=staff_b_headers
        ).json()
        assert bank_b_overview["blood_bank"]["id"] == bank_b["id"]
        assert all(s["units_available"] == 0 for s in bank_b_overview["stocks"])

        # Concurrent stock updates on Bank A by Staff A must both record logs without corruption
        def update_bank_a(target_o_plus: int) -> int:
            payload = {
                "stocks": [
                    {
                        "blood_group": g.value,
                        "units_available": target_o_plus if g.value == "O+" else 3,
                    }
                    for g in ALL_BLOOD_GROUPS
                ]
            }
            resp = client.put(
                "/api/v1/staff/blood-stock",
                headers=staff_a_headers,
                json=payload,
            )
            return resp.status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses = list(pool.map(update_bank_a, [21, 22]))
        assert statuses == [200, 200]

        history_res = client.get("/api/v1/staff/stock-history", headers=staff_a_headers)
        assert history_res.status_code == 200
        # 1 initial IDOR-scoped update + 2 concurrent updates = 3 audit entries
        assert len(history_res.json()) == 3

        # Deactivate Bank A -> excluded from public search, BUT 8 stocks + 3 audit logs preserved!
        deact = client.patch(
            f"/api/v1/admin/blood-banks/{bank_a['id']}/deactivate",
            headers=admin_headers,
        )
        assert deact.status_code == 200
        assert deact.json()["is_active"] is False

        search_after = client.get(
            "/api/v1/blood-banks/search",
            params={"blood_group": "O+", "radius_km": 10, "location": "Pune"},
        )
        assert search_after.status_code == 200
        assert all(r["bank_id"] != bank_a["id"] for r in search_after.json()["results"])

        with factory() as session:
            stock_count = len(
                session.scalars(
                    select(BloodStockModel).where(
                        BloodStockModel.blood_bank_id == bank_a["id"]
                    )
                ).all()
            )
            log_count = len(
                session.scalars(
                    select(StockUpdateLogModel).where(
                        StockUpdateLogModel.blood_bank_id == bank_a["id"]
                    )
                ).all()
            )
            assert stock_count == 8
            assert log_count == 3

        # Future stock timestamp safety check -> treated as outdated
        with factory() as session:
            session.execute(
                text(
                    "UPDATE blood_banks SET is_active = true WHERE id = :bank_id"
                ),
                {"bank_id": bank_a["id"]},
            )
            session.execute(
                text(
                    "UPDATE blood_stock SET updated_at = :future_ts WHERE blood_bank_id = :bank_id AND blood_group = 'O+'"
                ),
                {
                    "future_ts": datetime.now(timezone.utc) + timedelta(hours=2),
                    "bank_id": bank_a["id"],
                },
            )
            session.commit()

        future_search = client.get(
            "/api/v1/blood-banks/search",
            params={"blood_group": "O+", "radius_km": 10, "location": "Pune"},
        )
        assert future_search.status_code == 200
        matched = next(
            (r for r in future_search.json()["results"] if r["bank_id"] == bank_a["id"]),
            None,
        )
        assert matched is not None
        assert matched["is_outdated"] is True

    def test_rate_limit_normalizes_username_and_cors_security_headers_hold(
        self, pg_phase07_client
    ) -> None:
        client, _settings, _factory = pg_phase07_client

        # Mixed case & whitespace variations must share a single rate-limit bucket (limit=5)
        variants = ["MixedUser", "mixeduser", " mixeduser ", "MIXEDUSER", "MixedUser "]
        for v in variants:
            res = client.post(
                "/api/v1/auth/login",
                json={"username": v, "password": "WrongPassword!1"},
            )
            assert res.status_code == 401
            assert "X-Content-Type-Options" in res.headers
            assert res.headers["X-Frame-Options"] == "DENY"

        sixth = client.post(
            "/api/v1/auth/login",
            json={"username": "mixeduser", "password": "WrongPassword!1"},
        )
        assert sixth.status_code == 429

        # Disallowed origin does not receive Access-Control-Allow-Origin
        cors_check = client.options(
            "/api/v1/health",
            headers={
                "Origin": "https://untrusted.example",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert "access-control-allow-origin" not in {
            k.lower(): v for k, v in cors_check.headers.items()
        }

    def test_auth_service_runs_password_verify_even_for_missing_user(self) -> None:
        store = InMemoryDataStore(seed_demo_data=False)
        service = AuthService(
            user_repo=InMemoryUserRepository(store),
            bank_repo=InMemoryBloodBankRepository(store),
            session_repo=InMemoryAuthSessionRepository(store),
            settings=Settings(REPOSITORY_BACKEND="memory"),
        )
        with patch("app.services.auth_service.verify_password", return_value=False) as mock_verify:
            with pytest.raises(UnauthorizedError):
                service.login(username="nonexistent_user", password="SomePassword!1")
            assert mock_verify.call_count == 1
