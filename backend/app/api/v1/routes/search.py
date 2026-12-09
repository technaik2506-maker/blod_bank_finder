from fastapi import APIRouter, Depends, Query

from app.api.deps import get_search_service
from app.core.constants import DEFAULT_RADIUS_KM, BloodGroup
from app.schemas.search import BloodBankSearchResponse
from app.services.search_service import SearchService

router = APIRouter(prefix="/blood-banks", tags=["Public Search"])


@router.get(
    "/search",
    response_model=BloodBankSearchResponse,
    summary="Search Nearby Blood Banks",
    description=(
        "Public endpoint locating active blood banks with available stock for a "
        "requested blood group within 5, 10, or 25 km using GPS coordinates or city/pincode."
    ),
)
def search_blood_banks(
    blood_group: BloodGroup = Query(..., description="Required blood group (A+..O-)."),
    radius_km: int = Query(
        DEFAULT_RADIUS_KM,
        description="Search radius in kilometers (must be 5, 10, or 25).",
    ),
    latitude: float | None = Query(
        default=None,
        ge=-90.0,
        le=90.0,
        description="GPS latitude (-90 to 90). Must be paired with longitude.",
    ),
    longitude: float | None = Query(
        default=None,
        ge=-180.0,
        le=180.0,
        description="GPS longitude (-180 to 180). Must be paired with latitude.",
    ),
    location: str | None = Query(
        default=None,
        min_length=2,
        max_length=120,
        description="City name or pincode (mutually exclusive with GPS coordinates).",
    ),
    search_service: SearchService = Depends(get_search_service),
) -> BloodBankSearchResponse:
    return search_service.search(
        blood_group=blood_group,
        radius_km=radius_km,
        latitude=latitude,
        longitude=longitude,
        location=location,
    )
