from datetime import datetime

from app.core.constants import (
    NATIONAL_EMERGENCY_NUMBER,
    PUBLIC_DISCLAIMER,
    SUPPORTED_RADII_KM,
    BloodGroup,
)
from app.core.exceptions import BadRequestError
from app.repositories.interfaces import BloodStockRepository
from app.schemas.search import (
    BloodBankSearchResponse,
    SearchOrigin,
    SearchResultBank,
)
from app.services.geocoding import GeocodingProvider
from app.utils.geo import (
    build_directions_url,
    calculate_haversine_km,
    validate_coordinates,
)
from app.utils.time import ensure_utc, is_stock_outdated, utc_now


class SearchService:
    """Geographical blood bank search business logic."""

    def __init__(
        self,
        *,
        stock_repo: BloodStockRepository,
        geocoding_provider: GeocodingProvider,
    ) -> None:
        self._stock_repo = stock_repo
        self._geocoding_provider = geocoding_provider

    def search(
        self,
        *,
        blood_group: BloodGroup,
        radius_km: int,
        latitude: float | None = None,
        longitude: float | None = None,
        location: str | None = None,
        reference_now: datetime | None = None,
    ) -> BloodBankSearchResponse:
        if radius_km not in SUPPORTED_RADII_KM:
            raise BadRequestError(
                f"radius_km must be one of {SUPPORTED_RADII_KM}.",
                error_code="INVALID_RADIUS",
            )

        has_lat = latitude is not None
        has_lng = longitude is not None
        has_location = location is not None and bool(location.strip())

        if has_lat != has_lng:
            raise BadRequestError(
                "Both latitude and longitude must be provided together.",
                error_code="INCOMPLETE_COORDINATES",
            )

        if has_lat and has_location:
            raise BadRequestError(
                "Provide either GPS coordinates (latitude and longitude) or a location string, not both.",
                error_code="CONFLICTING_LOCATION_INPUT",
            )

        if not has_lat and not has_location:
            raise BadRequestError(
                "Provide either GPS coordinates (latitude and longitude) or a city/pincode location.",
                error_code="MISSING_LOCATION_INPUT",
            )

        if has_lat and has_lng:
            assert latitude is not None and longitude is not None
            try:
                validate_coordinates(latitude, longitude)
            except ValueError as exc:
                raise BadRequestError(
                    str(exc), error_code="INVALID_COORDINATES"
                ) from exc
            origin = SearchOrigin(
                source="gps",
                query=None,
                display_name=f"GPS Location ({latitude:.4f}, {longitude:.4f})",
                latitude=latitude,
                longitude=longitude,
            )
        else:
            assert location is not None
            geocoded = self._geocoding_provider.geocode(location)
            origin = SearchOrigin(
                source="geocoded",
                query=location.strip(),
                display_name=geocoded.display_name,
                latitude=geocoded.latitude,
                longitude=geocoded.longitude,
            )

        now = reference_now or utc_now()
        candidates = self._stock_repo.get_active_positive_by_group(blood_group)

        matched: list[tuple[float, SearchResultBank]] = []
        for bank, stock in candidates:
            raw_distance_km = calculate_haversine_km(
                origin.latitude,
                origin.longitude,
                bank.latitude,
                bank.longitude,
            )
            if raw_distance_km > float(radius_km):
                continue

            stock_updated_utc = ensure_utc(stock.updated_at)
            outdated = is_stock_outdated(stock_updated_utc, reference_now=now)

            dto = SearchResultBank(
                bank_id=bank.id,
                bank_name=bank.name,
                address=bank.address,
                phone=bank.phone,
                latitude=bank.latitude,
                longitude=bank.longitude,
                blood_group=blood_group,
                units_available=stock.units_available,
                distance_km=round(raw_distance_km, 2),
                stock_updated_at=stock_updated_utc,
                is_outdated=outdated,
                directions_url=build_directions_url(
                    origin.latitude,
                    origin.longitude,
                    bank.latitude,
                    bank.longitude,
                ),
            )
            matched.append((raw_distance_km, dto))

        matched.sort(
            key=lambda item: (
                item[0],
                -item[1].units_available,
                item[1].bank_name.lower(),
            )
        )
        results = [item[1] for item in matched]

        return BloodBankSearchResponse(
            search_origin=origin,
            selected_blood_group=blood_group,
            radius_km=radius_km,
            result_count=len(results),
            disclaimer=PUBLIC_DISCLAIMER,
            emergency_number=NATIONAL_EMERGENCY_NUMBER,
            results=results,
        )
