from functools import lru_cache
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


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

    @property
    def cors_origins(self) -> list[str]:
        origins = [
            item.strip() for item in self.FRONTEND_ORIGINS.split(",") if item.strip()
        ]
        # Guard against accidental wildcard CORS in production
        if self.APP_ENV.lower() == "production":
            origins = [origin for origin in origins if origin != "*"]
        return origins


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
