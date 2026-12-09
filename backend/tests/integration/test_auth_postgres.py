from datetime import datetime, timedelta, timezone
import logging
import os
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select, text
from sqlalchemy.engine import make_url

from app.api.deps import get_app_settings, get_db_session, get_geocoding_provider_dep
from app.cli.create_admin import bootstrap_admin
from app.core.config import Settings
from app.core.constants import ALL_BLOOD_GROUPS, BloodGroup
from app.core.security import create_refresh_token, hash_token_value
from app.db.session import build_engine, build_session_factory
from app.main import create_app
from app.models.orm import AuthSessionModel, UserModel
from app.repositories.sqlalchemy import SqlAlchemyUserRepository
from tests.conftest import FakeGeocodingProvider

TEST_POSTGRES_URL = os.getenv("TEST_DATABASE_URL")
BACKEND_ROOT = Path(__file__).resolve().parents[2]


def _get_safe_test_pg_url() -> str:
    url = TEST_POSTGRES_URL
    if not url:
        pytest.skip(
            "Live PostgreSQL server not configured (set TEST_DATABASE_URL to run)."
        )
    parsed = make_url(url)
    if "test" not in (parsed.database or "").lower():
        raise RuntimeError(
            f"Refusing to run destructive tests on non-test database '{parsed.database}'."
        )
    return url


@pytest.fixture()
def pg_auth_client():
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
        JWT_ACCESS_SECRET="pg_test_access_secret_key_at_least_32_chars_long",
        JWT_REFRESH_SECRET="pg_test_refresh_secret_key_at_least_32_chars_long",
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


def _login_and_get_headers(
    client: TestClient, username: str, password: str
) -> tuple[dict[str, str], dict, str]:
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    csrf = resp.cookies.get("csrf_token")
    assert csrf
    assert resp.cookies.get("refresh_token")
    headers = {"Authorization": f"Bearer {body['access_token']}"}
    return headers, body, csrf


class TestPhase05AuthenticationAndAuthorizationPostgres:
    def test_admin_bootstrap_cli_prevents_duplicates_and_hashes_password(
        self, pg_auth_client
    ) -> None:
        _client, _settings, factory = pg_auth_client
        raw_pw = "BootstrapAdmin#2026"

        with factory() as session:
            repo = SqlAlchemyUserRepository(session)
            admin_id = bootstrap_admin(
                username="root_admin_01",
                password=raw_pw,
                user_repo=repo,
            )
            assert admin_id > 0

            # Duplicate bootstrap prevented by default
            with pytest.raises(RuntimeError, match="already exists"):
                bootstrap_admin(
                    username="another_admin",
                    password=raw_pw,
                    user_repo=repo,
                )

            row = session.get(UserModel, admin_id)
            assert row is not None
            assert row.password_hash.startswith("$argon2id$")
            assert row.password_hash != raw_pw

    def test_full_auth_rbac_bank_isolation_refresh_rotation_and_data_protection(
        self, pg_auth_client, caplog
    ) -> None:
        caplog.set_level(logging.DEBUG)
        client, settings, factory = pg_auth_client

        admin_pw = "AdminPass#2026"
        staff_a_pw = "StaffAPass#2026"
        staff_b_pw = "StaffBPass#2026"

        with factory() as session:
            bootstrap_admin(
                username="admin_main",
                password=admin_pw,
                user_repo=SqlAlchemyUserRepository(session),
            )

        # 1. Public seeker cannot access staff or admin endpoints
        assert client.get("/api/v1/auth/me").status_code == 401
        assert client.get("/api/v1/staff/blood-stock").status_code == 401
        assert client.put("/api/v1/staff/blood-stock", json={"stocks": []}).status_code == 401
        assert client.get("/api/v1/admin/blood-banks").status_code == 401
        assert client.post("/api/v1/admin/staff", json={}).status_code == 401

        # 2. Generic login failure messages (unknown user vs wrong password identical)
        bad_user_resp = client.post(
            "/api/v1/auth/login",
            json={"username": "nobody_exists", "password": "SomePassword1"},
        )
        bad_pw_resp = client.post(
            "/api/v1/auth/login",
            json={"username": "admin_main", "password": "WrongPassword1"},
        )
        assert bad_user_resp.status_code == 401
        assert bad_pw_resp.status_code == 401
        assert bad_user_resp.json()["error"]["message"] == bad_pw_resp.json()["error"]["message"]

        # 3. Admin login & /me safe profile
        admin_headers, admin_login_body, admin_csrf = _login_and_get_headers(
            client, "admin_main", admin_pw
        )
        assert "password_hash" not in admin_login_body["user"]
        me_resp = client.get("/api/v1/auth/me", headers=admin_headers)
        assert me_resp.status_code == 200
        assert set(me_resp.json().keys()) == {
            "id",
            "username",
            "role",
            "blood_bank_id",
            "blood_bank_name",
            "is_active",
        }

        # 4. Admin creates two blood banks & two staff accounts
        bank_a = client.post(
            "/api/v1/admin/blood-banks",
            headers=admin_headers,
            json={
                "name": "Bank Alpha",
                "address": "10 Alpha Street, Pune",
                "phone": "+91-20-5551001",
                "latitude": 18.5204,
                "longitude": 73.8567,
            },
        ).json()
        bank_b = client.post(
            "/api/v1/admin/blood-banks",
            headers=admin_headers,
            json={
                "name": "Bank Beta",
                "address": "20 Beta Street, Pune",
                "phone": "+91-20-5551002",
                "latitude": 18.5300,
                "longitude": 73.8600,
            },
        ).json()

        staff_a_resp = client.post(
            "/api/v1/admin/staff",
            headers=admin_headers,
            json={
                "username": "staff_alpha",
                "password": staff_a_pw,
                "blood_bank_id": bank_a["id"],
            },
        )
        assert staff_a_resp.status_code == 201
        assert "password_hash" not in staff_a_resp.json()
        staff_a_id = staff_a_resp.json()["id"]

        staff_b_resp = client.post(
            "/api/v1/admin/staff",
            headers=admin_headers,
            json={
                "username": "staff_beta",
                "password": staff_b_pw,
                "blood_bank_id": bank_b["id"],
            },
        )
        assert staff_b_resp.status_code == 201

        # 5. Staff A logs in, updates Bank A stock, cannot access Bank B or admin endpoints
        staff_a_headers, _, staff_a_csrf = _login_and_get_headers(
            client, "staff_alpha", staff_a_pw
        )
        assert client.get("/api/v1/admin/blood-banks", headers=staff_a_headers).status_code == 403
        assert (
            client.post(
                "/api/v1/admin/staff",
                headers=staff_a_headers,
                json={"username": "x", "password": "Password123", "blood_bank_id": bank_b["id"]},
            ).status_code
            == 403
        )
        assert (
            client.patch(
                f"/api/v1/admin/blood-banks/{bank_b['id']}/deactivate",
                headers=staff_a_headers,
            ).status_code
            == 403
        )
        assert (
            client.patch(
                f"/api/v1/admin/staff/{staff_a_id}",
                headers=staff_a_headers,
                json={"blood_bank_id": bank_b["id"]},
            ).status_code
            == 403
        )

        # Even if client passes blood_bank_id=bank_b["id"] in query/body, server derives Bank A from DB
        stock_update_resp = client.put(
            f"/api/v1/staff/blood-stock?blood_bank_id={bank_b['id']}",
            headers=staff_a_headers,
            json={
                "blood_bank_id": bank_b["id"],
                "stocks": [
                    {"blood_group": g.value, "units_available": 9}
                    for g in ALL_BLOOD_GROUPS
                ],
            },
        )
        assert stock_update_resp.status_code == 200
        assert stock_update_resp.json()["blood_bank"]["id"] == bank_a["id"]

        # Verify Bank B stock remained 0 (staff A did not modify Bank B!)
        staff_b_headers, _, _ = _login_and_get_headers(
            client, "staff_beta", staff_b_pw
        )
        bank_b_stock = client.get("/api/v1/staff/blood-stock", headers=staff_b_headers)
        assert bank_b_stock.status_code == 200
        assert bank_b_stock.json()["blood_bank"]["id"] == bank_b["id"]
        assert all(s["units_available"] == 0 for s in bank_b_stock.json()["stocks"])

        # 6. Refresh token rotation, CSRF requirement, and reuse detection
        # Re-login as admin_main to get clean cookie jar on client
        _admin_h, _, csrf1 = _login_and_get_headers(client, "admin_main", admin_pw)
        refresh_cookie_1 = client.cookies.get("refresh_token")
        assert refresh_cookie_1

        # Verify raw refresh token is NOT stored in PostgreSQL auth_sessions
        with factory() as session:
            sessions = session.scalars(select(AuthSessionModel)).all()
            assert all(s.token_hash != refresh_cookie_1 for s in sessions)

        # Missing CSRF header -> 403
        assert client.post("/api/v1/auth/refresh").status_code == 403

        # Valid refresh rotates token
        ref_resp = client.post(
            "/api/v1/auth/refresh",
            headers={"X-CSRF-Token": csrf1},
        )
        assert ref_resp.status_code == 200
        csrf2 = ref_resp.cookies.get("csrf_token")
        refresh_cookie_2 = ref_resp.cookies.get("refresh_token")
        assert csrf2 and refresh_cookie_2 and refresh_cookie_2 != refresh_cookie_1

        # Replay of old refresh_cookie_1 triggers reuse detection and revokes entire family
        client.cookies.clear()
        client.cookies.set("refresh_token", refresh_cookie_1, path="/api/v1/auth")
        client.cookies.set("csrf_token", csrf2, path="/")
        reuse_resp = client.post(
            "/api/v1/auth/refresh",
            headers={"X-CSRF-Token": csrf2},
        )
        assert reuse_resp.status_code == 401
        assert reuse_resp.json()["error"]["code"] == "REFRESH_TOKEN_REUSED"

        # Now even refresh_cookie_2 in the same family is revoked!
        client.cookies.clear()
        client.cookies.set("refresh_token", refresh_cookie_2, path="/api/v1/auth")
        client.cookies.set("csrf_token", csrf2, path="/")
        revoked_family_resp = client.post(
            "/api/v1/auth/refresh",
            headers={"X-CSRF-Token": csrf2},
        )
        assert revoked_family_resp.status_code == 401

        # 7. Logout revokes session & clears cookies
        client.cookies.clear()
        _, _, csrf3 = _login_and_get_headers(client, "admin_main", admin_pw)
        refresh_cookie_3 = client.cookies.get("refresh_token")
        logout_resp = client.post(
            "/api/v1/auth/logout",
            headers={"X-CSRF-Token": csrf3},
        )
        assert logout_resp.status_code == 200
        # Trying to refresh with the logged-out refresh token fails
        client.cookies.clear()
        client.cookies.set("refresh_token", refresh_cookie_3, path="/api/v1/auth")
        client.cookies.set("csrf_token", csrf3, path="/")
        after_logout = client.post(
            "/api/v1/auth/refresh",
            headers={"X-CSRF-Token": csrf3},
        )
        assert after_logout.status_code == 401

        # 8. Inactive staff cannot authenticate and active tokens are rejected
        deactivate_staff = client.patch(
            f"/api/v1/admin/staff/{staff_a_id}",
            headers=admin_headers,
            json={"is_active": False},
        )
        assert deactivate_staff.status_code == 200
        assert deactivate_staff.json()["is_active"] is False

        inactive_login = client.post(
            "/api/v1/auth/login",
            json={"username": "staff_alpha", "password": staff_a_pw},
        )
        assert inactive_login.status_code == 403
        assert client.get("/api/v1/auth/me", headers=staff_a_headers).status_code == 403

        # 9. Expired refresh token rejected
        expired_refresh, exp_jti, _ = create_refresh_token(
            user_id=1,
            family_id="expired_fam",
            settings=settings,
            now=datetime.now(timezone.utc) - timedelta(days=10),
        )
        client.cookies.clear()
        client.cookies.set("refresh_token", expired_refresh, path="/api/v1/auth")
        client.cookies.set("csrf_token", "tok", path="/")
        expired_resp = client.post(
            "/api/v1/auth/refresh",
            headers={"X-CSRF-Token": "tok"},
        )
        assert expired_resp.status_code == 401

        # 10. Verify passwords and tokens never appeared in logs
        log_blob = "\n".join(rec.getMessage() for rec in caplog.records)
        assert admin_pw not in log_blob
        assert staff_a_pw not in log_blob
        assert staff_b_pw not in log_blob
        assert admin_login_body["access_token"] not in log_blob
        assert refresh_cookie_1 not in log_blob

    def test_login_rate_limiting_returns_429(self, pg_auth_client) -> None:
        client, _settings, _factory = pg_auth_client
        for _ in range(5):
            r = client.post(
                "/api/v1/auth/login",
                json={"username": "rate_target", "password": "BadPassword1"},
            )
            assert r.status_code == 401

        blocked = client.post(
            "/api/v1/auth/login",
            json={"username": "rate_target", "password": "BadPassword1"},
        )
        assert blocked.status_code == 429
        assert blocked.json()["error"]["code"] == "RATE_LIMIT_EXCEEDED"
