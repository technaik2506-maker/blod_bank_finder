import re
from datetime import datetime
from pydantic import BaseModel, Field, field_validator

from app.core.constants import UserRole

USERNAME_PATTERN = re.compile(r"^[a-zA-Z0-9_]{3,32}$")


class StaffCreateRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=32)
    password: str = Field(..., min_length=8, max_length=128)
    blood_bank_id: int = Field(..., gt=0)

    @field_validator("username")
    @classmethod
    def normalize_username(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if not USERNAME_PATTERN.match(cleaned):
            raise ValueError(
                "Username must be 3-32 characters using letters, numbers, or underscores."
            )
        return cleaned


class StaffUpdateRequest(BaseModel):
    is_active: bool | None = None
    blood_bank_id: int | None = Field(default=None, gt=0)


class UserResponse(BaseModel):
    id: int
    username: str
    role: UserRole
    blood_bank_id: int | None
    blood_bank_name: str | None = None
    is_active: bool
    created_at: datetime
