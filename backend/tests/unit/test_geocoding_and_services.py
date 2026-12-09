import httpx
import pytest

from app.core.constants import ALL_BLOOD_GROUPS, BloodGroup
from app.core.exceptions import (
    AmbiguousLocationError,
    BadRequestError,
    ConflictError,
    GeocodingUnavailableError,
    LocationNotFoundError,
    NotFoundError,
)
from app.schemas.blood_bank import BloodBankCreate, BloodBankUpdate
from app.schemas.stock import StockItemInput, StockUpdateRequest
from app.schemas.user import StaffCreateRequest, StaffUpdateRequest
from app.services.admin_service import AdminService
from app.services.search_service import SearchService
from app.services.stock_service import StockService
from tests.conftest import make_mock_nominatim


class TestNominatimGeocodingAdapter:
    def test_geocode_success_and_caching(self) -> None:
        call_count = 0

        def handler(_request: httpx.Request) -> httpx.Response:
            nonlocal call_count
            call_count += 1
            return httpx.Response(
                200,
                json=[
                    {
                        "lat": "18.5204",
                        "lon": "73.8567",
                        "display_name": "Pune, Maharashtra, India",
                        "importance": 0.85,
                    }
                ],
            )

        provider = make_mock_nominatim(handler)
        res1 = provider.geocode("Pune")
        res2 = provider.geocode("  pune ")

        assert res1.latitude == pytest.approx(18.5204)
        assert res2.display_name == "Pune, Maharashtra, India"
        assert call_count == 1  # Second call served from cache

    def test_geocode_no_results_raises_location_not_found(self) -> None:
        provider = make_mock_nominatim(lambda _req: httpx.Response(200, json=[]))
        with pytest.raises(LocationNotFoundError):
            provider.geocode("UnknownCityXYZ")

    def test_geocode_ambiguous_results_raise_error(self) -> None:
        def handler(_request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                json=[
                    {
                        "lat": "19.8762",
                        "lon": "75.3433",
                        "display_name": "Aurangabad, Maharashtra, India",
                        "importance": 0.65,
                    },
                    {
                        "lat": "24.7520",
                        "lon": "84.3742",
                        "display_name": "Aurangabad, Bihar, India",
                        "importance": 0.64,
                    },
                ],
            )

        provider = make_mock_nominatim(handler)
        with pytest.raises(AmbiguousLocationError) as exc_info:
            provider.geocode("Aurangabad")
        assert len(exc_info.value.details) == 2

    def test_geocode_rate_limit_or_timeout_raises_unavailable(self) -> None:
        provider_429 = make_mock_nominatim(lambda _req: httpx.Response(429))
        with pytest.raises(GeocodingUnavailableError):
            provider_429.geocode("Pune")

        def timeout_handler(_req: httpx.Request) -> httpx.Response:
            raise httpx.ReadTimeout("timed out")

        provider_timeout = make_mock_nominatim(timeout_handler)
        with pytest.raises(GeocodingUnavailableError):
            provider_timeout.geocode("Pune")


class TestSearchStockAdminServices:
    def test_search_filters_radius_zero_stock_inactive_and_sorts(
        self, search_service: SearchService
    ) -> None:
        res_10km = search_service.search(
            blood_group=BloodGroup.O_POS, radius_km=10, location="Pune"
        )
        assert res_10km.result_count == 4
        # Distance ascending
        distances = [item.distance_km for item in res_10km.results]
        assert distances == sorted(distances)
        # Inactive bank #6 never appears
        assert all(item.bank_id != 6 for item in res_10km.results)
        # Outdated bank #3 (>30h) is flagged
        westside = next(item for item in res_10km.results if item.bank_id == 3)
        assert westside.is_outdated is True

        # Expanding to 25 km includes Pimpri bank #5 (~13.6 km)
        res_25km = search_service.search(
            blood_group=BloodGroup.O_POS, radius_km=25, location="Pune"
        )
        assert res_25km.result_count == 5

        # AB- excludes bank #1 (0 units) and bank #5 (0 units)
        res_ab_neg = search_service.search(
            blood_group=BloodGroup.AB_NEG, radius_km=25, location="Pune"
        )
        assert all(item.units_available > 0 for item in res_ab_neg.results)
        assert all(item.bank_id not in (1, 5) for item in res_ab_neg.results)

    def test_search_rejects_partial_or_conflicting_location(
        self, search_service: SearchService
    ) -> None:
        with pytest.raises(BadRequestError):
            search_service.search(
                blood_group=BloodGroup.O_POS, radius_km=10, latitude=18.52
            )
        with pytest.raises(BadRequestError):
            search_service.search(
                blood_group=BloodGroup.O_POS,
                radius_km=10,
                latitude=18.52,
                longitude=73.85,
                location="Pune",
            )
        with pytest.raises(BadRequestError):
            search_service.search(blood_group=BloodGroup.O_POS, radius_km=15, location="Pune")

    def test_stock_update_and_history(
        self,
        stock_service: StockService,
        search_service: SearchService,
    ) -> None:
        payload = StockUpdateRequest(
            stocks=[
                StockItemInput(
                    blood_group=group,
                    units_available=9 if group == BloodGroup.AB_NEG else 5,
                )
                for group in ALL_BLOOD_GROUPS
            ]
        )
        updated = stock_service.update_bank_stock(1, payload, updated_by_user_id=2)
        assert updated.blood_bank.stock_last_updated_at is not None

        ab_neg = next(
            row for row in updated.stocks if row.blood_group == BloodGroup.AB_NEG
        )
        assert ab_neg.units_available == 9

        logs = stock_service.get_stock_history(1)
        assert len(logs) == 1
        assert logs[0].updated_by_username == "staff_civic_01"
        assert logs[0].old_values["AB-"] == 0
        assert logs[0].new_values["AB-"] == 9

        # Civic Care #1 should now show up in AB- search
        search_res = search_service.search(
            blood_group=BloodGroup.AB_NEG, radius_km=10, location="Pune"
        )
        assert any(item.bank_id == 1 for item in search_res.results)

    def test_admin_bank_lifecycle_and_staff_assignment(
        self,
        admin_service: AdminService,
        stock_service: StockService,
        search_service: SearchService,
    ) -> None:
        created = admin_service.create_blood_bank(
            BloodBankCreate(
                name="Deenanath Demo Bank",
                address="Erandwane, Pune 411004",
                phone="+91-20-66023000",
                latitude=18.5021,
                longitude=73.8331,
            )
        )
        assert created.is_active is True

        # Newly created bank has 8 stock rows initialized at 0
        overview = stock_service.get_bank_stock_overview(created.id)
        assert len(overview.stocks) == 8
        assert all(row.units_available == 0 for row in overview.stocks)

        # Edit bank
        edited = admin_service.update_blood_bank(
            created.id,
            BloodBankUpdate(
                name="Deenanath Updated Bank",
                address="Erandwane, Pune 411004",
                phone="+91-20-66023001",
                latitude=18.5021,
                longitude=73.8331,
                is_active=True,
            ),
        )
        assert edited.name == "Deenanath Updated Bank"

        # Deactivate bank and ensure public search excludes it even with stock
        stock_service.update_bank_stock(
            created.id,
            StockUpdateRequest(
                stocks=[
                    StockItemInput(blood_group=g, units_available=10)
                    for g in ALL_BLOOD_GROUPS
                ]
            ),
        )
        admin_service.deactivate_blood_bank(created.id)
        search_res = search_service.search(
            blood_group=BloodGroup.A_POS, radius_km=10, location="Pune"
        )
        assert all(item.bank_id != created.id for item in search_res.results)

        # Staff creation, duplicate rejection, and invalid bank rejection
        staff = admin_service.create_staff_account(
            StaffCreateRequest(
                username="staff_new_01",
                password="StrongPassword123",
                blood_bank_id=created.id,
            )
        )
        assert staff.blood_bank_id == created.id

        with pytest.raises(ConflictError):
            admin_service.create_staff_account(
                StaffCreateRequest(
                    username="staff_new_01",
                    password="StrongPassword123",
                    blood_bank_id=created.id,
                )
            )

        with pytest.raises(NotFoundError):
            admin_service.create_staff_account(
                StaffCreateRequest(
                    username="staff_bad_bank",
                    password="StrongPassword123",
                    blood_bank_id=9999,
                )
            )

        updated_staff = admin_service.update_staff_account(
            staff.id, StaffUpdateRequest(is_active=False, blood_bank_id=1)
        )
        assert updated_staff.is_active is False
        assert updated_staff.blood_bank_id == 1
