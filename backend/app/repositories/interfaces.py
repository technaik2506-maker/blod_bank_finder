from datetime import datetime
from typing import Protocol

from app.core.constants import BloodGroup, UserRole
from app.models.domain import (
    AuthSessionEntity,
    BloodBankEntity,
    BloodStockEntity,
    StockUpdateLogEntity,
    UserEntity,
)


class BloodBankRepository(Protocol):
    def list_all(self, *, active_only: bool = False) -> list[BloodBankEntity]: ...

    def get_by_id(self, bank_id: int) -> BloodBankEntity | None: ...

    def create(
        self,
        *,
        name: str,
        address: str,
        phone: str,
        latitude: float,
        longitude: float,
        now: datetime,
        city: str | None = None,
        state: str | None = None,
        pincode: str | None = None,
    ) -> BloodBankEntity: ...

    def update(
        self,
        bank_id: int,
        *,
        name: str,
        address: str,
        phone: str,
        latitude: float,
        longitude: float,
        is_active: bool,
        now: datetime,
        city: str | None = None,
        state: str | None = None,
        pincode: str | None = None,
    ) -> BloodBankEntity | None: ...

    def deactivate(
        self, bank_id: int, *, now: datetime
    ) -> BloodBankEntity | None: ...

    def touch_stock_timestamp(
        self, bank_id: int, *, now: datetime
    ) -> BloodBankEntity | None: ...


class BloodStockRepository(Protocol):
    def get_by_bank_id(self, bank_id: int) -> list[BloodStockEntity]: ...

    def get_active_positive_by_group(
        self, blood_group: BloodGroup
    ) -> list[tuple[BloodBankEntity, BloodStockEntity]]: ...

    def apply_stock_update_transaction(
        self,
        bank_id: int,
        updates: dict[BloodGroup, int],
        *,
        actor_user_id: int | None,
        now: datetime,
    ) -> tuple[BloodBankEntity, list[BloodStockEntity], StockUpdateLogEntity]: ...


class UserRepository(Protocol):
    def list_staff(
        self,
        *,
        blood_bank_id: int | None = None,
        is_active: bool | None = None,
    ) -> list[UserEntity]: ...

    def get_by_id(self, user_id: int) -> UserEntity | None: ...

    def get_by_username(self, username: str) -> UserEntity | None: ...

    def list_admins(self) -> list[UserEntity]: ...

    def create_user(
        self,
        *,
        username: str,
        password_hash: str,
        role: UserRole,
        blood_bank_id: int | None,
        now: datetime,
    ) -> UserEntity: ...

    def update_staff(
        self,
        user_id: int,
        *,
        is_active: bool | None = None,
        blood_bank_id: int | None = None,
        now: datetime,
    ) -> UserEntity | None: ...


class StockUpdateLogRepository(Protocol):
    def list_by_bank_id(
        self, bank_id: int, *, limit: int = 20, offset: int = 0
    ) -> list[StockUpdateLogEntity]: ...

    def create_log(
        self,
        *,
        blood_bank_id: int,
        user_id: int | None,
        old_values: dict[str, int],
        new_values: dict[str, int],
        now: datetime,
    ) -> StockUpdateLogEntity: ...


class AuthSessionRepository(Protocol):
    def create_session(
        self,
        *,
        user_id: int,
        family_id: str,
        token_jti: str,
        token_hash: str,
        expires_at: datetime,
        now: datetime,
    ) -> AuthSessionEntity: ...

    def get_by_jti(self, token_jti: str) -> AuthSessionEntity | None: ...

    def rotate_session_transaction(
        self,
        *,
        current_jti: str,
        current_token_hash: str,
        new_jti: str,
        new_token_hash: str,
        new_expires_at: datetime,
        now: datetime,
    ) -> tuple[str, AuthSessionEntity | None]:
        """Atomically rotate session. Returns (status, new_session).
        status in {'ok', 'not_found', 'reuse_detected', 'expired'}.
        """
        ...

    def revoke_session_by_jti(
        self, token_jti: str, *, reason: str, now: datetime
    ) -> bool: ...

    def revoke_family(
        self, family_id: str, *, reason: str, now: datetime
    ) -> int: ...
