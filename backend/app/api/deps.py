from collections.abc import Generator
from functools import lru_cache
import secrets

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.constants import UserRole
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_and_validate_token
from app.db.session import get_session_factory
from app.models.domain import UserEntity
from app.repositories.interfaces import UserRepository
from app.repositories.memory import (
    InMemoryAuthSessionRepository,
    InMemoryBloodBankRepository,
    InMemoryBloodStockRepository,
    InMemoryDataStore,
    InMemoryStockUpdateLogRepository,
    InMemoryUserRepository,
    get_default_store,
)
from app.repositories.sqlalchemy import (
    SqlAlchemyAuthSessionRepository,
    SqlAlchemyBloodBankRepository,
    SqlAlchemyBloodStockRepository,
    SqlAlchemyStockUpdateLogRepository,
    SqlAlchemyUserRepository,
)
from app.services.admin_service import AdminService
from app.services.auth_service import AuthService
from app.services.geocoding import GeocodingProvider, get_geocoding_provider
from app.services.search_service import SearchService
from app.services.stock_service import StockService

_bearer_scheme = HTTPBearer(auto_error=False)

REFRESH_COOKIE_NAME = "refresh_token"
CSRF_COOKIE_NAME = "csrf_token"
CSRF_HEADER_NAME = "X-CSRF-Token"


def get_app_settings(request: Request) -> Settings:
    return getattr(request.app.state, "settings", None) or get_settings()


def get_data_store() -> InMemoryDataStore:
    """Provide isolated in-memory store (used only when REPOSITORY_BACKEND='memory')."""
    return get_default_store()


def get_db_session(
    settings: Settings = Depends(get_app_settings),
) -> Generator[Session | None, None, None]:
    """Yield a per-request SQLAlchemy Session when PostgreSQL backend is active."""
    if settings.REPOSITORY_BACKEND != "postgresql":
        yield None
        return

    factory = get_session_factory(settings)
    session = factory()
    try:
        yield session
    finally:
        session.close()


@lru_cache(maxsize=1)
def _cached_geocoding_provider() -> GeocodingProvider:
    return get_geocoding_provider(get_settings())


def get_geocoding_provider_dep() -> GeocodingProvider:
    return _cached_geocoding_provider()


def get_user_repository(
    settings: Settings = Depends(get_app_settings),
    db: Session | None = Depends(get_db_session),
    store: InMemoryDataStore = Depends(get_data_store),
) -> UserRepository:
    if settings.REPOSITORY_BACKEND == "postgresql":
        assert db is not None
        return SqlAlchemyUserRepository(db)
    return InMemoryUserRepository(store)


def get_search_service(
    settings: Settings = Depends(get_app_settings),
    db: Session | None = Depends(get_db_session),
    store: InMemoryDataStore = Depends(get_data_store),
    geocoding_provider: GeocodingProvider = Depends(get_geocoding_provider_dep),
) -> SearchService:
    if settings.REPOSITORY_BACKEND == "postgresql":
        assert db is not None
        return SearchService(
            stock_repo=SqlAlchemyBloodStockRepository(db),
            geocoding_provider=geocoding_provider,
        )
    return SearchService(
        stock_repo=InMemoryBloodStockRepository(store),
        geocoding_provider=geocoding_provider,
    )


def get_stock_service(
    settings: Settings = Depends(get_app_settings),
    db: Session | None = Depends(get_db_session),
    store: InMemoryDataStore = Depends(get_data_store),
) -> StockService:
    if settings.REPOSITORY_BACKEND == "postgresql":
        assert db is not None
        return StockService(
            bank_repo=SqlAlchemyBloodBankRepository(db),
            stock_repo=SqlAlchemyBloodStockRepository(db),
            log_repo=SqlAlchemyStockUpdateLogRepository(db),
            user_repo=SqlAlchemyUserRepository(db),
        )
    return StockService(
        bank_repo=InMemoryBloodBankRepository(store),
        stock_repo=InMemoryBloodStockRepository(store),
        log_repo=InMemoryStockUpdateLogRepository(store),
        user_repo=InMemoryUserRepository(store),
    )


def get_admin_service(
    settings: Settings = Depends(get_app_settings),
    db: Session | None = Depends(get_db_session),
    store: InMemoryDataStore = Depends(get_data_store),
) -> AdminService:
    if settings.REPOSITORY_BACKEND == "postgresql":
        assert db is not None
        return AdminService(
            bank_repo=SqlAlchemyBloodBankRepository(db),
            user_repo=SqlAlchemyUserRepository(db),
        )
    return AdminService(
        bank_repo=InMemoryBloodBankRepository(store),
        user_repo=InMemoryUserRepository(store),
    )


def get_auth_service(
    settings: Settings = Depends(get_app_settings),
    db: Session | None = Depends(get_db_session),
    store: InMemoryDataStore = Depends(get_data_store),
) -> AuthService:
    if settings.REPOSITORY_BACKEND == "postgresql":
        assert db is not None
        return AuthService(
            user_repo=SqlAlchemyUserRepository(db),
            bank_repo=SqlAlchemyBloodBankRepository(db),
            session_repo=SqlAlchemyAuthSessionRepository(db),
            settings=settings,
        )
    return AuthService(
        user_repo=InMemoryUserRepository(store),
        bank_repo=InMemoryBloodBankRepository(store),
        session_repo=InMemoryAuthSessionRepository(store),
        settings=settings,
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    settings: Settings = Depends(get_app_settings),
    user_repo: UserRepository = Depends(get_user_repository),
) -> UserEntity:
    """Authenticate Bearer JWT access token and load current database user."""
    if not credentials or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError(
            "Authentication required.",
            error_code="AUTHENTICATION_REQUIRED",
        )

    payload = decode_and_validate_token(
        credentials.credentials,
        expected_type="access",
        settings=settings,
    )
    try:
        user_id = int(payload["sub"])
    except (TypeError, ValueError) as exc:
        raise UnauthorizedError(
            "Invalid authentication token.",
            error_code="INVALID_TOKEN",
        ) from exc

    user = user_repo.get_by_id(user_id)
    if not user:
        raise UnauthorizedError(
            "User account no longer exists.",
            error_code="USER_NOT_FOUND",
        )
    if not user.is_active:
        raise ForbiddenError(
            "User account is inactive.",
            error_code="ACCOUNT_INACTIVE",
        )
    return user


def require_authenticated_user(
    current_user: UserEntity = Depends(get_current_user),
) -> UserEntity:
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


def verify_csrf_double_submit(request: Request) -> None:
    """Enforce double-submit CSRF validation for cookie-authenticated endpoints."""
    cookie_token = request.cookies.get(CSRF_COOKIE_NAME)
    header_token = request.headers.get(CSRF_HEADER_NAME)
    if (
        not cookie_token
        or not header_token
        or not secrets.compare_digest(cookie_token, header_token)
    ):
        raise ForbiddenError(
            "CSRF token missing or invalid.",
            error_code="CSRF_VALIDATION_FAILED",
        )
