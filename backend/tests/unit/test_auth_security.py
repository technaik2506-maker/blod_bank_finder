from datetime import datetime, timedelta, timezone
import jwt
from pydantic import ValidationError
import pytest

from app.core.config import Settings
from app.core.constants import UserRole
from app.core.exceptions import UnauthorizedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_and_validate_token,
    hash_password,
    hash_token_value,
    verify_password,
)


class TestPasswordSecurity:
    def test_argon2id_hashing_and_verification(self) -> None:
        raw = "SecureHealth#2026"
        hashed = hash_password(raw)

        assert hashed != raw
        assert hashed.startswith("$argon2id$")
        assert verify_password(raw, hashed) is True
        assert verify_password("WrongPassword!1", hashed) is False
        assert verify_password("", hashed) is False
        assert verify_password(raw, "not-a-valid-hash") is False

    def test_rejects_empty_whitespace_or_short_passwords(self) -> None:
        for bad in ("", "   ", "short", "a" * 129):
            with pytest.raises(ValueError):
                hash_password(bad)


class TestJwtAndConfigSecurity:
    def _make_settings(self) -> Settings:
        return Settings(
            APP_ENV="test",
            REPOSITORY_BACKEND="memory",
            JWT_ACCESS_SECRET="test_access_secret_key_that_is_over_32_characters_long",
            JWT_REFRESH_SECRET="test_refresh_secret_key_that_is_over_32_characters_long",
            ACCESS_TOKEN_EXPIRE_MINUTES=15,
            REFRESH_TOKEN_EXPIRE_DAYS=7,
        )

    def test_valid_access_token_claims(self) -> None:
        settings = self._make_settings()
        token, expires_in = create_access_token(
            user_id=42, role=UserRole.STAFF, settings=settings
        )
        assert expires_in == 900
        claims = decode_and_validate_token(
            token, expected_type="access", settings=settings
        )
        assert claims["sub"] == "42"
        assert claims["role"] == "staff"
        assert claims["type"] == "access"
        assert claims["iss"] == settings.JWT_ISSUER
        assert claims["aud"] == settings.JWT_AUDIENCE
        assert "jti" in claims and "iat" in claims and "exp" in claims

    def test_expired_token_rejected(self) -> None:
        settings = self._make_settings()
        past = datetime.now(timezone.utc) - timedelta(minutes=30)
        token, _ = create_access_token(
            user_id=1, role=UserRole.ADMIN, settings=settings, now=past
        )
        with pytest.raises(UnauthorizedError, match="expired"):
            decode_and_validate_token(token, expected_type="access", settings=settings)

    def test_invalid_signature_wrong_type_and_missing_claims_rejected(self) -> None:
        settings = self._make_settings()
        other_settings = Settings(
            APP_ENV="test",
            REPOSITORY_BACKEND="memory",
            JWT_ACCESS_SECRET="different_access_secret_key_over_32_chars_long",
            JWT_REFRESH_SECRET="different_refresh_secret_key_over_32_chars_long",
        )

        # Invalid signature
        foreign_token, _ = create_access_token(
            user_id=1, role=UserRole.ADMIN, settings=other_settings
        )
        with pytest.raises(UnauthorizedError, match="Invalid"):
            decode_and_validate_token(
                foreign_token, expected_type="access", settings=settings
            )

        # Refresh token signed with refresh secret cannot be accepted as access token
        refresh_token, _jti, _exp = create_refresh_token(
            user_id=1, family_id="fam1", settings=settings
        )
        with pytest.raises(UnauthorizedError):
            decode_and_validate_token(
                refresh_token, expected_type="access", settings=settings
            )

        # Token signed with access secret but wrong 'type' claim is rejected
        now = datetime.now(timezone.utc)
        wrong_type_token = jwt.encode(
            {
                "sub": "1",
                "role": "admin",
                "type": "refresh",
                "iss": settings.JWT_ISSUER,
                "aud": settings.JWT_AUDIENCE,
                "iat": int(now.timestamp()),
                "exp": int((now + timedelta(minutes=10)).timestamp()),
                "jti": "jti_wrong_type",
            },
            settings.JWT_ACCESS_SECRET,
            algorithm=settings.JWT_ALGORITHM,
        )
        with pytest.raises(UnauthorizedError, match="type"):
            decode_and_validate_token(
                wrong_type_token, expected_type="access", settings=settings
            )

        # Missing required jti / role claims
        incomplete = jwt.encode(
            {
                "sub": "1",
                "type": "access",
                "iss": settings.JWT_ISSUER,
                "aud": settings.JWT_AUDIENCE,
                "iat": int(now.timestamp()),
                "exp": int((now + timedelta(minutes=10)).timestamp()),
            },
            settings.JWT_ACCESS_SECRET,
            algorithm=settings.JWT_ALGORITHM,
        )
        with pytest.raises(UnauthorizedError):
            decode_and_validate_token(
                incomplete, expected_type="access", settings=settings
            )

    def test_token_hash_is_one_way_sha256(self) -> None:
        raw = "raw.jwt.token"
        digest = hash_token_value(raw)
        assert digest != raw
        assert len(digest) == 64

    def test_production_requires_distinct_non_placeholder_secrets(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("JWT_ACCESS_SECRET", raising=False)
        monkeypatch.delenv("JWT_REFRESH_SECRET", raising=False)

        with pytest.raises(ValidationError):
            Settings(
                APP_ENV="production",
                REPOSITORY_BACKEND="postgresql",
                _env_file=None,
            )

        with pytest.raises(ValidationError):
            Settings(
                APP_ENV="production",
                REPOSITORY_BACKEND="postgresql",
                JWT_ACCESS_SECRET="CHANGE_ME_123456789012345678901234567890",
                JWT_REFRESH_SECRET="valid_distinct_secret_that_is_over_32_chars",
            )

        with pytest.raises(ValidationError):
            Settings(
                APP_ENV="production",
                REPOSITORY_BACKEND="postgresql",
                JWT_ACCESS_SECRET="identical_secret_value_that_is_over_32_chars",
                JWT_REFRESH_SECRET="identical_secret_value_that_is_over_32_chars",
            )
