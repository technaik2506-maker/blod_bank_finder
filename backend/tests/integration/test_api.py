from fastapi.testclient import TestClient

from app.api.deps import get_current_user
from app.core.constants import ALL_BLOOD_GROUPS, UserRole
from app.models.domain import UserEntity
from app.utils.time import utc_now


class TestPublicEndpoints:
    def test_health_endpoint(self, client: TestClient) -> None:
        resp = client.get("/api/v1/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        assert data["repository"] == "in_memory_phase_03"
        assert resp.headers.get("x-content-type-options") == "nosniff"

    def test_swagger_and_redoc_available(self, client: TestClient) -> None:
        assert client.get("/docs").status_code == 200
        assert client.get("/redoc").status_code == 200
        openapi = client.get("/openapi.json")
        assert openapi.status_code == 200
        assert openapi.json()["info"]["title"] == "Blood Bank Finder API"

    def test_search_with_gps_coordinates(self, client: TestClient) -> None:
        resp = client.get(
            "/api/v1/blood-banks/search",
            params={
                "blood_group": "O+",
                "radius_km": 10,
                "latitude": 18.5204,
                "longitude": 73.8567,
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["selected_blood_group"] == "O+"
        assert body["search_origin"]["source"] == "gps"
        assert body["result_count"] == 4
        assert body["emergency_number"] == "112"
        assert len(body["results"]) == 4

    def test_search_with_city_and_pincode(self, client: TestClient) -> None:
        resp = client.get(
            "/api/v1/blood-banks/search",
            params={"blood_group": "A+", "radius_km": 5, "location": "411001"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["search_origin"]["source"] == "geocoded"
        assert all(item["distance_km"] <= 5.0 for item in body["results"])

    def test_search_empty_results(self, client: TestClient) -> None:
        resp = client.get(
            "/api/v1/blood-banks/search",
            params={"blood_group": "O+", "radius_km": 10, "location": "remote town"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["result_count"] == 0
        assert body["results"] == []

    def test_search_geocoding_failure_and_validation_errors(
        self, client: TestClient
    ) -> None:
        # Unknown city -> 404
        resp_404 = client.get(
            "/api/v1/blood-banks/search",
            params={"blood_group": "O+", "radius_km": 10, "location": "Atlantis"},
        )
        assert resp_404.status_code == 404
        assert resp_404.json()["error"]["code"] == "LOCATION_NOT_FOUND"

        # Provider down -> 503
        resp_503 = client.get(
            "/api/v1/blood-banks/search",
            params={"blood_group": "O+", "radius_km": 10, "location": "provider-down"},
        )
        assert resp_503.status_code == 503
        assert resp_503.json()["error"]["code"] == "GEOCODING_UNAVAILABLE"

        # Invalid blood group -> 422
        resp_422 = client.get(
            "/api/v1/blood-banks/search",
            params={"blood_group": "Z+", "radius_km": 10, "location": "Pune"},
        )
        assert resp_422.status_code == 422

        # Invalid radius -> 400
        resp_rad = client.get(
            "/api/v1/blood-banks/search",
            params={"blood_group": "O+", "radius_km": 15, "location": "Pune"},
        )
        assert resp_rad.status_code == 400

        # Single GPS coordinate -> 400
        resp_lat = client.get(
            "/api/v1/blood-banks/search",
            params={"blood_group": "O+", "radius_km": 10, "latitude": 18.52},
        )
        assert resp_lat.status_code == 400


class TestProtectedRouteBoundaries:
    def test_unauthenticated_staff_and_admin_routes_are_rejected(
        self, client: TestClient
    ) -> None:
        assert client.get("/api/v1/staff/blood-stock").status_code == 401
        assert client.get("/api/v1/admin/blood-banks").status_code == 401
        assert client.post("/api/v1/admin/staff", json={}).status_code == 401

    def test_role_isolation_and_staff_stock_update_wiring(
        self, client: TestClient
    ) -> None:
        now = utc_now()
        staff_user = UserEntity(
            id=2,
            username="staff_civic_01",
            role=UserRole.STAFF,
            blood_bank_id=1,
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        client.app.dependency_overrides[get_current_user] = lambda: staff_user

        # Staff cannot call admin routes -> 403
        assert client.get("/api/v1/admin/blood-banks").status_code == 403

        # Staff can read and update their assigned bank's stock
        stock_resp = client.get("/api/v1/staff/blood-stock")
        assert stock_resp.status_code == 200
        assert stock_resp.json()["blood_bank"]["id"] == 1

        update_resp = client.put(
            "/api/v1/staff/blood-stock",
            json={
                "stocks": [
                    {"blood_group": g.value, "units_available": 11}
                    for g in ALL_BLOOD_GROUPS
                ]
            },
        )
        assert update_resp.status_code == 200
        assert all(
            item["units_available"] == 11 for item in update_resp.json()["stocks"]
        )

        # Admin role override
        admin_user = UserEntity(
            id=1,
            username="admin_demo",
            role=UserRole.ADMIN,
            blood_bank_id=None,
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        client.app.dependency_overrides[get_current_user] = lambda: admin_user

        # Admin cannot call staff-only endpoint -> 403
        assert client.get("/api/v1/staff/blood-stock").status_code == 403
        assert client.get("/api/v1/admin/blood-banks").status_code == 200
