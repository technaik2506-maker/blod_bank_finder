import re
from datetime import datetime
from pydantic import BaseModel, Field, field_validator

PHONE_PATTERN = re.compile(r"^[+\d\s()-]{7,20}$")


class BloodBankBase(BaseModel):
    name: str = Field(..., min_length=3, max_length=150)
    address: str = Field(..., min_length=8, max_length=500)
    city: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    pincode: str | None = Field(default=None, max_length=20)
    phone: str = Field(..., min_length=7, max_length=20)
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)

    @field_validator("name", "address", "phone", mode="before")
    @classmethod
    def strip_non_empty(cls, value: object) -> object:
        if not isinstance(value, str):
            return value
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned

    @field_validator("city", "state", "pincode")
    @classmethod
    def strip_optional(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        digit_count = sum(ch.isdigit() for ch in value)
        if not PHONE_PATTERN.match(value) or digit_count < 7:
            raise ValueError(
                "Phone number must be 7-20 characters with at least 7 digits (+, spaces, (), or - allowed)."
            )
        return value


class BloodBankCreate(BloodBankBase):
    pass


class BloodBankUpdate(BloodBankBase):
    is_active: bool


class BloodBankResponse(BaseModel):
    id: int
    name: str
    address: str
    city: str | None = None
    state: str | None = None
    pincode: str | None = None
    phone: str
    latitude: float
    longitude: float
    is_active: bool
    stock_last_updated_at: datetime | None
    created_at: datetime
    updated_at: datetime


class BloodBankDeactivateResponse(BaseModel):
    id: int
    is_active: bool
    message: str
