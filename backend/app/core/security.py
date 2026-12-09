from datetime import datetime, timedelta, timezone
import hashlib
import secrets
from typing import Any
import uuid

from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
import jwt
from jwt import InvalidTokenError

from app.core.config import Settings
from app.core.constants import UserRole
from app.core.exceptions import UnauthorizedError

MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128

_argon2_hasher = PasswordHasher(
    time_cost=3,
    memory_cost=65536,
    parallelism=4,
    hash_len=32,
    salt_len=16,
    type=Type.ID,
)


def validate_password_strength(password: str) -> None:
    """Enforce baseline password requirements without logging raw secrets."""
    if not isinstance(password, str) or not password or not password.strip():
        raise ValueError("Password cannot be empty or whitespace.")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(
            f"Password must be at least {MIN_PASSWORD_LENGTH} characters long."
        )
    if len(password) > MAX_PASSWORD_LENGTH:
        raise ValueError(
            f"Password must not exceed {MAX_PASSWORD_LENGTH} characters."
        )


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    validate_password_strength(plain_password)
    return _argon2_hasher.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against an Argon2id hash."""
    if (
        not isinstance(plain_password, str)
        or not plain_password
        or not isinstance(password_hash, str)
        or not password_hash
    ):
        return False
    try:
        return bool(_argon2_hasher.verify(password_hash, plain_password))
    except (VerifyMismatchError, InvalidHashError, VerificationError):
        return False


def hash_token_value(raw_token: str) -> str:
    """Return a SHA-256 hex digest so raw refresh tokens are never persisted."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def generate_csrf_token() -> str:
    """Generate a cryptographically random CSRF token."""
    return secrets.token_urlsafe(32)


def create_access_token(
    *,
    user_id: int,
    role: UserRole,
    settings: Settings,
    now: datetime | None = None,
) -> tuple[str, int]:
    """Create a short-lived signed JWT access token and return (token, expires_in_sec)."""
    issued_at = now or datetime.now(timezone.utc)
    expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    expires_at = issued_at + expires_delta

    payload: dict[str, Any] = {
        "sub": str(user_id),
        "role": role.value,
        "type": "access",
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_AUDIENCE,
        "iat": int(issued_at.timestamp()),
        "exp": int(expires_at.timestamp()),
        "jti": uuid.uuid4().hex,
    }
    token = jwt.encode(
        payload,
        settings.JWT_ACCESS_SECRET,
        algorithm=settings.JWT_ALGORITHM,
    )
    return token, int(expires_delta.total_seconds())


def create_refresh_token(
    *,
    user_id: int,
    family_id: str,
    settings: Settings,
    now: datetime | None = None,
) -> tuple[str, str, datetime]:
    """Create a signed JWT refresh token and return (token, jti, expires_at)."""
    issued_at = now or datetime.now(timezone.utc)
    expires_at = issued_at + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    jti = uuid.uuid4().hex

    payload: dict[str, Any] = {
        "sub": str(user_id),
        "type": "refresh",
        "fam": family_id,
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_AUDIENCE,
        "iat": int(issued_at.timestamp()),
        "exp": int(expires_at.timestamp()),
        "jti": jti,
    }
    token = jwt.encode(
        payload,
        settings.JWT_REFRESH_SECRET,
        algorithm=settings.JWT_ALGORITHM,
    )
    return token, jti, expires_at


def decode_and_validate_token(
    token: str,
    *,
    expected_type: str,
    settings: Settings,
) -> dict[str, Any]:
    """Decode JWT and strictly verify signature, expiry, issuer, audience, and required claims."""
    if not token or not token.strip():
        raise UnauthorizedError("Authentication token is missing.", error_code="TOKEN_MISSING")

    secret = (
        settings.JWT_ACCESS_SECRET
        if expected_type == "access"
        else settings.JWT_REFRESH_SECRET
    )

    try:
        payload = jwt.decode(
            token,
            secret,
            algorithms=[settings.JWT_ALGORITHM],
            issuer=settings.JWT_ISSUER,
            audience=settings.JWT_AUDIENCE,
            options={
                "require": ["sub", "type", "iss", "aud", "iat", "exp", "jti"],
            },
        )
    except jwt.ExpiredSignatureError as exc:
        raise UnauthorizedError(
            "Authentication token has expired.", error_code="TOKEN_EXPIRED"
        ) from exc
    except InvalidTokenError as exc:
        raise UnauthorizedError(
            "Invalid authentication token.", error_code="INVALID_TOKEN"
        ) from exc

    if payload.get("type") != expected_type:
        raise UnauthorizedError(
            "Invalid token type.", error_code="INVALID_TOKEN_TYPE"
        )

    if expected_type == "access" and "role" not in payload:
        raise UnauthorizedError(
            "Token missing required role claim.", error_code="INVALID_TOKEN"
        )
    if expected_type == "refresh" and not payload.get("fam"):
        raise UnauthorizedError(
            "Refresh token missing session family claim.", error_code="INVALID_TOKEN"
        )

    return payload
