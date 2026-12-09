from functools import lru_cache
import secrets
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url


class Settings(BaseSettings):
    """Environment-backed application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_TITLE: str = "Blood Bank Finder API"
    APP_VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api/v1"

    APP_ENV: str = "development"
    APP_DEBUG: bool = False
    APP_HOST: str = "127.0.0.1"
    APP_PORT: int = 8000

    FRONTEND_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    REPOSITORY_BACKEND: Literal["postgresql", "memory"] = "postgresql"
    DATABASE_URL: str = (
        "postgresql+psycopg://postgres:postgres@localhost:5432/blood_bank_finder"
    )
    DATABASE_ECHO: bool = False
    DATABASE_POOL_SIZE: int = Field(default=5, ge=1, le=50)
    DATABASE_MAX_OVERFLOW: int = Field(default=10, ge=0, le=100)

    # Authentication & JWT settings
    JWT_ACCESS_SECRET: str = ""
    JWT_REFRESH_SECRET: str = ""
    JWT_ALGORITHM: str = "HS256"
    JWT_ISSUER: str = "blood-bank-finder-api"
    JWT_AUDIENCE: str = "blood-bank-finder-client"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=15, ge=1, le=60)
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=7, ge=1, le=30)

    COOKIE_SAMESITE: Literal["lax", "strict", "none"] = "lax"
    COOKIE_SECURE: bool | None = None

    LOGIN_RATE_LIMIT_MAX_ATTEMPTS: int = Field(default=5, ge=1, le=100)
    LOGIN_RATE_LIMIT_WINDOW_SECONDS: int = Field(default=60, ge=1, le=3600)

    GEOCODING_PROVIDER: str = "nominatim"
    GEOCODING_USER_AGENT: str = "BloodBankFinder/1.0 (university-project-dev)"
    GEOCODING_COUNTRY_CODE: str = "in"
    GEOCODING_TIMEOUT_SECONDS: float = Field(default=8.0, gt=0.0, le=30.0)
    GEOCODING_CACHE_TTL_SECONDS: int = Field(default=3600, ge=0)
    GEOCODING_MIN_INTERVAL_SECONDS: float = Field(default=1.0, ge=0.0)

    @field_validator("FRONTEND_ORIGINS")
    @classmethod
    def validate_origins(cls, value: str) -> str:
        origins = [item.strip() for item in value.split(",") if item.strip()]
        if not origins:
            raise ValueError("FRONTEND_ORIGINS must specify at least one origin.")
        return ",".join(origins)

    @field_validator("DATABASE_URL")
    @classmethod
    def validate_database_url(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("DATABASE_URL must not be empty.")
        try:
            parsed = make_url(cleaned)
        except Exception as exc:
            raise ValueError(f"Invalid DATABASE_URL format: {exc}") from exc
        if not parsed.drivername:
            raise ValueError("DATABASE_URL must include a database driver.")
        return cleaned

    @model_validator(mode="after")
    def validate_backend_and_security(self) -> "Settings":
        env_lower = self.APP_ENV.lower()
        if env_lower == "production":
            if self.REPOSITORY_BACKEND != "postgresql":
                raise ValueError(
                    "Production environment requires REPOSITORY_BACKEND='postgresql'."
                )
            for field_name in ("JWT_ACCESS_SECRET", "JWT_REFRESH_SECRET"):
                secret = getattr(self, field_name).strip()
                if (
                    not secret
                    or len(secret) < 32
                    or secret.upper().startswith("CHANGE_ME")
                ):
                    raise ValueError(
                        f"{field_name} must be configured with at least 32 characters in production."
                    )
            if self.JWT_ACCESS_SECRET == self.JWT_REFRESH_SECRET:
                raise ValueError(
                    "JWT_ACCESS_SECRET and JWT_REFRESH_SECRET must be distinct in production."
                )
            if self.COOKIE_SECURE is False:
                raise ValueError(
                    "COOKIE_SECURE cannot be False in production."
                )
        else:
            # Generate ephemeral process-scoped secrets in dev/test when omitted (never hardcoded).
            if not self.JWT_ACCESS_SECRET.strip():
                self.JWT_ACCESS_SECRET = secrets.token_urlsafe(48)
            if not self.JWT_REFRESH_SECRET.strip():
                self.JWT_REFRESH_SECRET = secrets.token_urlsafe(48)

        if self.COOKIE_SAMESITE == "none" and not self.cookie_secure:
            raise ValueError(
                "COOKIE_SAMESITE='none' requires COOKIE_SECURE=true."
            )
        return self

    @property
    def cookie_secure(self) -> bool:
        if self.APP_ENV.lower() == "production":
            return True
        return bool(self.COOKIE_SECURE)

    @property
    def cors_origins(self) -> list[str]:
        origins = [
            item.strip() for item in self.FRONTEND_ORIGINS.split(",") if item.strip()
        ]
        if self.APP_ENV.lower() == "production":
            origins = [origin for origin in origins if origin != "*"]
        return origins


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
