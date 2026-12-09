from datetime import datetime
from typing import Protocol

from app.core.constants import BloodGroup, UserRole
from app.models.domain import (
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

    def update_bank_stocks(
        self,
        bank_id: int,
        updates: dict[BloodGroup, int],
        *,
        now: datetime,
    ) -> tuple[dict[str, int], dict[str, int], list[BloodStockEntity]]: ...


class UserRepository(Protocol):
    def list_staff(
        self,
        *,
        blood_bank_id: int | None = None,
        is_active: bool | None = None,
    ) -> list[UserEntity]: ...

    def get_by_id(self, user_id: int) -> UserEntity | None: ...

    def get_by_username(self, username: str) -> UserEntity | None: ...

    def create_user(
        self,
        *,
        username: str,
        role: UserRole,
        blood_bank_id: int | None,
        now: datetime,
        password_placeholder: str = "",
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
