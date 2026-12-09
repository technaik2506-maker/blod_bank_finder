from functools import lru_cache
from fastapi import Depends

from app.core.config import Settings, get_settings
from app.core.constants import UserRole
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.models.domain import UserEntity
from app.repositories.memory import (
    InMemoryBloodBankRepository,
    InMemoryBloodStockRepository,
    InMemoryDataStore,
    InMemoryStockUpdateLogRepository,
    InMemoryUserRepository,
    get_default_store,
)
from app.services.admin_service import AdminService
from app.services.geocoding import GeocodingProvider, get_geocoding_provider
from app.services.search_service import SearchService
from app.services.stock_service import StockService


def get_data_store() -> InMemoryDataStore:
    """Provide the Phase 03 in-memory store (replaced by DB session in Phase 04)."""
    return get_default_store()


@lru_cache(maxsize=1)
def _cached_geocoding_provider() -> GeocodingProvider:
    return get_geocoding_provider(get_settings())


def get_geocoding_provider_dep() -> GeocodingProvider:
    return _cached_geocoding_provider()


def get_search_service(
    store: InMemoryDataStore = Depends(get_data_store),
    geocoding_provider: GeocodingProvider = Depends(get_geocoding_provider_dep),
) -> SearchService:
    return SearchService(
        stock_repo=InMemoryBloodStockRepository(store),
        geocoding_provider=geocoding_provider,
    )


def get_stock_service(
    store: InMemoryDataStore = Depends(get_data_store),
) -> StockService:
    return StockService(
        bank_repo=InMemoryBloodBankRepository(store),
        stock_repo=InMemoryBloodStockRepository(store),
        log_repo=InMemoryStockUpdateLogRepository(store),
        user_repo=InMemoryUserRepository(store),
    )


def get_admin_service(
    store: InMemoryDataStore = Depends(get_data_store),
) -> AdminService:
    return AdminService(
        bank_repo=InMemoryBloodBankRepository(store),
        user_repo=InMemoryUserRepository(store),
    )


def get_current_user() -> UserEntity:
    """Authentication boundary placeholder (Phase 05 implements JWT + Argon2id).

    Unauthenticated requests to protected routes are always rejected.
    """
    raise UnauthorizedError(
        "Authentication is required. JWT authentication will be enabled in Phase 05.",
        error_code="AUTHENTICATION_NOT_ENABLED",
    )


def require_authenticated_user(
    current_user: UserEntity = Depends(get_current_user),
) -> UserEntity:
    if not current_user.is_active:
        raise ForbiddenError(
            "User account is inactive.",
            error_code="ACCOUNT_INACTIVE",
        )
    return current_user


def require_staff(
    current_user: UserEntity = Depends(require_authenticated_user),
) -> UserEntity:
    if current_user.role != UserRole.STAFF or current_user.blood_bank_id is None:
        raise ForbiddenError(
            "Blood bank staff access required.",
            error_code="STAFF_ROLE_REQUIRED",
        )
    return current_user


def require_admin(
    current_user: UserEntity = Depends(require_authenticated_user),
) -> UserEntity:
    if current_user.role != UserRole.ADMIN:
        raise ForbiddenError(
            "Administrator access required.",
            error_code="ADMIN_ROLE_REQUIRED",
        )
    return current_user


def get_app_settings() -> Settings:
    return get_settings()
