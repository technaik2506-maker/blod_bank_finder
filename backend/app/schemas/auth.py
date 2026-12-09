from pydantic import BaseModel, Field, field_validator

from app.core.constants import UserRole


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=64)
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("username")
    @classmethod
    def clean_username(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if not cleaned:
            raise ValueError("Username cannot be blank.")
        return cleaned


class AuthUserProfile(BaseModel):
    id: int
    username: str
    role: UserRole
    blood_bank_id: int | None = None
    blood_bank_name: str | None = None
    is_active: bool


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: AuthUserProfile


class TokenRefreshResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: AuthUserProfile


class LogoutResponse(BaseModel):
    message: str
