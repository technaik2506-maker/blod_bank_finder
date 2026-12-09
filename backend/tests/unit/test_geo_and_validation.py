from datetime import datetime, timedelta, timezone
import math
import pytest
from pydantic import ValidationError

from app.core.constants import ALL_BLOOD_GROUPS, BloodGroup
from app.schemas.blood_bank import BloodBankCreate
from app.schemas.stock import StockItemInput, StockUpdateRequest
from app.schemas.user import StaffCreateRequest
from app.utils.geo import calculate_haversine_km, validate_coordinates
from app.utils.time import is_stock_outdated


class TestHaversine:
    def test_identical_coordinates_return_zero(self) -> None:
        assert calculate_haversine_km(18.5204, 73.8567, 18.5204, 73.8567) == 0.0

    def test_known_pune_to_mumbai_distance(self) -> None:
        # Pune (18.5204, 73.8567) to Fort Mumbai (18.9322, 72.8335) ~ 117.1 km
        dist = calculate_haversine_km(18.5204, 73.8567, 18.9322, 72.8335)
        assert 115.0 < dist < 120.0

    def test_known_equator_one_degree_longitude(self) -> None:
        # At equator, 1 degree longitude ~ 111.19 km
        dist = calculate_haversine_km(0.0, 0.0, 0.0, 1.0)
        assert 111.0 < dist < 111.5

    def test_invalid_coordinates_raise(self) -> None:
        with pytest.raises(ValueError):
            validate_coordinates(91.0, 73.0)
        with pytest.raises(ValueError):
            validate_coordinates(18.5, -181.0)
        with pytest.raises(ValueError):
            validate_coordinates(math.nan, 73.0)


class TestStockFreshness:
    def test_recent_stock_is_fresh(self) -> None:
        now = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)
        updated = now - timedelta(hours=23, minutes=59)
        assert is_stock_outdated(updated, reference_now=now) is False

    def test_older_than_24_hours_is_outdated(self) -> None:
        now = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)
        updated = now - timedelta(hours=24, seconds=1)
        assert is_stock_outdated(updated, reference_now=now) is True

    def test_none_timestamp_is_outdated(self) -> None:
        assert is_stock_outdated(None) is True

    def test_future_timestamp_beyond_skew_is_treated_as_outdated(self) -> None:
        now = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)
        future = now + timedelta(hours=2)
        assert is_stock_outdated(future, reference_now=now) is True


class TestSchemaValidation:
    def test_blood_bank_coordinate_and_phone_validation(self) -> None:
        valid = BloodBankCreate(
            name="Hope Blood Bank",
            address="12 Station Road, Pune 411001",
            phone="+91-20-5550123",
            latitude=18.52,
            longitude=73.85,
        )
        assert valid.name == "Hope Blood Bank"

        with pytest.raises(ValidationError):
            BloodBankCreate(
                name="Hope Blood Bank",
                address="12 Station Road, Pune 411001",
                phone="+91-20-5550123",
                latitude=-95.0,
                longitude=73.85,
            )

        with pytest.raises(ValidationError):
            BloodBankCreate(
                name="Hope Blood Bank",
                address="12 Station Road, Pune 411001",
                phone="bad",
                latitude=18.52,
                longitude=73.85,
            )

    def test_stock_update_validation_rejects_negative_missing_or_duplicate(self) -> None:
        with pytest.raises(ValidationError):
            StockItemInput(blood_group=BloodGroup.A_POS, units_available=-1)

        # Missing groups
        with pytest.raises(ValidationError):
            StockUpdateRequest(
                stocks=[StockItemInput(blood_group=BloodGroup.A_POS, units_available=5)]
            )

        # Duplicate group
        with pytest.raises(ValidationError):
            StockUpdateRequest(
                stocks=[
                    StockItemInput(blood_group=BloodGroup.A_POS, units_available=5)
                    for _ in ALL_BLOOD_GROUPS
                ]
            )

    def test_staff_create_username_validation(self) -> None:
        req = StaffCreateRequest(
            username="  Staff_User_01 ",
            password="StrongPassword123",
            blood_bank_id=1,
        )
        assert req.username == "staff_user_01"

        with pytest.raises(ValidationError):
            StaffCreateRequest(
                username="bad user!",
                password="StrongPassword123",
                blood_bank_id=1,
            )
