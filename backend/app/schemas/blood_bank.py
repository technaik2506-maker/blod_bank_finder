import re
from datetime import datetime
from pydantic import BaseModel, Field, field_validator

PHONE_PATTERN = re.compile(r"^[+\d\s()-]{7,20}$")


class BloodBankBase(BaseModel):
    name: str = Field(..., min_length=3, max_length=150)
    address: str = Field(..., min_length=8, max_length=500)
    phone: str = Field(..., min_length=7, max_length=20)
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)

    @field_validator("name", "address", "phone")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        if not PHONE_PATTERN.match(value):
            raise ValueError(
                "Phone number must be 7-20 characters containing digits, +, spaces, (), or -."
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
