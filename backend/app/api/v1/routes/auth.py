from fastapi import APIRouter, Depends, Request, Response

from app.api.deps import (
    CSRF_COOKIE_NAME,
    REFRESH_COOKIE_NAME,
    get_app_settings,
    get_auth_service,
    require_authenticated_user,
    verify_csrf_double_submit,
)
from app.core.config import Settings
from app.core.exceptions import UnauthorizedError
from app.core.rate_limit import get_login_rate_limiter
from app.core.security import generate_csrf_token
from app.models.domain import UserEntity
from app.schemas.auth import (
    AuthUserProfile,
    LoginRequest,
    LoginResponse,
    LogoutResponse,
    TokenRefreshResponse,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _set_auth_cookies(
    response: Response,
    *,
    refresh_token: str,
    settings: Settings,
) -> None:
    max_age = settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60
    csrf_token = generate_csrf_token()

    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        max_age=max_age,
        path=f"{settings.API_V1_PREFIX}/auth",
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.COOKIE_SAMESITE,
    )
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=csrf_token,
        max_age=max_age,
        path="/",
        httponly=False,
        secure=settings.cookie_secure,
        samesite=settings.COOKIE_SAMESITE,
    )


def _clear_auth_cookies(response: Response, *, settings: Settings) -> None:
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path=f"{settings.API_V1_PREFIX}/auth",
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.COOKIE_SAMESITE,
    )
    response.delete_cookie(
        key=CSRF_COOKIE_NAME,
        path="/",
        httponly=False,
        secure=settings.cookie_secure,
        samesite=settings.COOKIE_SAMESITE,
    )


@router.post(
    "/login",
    response_model=LoginResponse,
    summary="Login (Staff / Admin)",
    description=(
        "Authenticate staff or administrator credentials, returning a short-lived "
        "Bearer access token in JSON and setting an HttpOnly refresh token cookie + CSRF cookie."
    ),
)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    settings: Settings = Depends(get_app_settings),
    auth_service: AuthService = Depends(get_auth_service),
) -> LoginResponse:
    client_host = request.client.host if request.client else "unknown"
    normalized_user = payload.username.strip().lower()
    rate_key = f"{client_host}:{normalized_user}"
    get_login_rate_limiter().check_and_record(
        rate_key,
        max_attempts=settings.LOGIN_RATE_LIMIT_MAX_ATTEMPTS,
        window_seconds=settings.LOGIN_RATE_LIMIT_WINDOW_SECONDS,
    )

    login_res, refresh_token = auth_service.login(
        username=payload.username,
        password=payload.password,
    )
    _set_auth_cookies(response, refresh_token=refresh_token, settings=settings)
    return login_res


@router.post(
    "/refresh",
    response_model=TokenRefreshResponse,
    summary="Refresh Access Token & Rotate Refresh Session",
    description=(
        "Validate the HttpOnly refresh cookie and X-CSRF-Token header, rotate the "
        "database-backed refresh session, detect reuse, and issue a new access token."
    ),
)
def refresh_token(
    request: Request,
    response: Response,
    _csrf: None = Depends(verify_csrf_double_submit),
    settings: Settings = Depends(get_app_settings),
    auth_service: AuthService = Depends(get_auth_service),
) -> TokenRefreshResponse:
    raw_refresh = request.cookies.get(REFRESH_COOKIE_NAME)
    if not raw_refresh:
        raise UnauthorizedError(
            "Refresh token cookie is missing.",
            error_code="REFRESH_TOKEN_MISSING",
        )

    try:
        refresh_res, new_refresh_token = auth_service.refresh(raw_refresh)
    except Exception:
        _clear_auth_cookies(response, settings=settings)
        raise

    _set_auth_cookies(response, refresh_token=new_refresh_token, settings=settings)
    return refresh_res


@router.post(
    "/logout",
    response_model=LogoutResponse,
    summary="Logout & Revoke Refresh Session",
    description="Revoke the active database refresh session and clear authentication cookies.",
)
def logout(
    request: Request,
    response: Response,
    _csrf: None = Depends(verify_csrf_double_submit),
    settings: Settings = Depends(get_app_settings),
    auth_service: AuthService = Depends(get_auth_service),
) -> LogoutResponse:
    raw_refresh = request.cookies.get(REFRESH_COOKIE_NAME)
    result = auth_service.logout(raw_refresh)
    _clear_auth_cookies(response, settings=settings)
    return result


@router.get(
    "/me",
    response_model=AuthUserProfile,
    summary="Get Current Authenticated Profile",
    description="Return sanitized profile metadata for the authenticated staff or admin user.",
)
def get_me(
    current_user: UserEntity = Depends(require_authenticated_user),
    auth_service: AuthService = Depends(get_auth_service),
) -> AuthUserProfile:
    return auth_service.to_user_profile(current_user)
