import logging
import uuid

import jwt

from app.core.config import Settings
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_and_validate_token,
    hash_password,
    hash_token_value,
    verify_password,
)
from app.models.domain import UserEntity
from app.repositories.interfaces import (
    AuthSessionRepository,
    BloodBankRepository,
    UserRepository,
)
from app.schemas.auth import (
    AuthUserProfile,
    LoginResponse,
    LogoutResponse,
    TokenRefreshResponse,
)
from app.utils.time import utc_now

logger = logging.getLogger(__name__)
# Precomputed dummy hash prevents username-enumeration timing differences on missing users.
_DUMMY_ARGON2_HASH = hash_password("dummy_timing_balance_secret_value")


class AuthService:
    """Authentication and refresh-token session lifecycle business logic."""

    def __init__(
        self,
        *,
        user_repo: UserRepository,
        bank_repo: BloodBankRepository,
        session_repo: AuthSessionRepository,
        settings: Settings,
    ) -> None:
        self._user_repo = user_repo
        self._bank_repo = bank_repo
        self._session_repo = session_repo
        self._settings = settings

    def to_user_profile(self, user: UserEntity) -> AuthUserProfile:
        bank_name: str | None = None
        if user.blood_bank_id is not None:
            bank = self._bank_repo.get_by_id(user.blood_bank_id)
            bank_name = bank.name if bank else None
        return AuthUserProfile(
            id=user.id,
            username=user.username,
            role=user.role,
            blood_bank_id=user.blood_bank_id,
            blood_bank_name=bank_name,
            is_active=user.is_active,
        )

    def login(self, *, username: str, password: str) -> tuple[LoginResponse, str]:
        normalized = username.strip().lower()
        user = self._user_repo.get_by_username(normalized)

        # Run Argon2id verification even when user is absent to keep response timing uniform.
        if not user:
            verify_password(password, _DUMMY_ARGON2_HASH)
            logger.info("Failed login attempt for username=%r", normalized)
            raise UnauthorizedError(
                "Invalid username or password.",
                error_code="INVALID_CREDENTIALS",
            )
        if not verify_password(password, user.password_hash):
            logger.info("Failed login attempt for username=%r", normalized)
            raise UnauthorizedError(
                "Invalid username or password.",
                error_code="INVALID_CREDENTIALS",
            )

        if not user.is_active:
            logger.info("Rejected login for inactive user id=%s", user.id)
            raise ForbiddenError(
                "This account is inactive. Contact an administrator.",
                error_code="ACCOUNT_INACTIVE",
            )

        now = utc_now()
        family_id = uuid.uuid4().hex
        access_token, expires_in = create_access_token(
            user_id=user.id,
            role=user.role,
            settings=self._settings,
            now=now,
        )
        refresh_token, refresh_jti, refresh_expires_at = create_refresh_token(
            user_id=user.id,
            family_id=family_id,
            settings=self._settings,
            now=now,
        )
        self._session_repo.create_session(
            user_id=user.id,
            family_id=family_id,
            token_jti=refresh_jti,
            token_hash=hash_token_value(refresh_token),
            expires_at=refresh_expires_at,
            now=now,
        )

        logger.info("User id=%s role=%s logged in", user.id, user.role.value)
        response = LoginResponse(
            access_token=access_token,
            token_type="bearer",
            expires_in=expires_in,
            user=self.to_user_profile(user),
        )
        return response, refresh_token

    def refresh(self, raw_refresh_token: str) -> tuple[TokenRefreshResponse, str]:
        payload = decode_and_validate_token(
            raw_refresh_token,
            expected_type="refresh",
            settings=self._settings,
        )
        current_jti = str(payload["jti"])
        family_id = str(payload["fam"])
        try:
            user_id = int(payload["sub"])
        except (TypeError, ValueError) as exc:
            raise UnauthorizedError(
                "Invalid authentication token.", error_code="INVALID_TOKEN"
            ) from exc

        now = utc_now()
        user = self._user_repo.get_by_id(user_id)
        if not user or not user.is_active:
            self._session_repo.revoke_family(
                family_id, reason="account_inactive", now=now
            )
            raise ForbiddenError(
                "User account is inactive or unavailable.",
                error_code="ACCOUNT_INACTIVE",
            )

        new_refresh_token, new_jti, new_expires_at = create_refresh_token(
            user_id=user.id,
            family_id=family_id,
            settings=self._settings,
            now=now,
        )
        status, _new_session = self._session_repo.rotate_session_transaction(
            current_jti=current_jti,
            current_token_hash=hash_token_value(raw_refresh_token),
            new_jti=new_jti,
            new_token_hash=hash_token_value(new_refresh_token),
            new_expires_at=new_expires_at,
            now=now,
        )

        if status == "reuse_detected":
            logger.warning(
                "Refresh token reuse detected for user_id=%s family_id=%s",
                user_id,
                family_id,
            )
            raise UnauthorizedError(
                "Refresh token reuse detected. Please sign in again.",
                error_code="REFRESH_TOKEN_REUSED",
            )
        if status != "ok":
            raise UnauthorizedError(
                "Refresh session is expired or revoked. Please sign in again.",
                error_code="REFRESH_SESSION_INVALID",
            )

        access_token, expires_in = create_access_token(
            user_id=user.id,
            role=user.role,
            settings=self._settings,
            now=now,
        )
        response = TokenRefreshResponse(
            access_token=access_token,
            token_type="bearer",
            expires_in=expires_in,
            user=self.to_user_profile(user),
        )
        return response, new_refresh_token

    def logout(self, raw_refresh_token: str | None) -> LogoutResponse:
        if raw_refresh_token:
            try:
                payload = jwt.decode(
                    raw_refresh_token,
                    self._settings.JWT_REFRESH_SECRET,
                    algorithms=[self._settings.JWT_ALGORITHM],
                    issuer=self._settings.JWT_ISSUER,
                    audience=self._settings.JWT_AUDIENCE,
                    options={"verify_exp": False, "require": ["jti", "type"]},
                )
                if payload.get("type") == "refresh":
                    self._session_repo.revoke_session_by_jti(
                        str(payload["jti"]),
                        reason="logout",
                        now=utc_now(),
                    )
            except jwt.InvalidTokenError:
                pass

        return LogoutResponse(message="Logged out successfully.")
