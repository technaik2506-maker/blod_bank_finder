from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field

from app.core.constants import BloodGroup


class SearchOrigin(BaseModel):
    source: Literal["gps", "geocoded"]
    query: str | None = None
    display_name: str
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)


class SearchResultBank(BaseModel):
    bank_id: int
    bank_name: str
    address: str
    phone: str
    latitude: float
    longitude: float
    blood_group: BloodGroup
    units_available: int = Field(..., gt=0)
    distance_km: float = Field(..., ge=0.0)
    stock_updated_at: datetime | None
    is_outdated: bool
    directions_url: str


class BloodBankSearchResponse(BaseModel):
    search_origin: SearchOrigin
    selected_blood_group: BloodGroup
    radius_km: int
    result_count: int
    disclaimer: str
    emergency_number: str
    results: list[SearchResultBank]
