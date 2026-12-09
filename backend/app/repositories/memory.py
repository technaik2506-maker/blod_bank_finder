"""Temporary in-memory demonstration repository for Phase 03.

NOTE: This store is strictly for Phase 03 development and testing before
PostgreSQL and Alembic migrations are implemented in Phase 04. Data is
deterministic, clearly labeled as demonstration data, and non-persistent.
"""

from copy import deepcopy
from datetime import datetime, timedelta

from app.core.constants import ALL_BLOOD_GROUPS, BloodGroup, UserRole
from app.core.exceptions import RepositoryError
from app.models.domain import (
    BloodBankEntity,
    BloodStockEntity,
    StockUpdateLogEntity,
    UserEntity,
)
from app.utils.time import utc_now


class InMemoryDataStore:
    """Isolated in-memory storage backing the Phase 03 repository classes."""

    def __init__(self, *, seed_demo_data: bool = True) -> None:
        self.blood_banks: dict[int, BloodBankEntity] = {}
        self.blood_stocks: dict[int, dict[BloodGroup, BloodStockEntity]] = {}
        self.users: dict[int, UserEntity] = {}
        self.stock_logs: list[StockUpdateLogEntity] = []
        self._next_bank_id = 1
        self._next_stock_id = 1
        self._next_user_id = 1
        self._next_log_id = 1

        if seed_demo_data:
            self.seed()

    def reset(self, *, seed_demo_data: bool = True) -> None:
        self.blood_banks.clear()
        self.blood_stocks.clear()
        self.users.clear()
        self.stock_logs.clear()
        self._next_bank_id = 1
        self._next_stock_id = 1
        self._next_user_id = 1
        self._next_log_id = 1
        if seed_demo_data:
            self.seed()

    def seed(self, reference_now: datetime | None = None) -> None:
        now = reference_now or utc_now()

        def hours_ago(hours: int) -> datetime:
            return now - timedelta(hours=hours)

        demo_banks = [
            (
                "Civic Care Central Blood Bank (Demo)",
                "14 Health Avenue, Shivajinagar, Pune, Maharashtra 411005",
                "+91-20-5550101",
                18.5308,
                73.8475,
                True,
                hours_ago(2),
                {
                    BloodGroup.A_POS: 14,
                    BloodGroup.A_NEG: 3,
                    BloodGroup.B_POS: 18,
                    BloodGroup.B_NEG: 2,
                    BloodGroup.AB_POS: 6,
                    BloodGroup.AB_NEG: 0,
                    BloodGroup.O_POS: 22,
                    BloodGroup.O_NEG: 4,
                },
            ),
            (
                "Mercy Cross Regional Blood Centre (Demo)",
                "88 Residency Road, Camp, Pune, Maharashtra 411001",
                "+91-20-5550102",
                18.5167,
                73.8794,
                True,
                hours_ago(6),
                {
                    BloodGroup.A_POS: 8,
                    BloodGroup.A_NEG: 0,
                    BloodGroup.B_POS: 11,
                    BloodGroup.B_NEG: 4,
                    BloodGroup.AB_POS: 5,
                    BloodGroup.AB_NEG: 2,
                    BloodGroup.O_POS: 9,
                    BloodGroup.O_NEG: 1,
                },
            ),
            (
                "Westside Community Blood Bank (Demo)",
                "204 Paud Road, Kothrud, Pune, Maharashtra 411038",
                "+91-20-5550103",
                18.5074,
                73.8077,
                True,
                hours_ago(30),  # >24h outdated demonstration
                {
                    BloodGroup.A_POS: 5,
                    BloodGroup.A_NEG: 2,
                    BloodGroup.B_POS: 0,
                    BloodGroup.B_NEG: 1,
                    BloodGroup.AB_POS: 3,
                    BloodGroup.AB_NEG: 1,
                    BloodGroup.O_POS: 7,
                    BloodGroup.O_NEG: 0,
                },
            ),
            (
                "Northgate Medical Blood Hub (Demo)",
                "45 Airport Road, Viman Nagar, Pune, Maharashtra 411014",
                "+91-20-5550104",
                18.5679,
                73.9143,
                True,
                hours_ago(1),
                {
                    BloodGroup.A_POS: 12,
                    BloodGroup.A_NEG: 4,
                    BloodGroup.B_POS: 9,
                    BloodGroup.B_NEG: 0,
                    BloodGroup.AB_POS: 2,
                    BloodGroup.AB_NEG: 1,
                    BloodGroup.O_POS: 16,
                    BloodGroup.O_NEG: 5,
                },
            ),
            (
                "Pimpri Valley Blood Trust (Demo)",
                "19 Industrial Estate Road, Pimpri, Pune, Maharashtra 411018",
                "+91-20-5550105",
                18.6298,
                73.7997,
                True,
                hours_ago(42),  # >24h outdated demonstration
                {
                    BloodGroup.A_POS: 4,
                    BloodGroup.A_NEG: 1,
                    BloodGroup.B_POS: 6,
                    BloodGroup.B_NEG: 2,
                    BloodGroup.AB_POS: 0,
                    BloodGroup.AB_NEG: 0,
                    BloodGroup.O_POS: 11,
                    BloodGroup.O_NEG: 2,
                },
            ),
            (
                "Southfield Inactive Blood Unit (Demo)",
                "77 Katraj Bypass, Katraj, Pune, Maharashtra 411046",
                "+91-20-5550106",
                18.4529,
                73.8652,
                False,  # Inactive bank: excluded from public search
                hours_ago(5),
                {
                    BloodGroup.A_POS: 9,
                    BloodGroup.A_NEG: 3,
                    BloodGroup.B_POS: 7,
                    BloodGroup.B_NEG: 1,
                    BloodGroup.AB_POS: 2,
                    BloodGroup.AB_NEG: 1,
                    BloodGroup.O_POS: 10,
                    BloodGroup.O_NEG: 2,
                },
            ),
            (
                "Harbor City Blood Bank (Demo)",
                "302 Marine Drive Annex, Fort, Mumbai, Maharashtra 400001",
                "+91-22-5550201",
                18.9322,
                72.8335,
                True,
                hours_ago(3),
                {
                    BloodGroup.A_POS: 15,
                    BloodGroup.A_NEG: 5,
                    BloodGroup.B_POS: 20,
                    BloodGroup.B_NEG: 3,
                    BloodGroup.AB_POS: 7,
                    BloodGroup.AB_NEG: 2,
                    BloodGroup.O_POS: 24,
                    BloodGroup.O_NEG: 6,
                },
            ),
        ]

        for name, addr, phone, lat, lng, is_active, stock_time, quantities in demo_banks:
            bank_id = self._next_bank_id
            self._next_bank_id += 1
            self.blood_banks[bank_id] = BloodBankEntity(
                id=bank_id,
                name=name,
                address=addr,
                phone=phone,
                latitude=lat,
                longitude=lng,
                is_active=is_active,
                stock_last_updated_at=stock_time,
                created_at=hours_ago(720),
                updated_at=stock_time,
            )
            self.blood_stocks[bank_id] = {}
            for group in ALL_BLOOD_GROUPS:
                stock_id = self._next_stock_id
                self._next_stock_id += 1
                self.blood_stocks[bank_id][group] = BloodStockEntity(
                    id=stock_id,
                    blood_bank_id=bank_id,
                    blood_group=group,
                    units_available=quantities[group],
                    updated_at=stock_time,
                )

        # Seed demonstration staff metadata (auth handled in Phase 05)
        self.users[1] = UserEntity(
            id=1,
            username="admin_demo",
            role=UserRole.ADMIN,
            blood_bank_id=None,
            is_active=True,
            created_at=hours_ago(720),
            updated_at=hours_ago(720),
        )
        self.users[2] = UserEntity(
            id=2,
            username="staff_civic_01",
            role=UserRole.STAFF,
            blood_bank_id=1,
            is_active=True,
            created_at=hours_ago(600),
            updated_at=hours_ago(600),
        )
        self._next_user_id = 3


class InMemoryBloodBankRepository:
    def __init__(self, store: InMemoryDataStore) -> None:
        self._store = store

    def list_all(self, *, active_only: bool = False) -> list[BloodBankEntity]:
        banks = list(self._store.blood_banks.values())
        if active_only:
            banks = [b for b in banks if b.is_active]
        return [deepcopy(b) for b in banks]

    def get_by_id(self, bank_id: int) -> BloodBankEntity | None:
        bank = self._store.blood_banks.get(bank_id)
        return deepcopy(bank) if bank else None

    def create(
        self,
        *,
        name: str,
        address: str,
        phone: str,
        latitude: float,
        longitude: float,
        now: datetime,
    ) -> BloodBankEntity:
        bank_id = self._store._next_bank_id
        self._store._next_bank_id += 1
        bank = BloodBankEntity(
            id=bank_id,
            name=name,
            address=address,
            phone=phone,
            latitude=latitude,
            longitude=longitude,
            is_active=True,
            stock_last_updated_at=None,
            created_at=now,
            updated_at=now,
        )
        self._store.blood_banks[bank_id] = bank
        # Atomically initialize all 8 blood groups with 0 units
        self._store.blood_stocks[bank_id] = {}
        for group in ALL_BLOOD_GROUPS:
            stock_id = self._store._next_stock_id
            self._store._next_stock_id += 1
            self._store.blood_stocks[bank_id][group] = BloodStockEntity(
                id=stock_id,
                blood_bank_id=bank_id,
                blood_group=group,
                units_available=0,
                updated_at=now,
            )
        return deepcopy(bank)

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
    ) -> BloodBankEntity | None:
        bank = self._store.blood_banks.get(bank_id)
        if not bank:
            return None
        bank.name = name
        bank.address = address
        bank.phone = phone
        bank.latitude = latitude
        bank.longitude = longitude
        bank.is_active = is_active
        bank.updated_at = now
        return deepcopy(bank)

    def deactivate(self, bank_id: int, *, now: datetime) -> BloodBankEntity | None:
        bank = self._store.blood_banks.get(bank_id)
        if not bank:
            return None
        bank.is_active = False
        bank.updated_at = now
        return deepcopy(bank)

    def touch_stock_timestamp(
        self, bank_id: int, *, now: datetime
    ) -> BloodBankEntity | None:
        bank = self._store.blood_banks.get(bank_id)
        if not bank:
            return None
        bank.stock_last_updated_at = now
        bank.updated_at = now
        return deepcopy(bank)


class InMemoryBloodStockRepository:
    def __init__(self, store: InMemoryDataStore) -> None:
        self._store = store

    def get_by_bank_id(self, bank_id: int) -> list[BloodStockEntity]:
        stock_map = self._store.blood_stocks.get(bank_id)
        if stock_map is None:
            return []
        return [deepcopy(stock_map[group]) for group in ALL_BLOOD_GROUPS]

    def get_active_positive_by_group(
        self, blood_group: BloodGroup
    ) -> list[tuple[BloodBankEntity, BloodStockEntity]]:
        matches: list[tuple[BloodBankEntity, BloodStockEntity]] = []
        for bank_id, bank in self._store.blood_banks.items():
            if not bank.is_active:
                continue
            stock_map = self._store.blood_stocks.get(bank_id, {})
            stock = stock_map.get(blood_group)
            if stock and stock.units_available > 0:
                matches.append((deepcopy(bank), deepcopy(stock)))
        return matches

    def update_bank_stocks(
        self,
        bank_id: int,
        updates: dict[BloodGroup, int],
        *,
        now: datetime,
    ) -> tuple[dict[str, int], dict[str, int], list[BloodStockEntity]]:
        stock_map = self._store.blood_stocks.get(bank_id)
        if stock_map is None:
            raise RepositoryError(f"Stock records missing for blood bank #{bank_id}.")

        old_values: dict[str, int] = {}
        new_values: dict[str, int] = {}

        for group in ALL_BLOOD_GROUPS:
            current = stock_map[group]
            old_values[group.value] = current.units_available
            next_qty = updates[group]
            new_values[group.value] = next_qty
            if current.units_available != next_qty:
                current.units_available = next_qty
                current.updated_at = now

        updated_rows = [deepcopy(stock_map[group]) for group in ALL_BLOOD_GROUPS]
        return old_values, new_values, updated_rows


class InMemoryUserRepository:
    def __init__(self, store: InMemoryDataStore) -> None:
        self._store = store

    def list_staff(
        self,
        *,
        blood_bank_id: int | None = None,
        is_active: bool | None = None,
    ) -> list[UserEntity]:
        result: list[UserEntity] = []
        for user in self._store.users.values():
            if user.role != UserRole.STAFF:
                continue
            if blood_bank_id is not None and user.blood_bank_id != blood_bank_id:
                continue
            if is_active is not None and user.is_active != is_active:
                continue
            result.append(deepcopy(user))
        return result

    def get_by_id(self, user_id: int) -> UserEntity | None:
        user = self._store.users.get(user_id)
        return deepcopy(user) if user else None

    def get_by_username(self, username: str) -> UserEntity | None:
        target = username.strip().lower()
        for user in self._store.users.values():
            if user.username.lower() == target:
                return deepcopy(user)
        return None

    def create_user(
        self,
        *,
        username: str,
        role: UserRole,
        blood_bank_id: int | None,
        now: datetime,
        password_placeholder: str = "",
    ) -> UserEntity:
        user_id = self._store._next_user_id
        self._store._next_user_id += 1
        user = UserEntity(
            id=user_id,
            username=username,
            role=role,
            blood_bank_id=blood_bank_id,
            is_active=True,
            created_at=now,
            updated_at=now,
            password_placeholder=password_placeholder,
        )
        self._store.users[user_id] = user
        return deepcopy(user)

    def update_staff(
        self,
        user_id: int,
        *,
        is_active: bool | None = None,
        blood_bank_id: int | None = None,
        now: datetime,
    ) -> UserEntity | None:
        user = self._store.users.get(user_id)
        if not user or user.role != UserRole.STAFF:
            return None
        if is_active is not None:
            user.is_active = is_active
        if blood_bank_id is not None:
            user.blood_bank_id = blood_bank_id
        user.updated_at = now
        return deepcopy(user)


class InMemoryStockUpdateLogRepository:
    def __init__(self, store: InMemoryDataStore) -> None:
        self._store = store

    def list_by_bank_id(
        self, bank_id: int, *, limit: int = 20, offset: int = 0
    ) -> list[StockUpdateLogEntity]:
        matching = [
            log for log in self._store.stock_logs if log.blood_bank_id == bank_id
        ]
        matching.sort(key=lambda item: item.updated_at, reverse=True)
        return [deepcopy(item) for item in matching[offset : offset + limit]]

    def create_log(
        self,
        *,
        blood_bank_id: int,
        user_id: int | None,
        old_values: dict[str, int],
        new_values: dict[str, int],
        now: datetime,
    ) -> StockUpdateLogEntity:
        log_id = self._store._next_log_id
        self._store._next_log_id += 1
        entry = StockUpdateLogEntity(
            id=log_id,
            blood_bank_id=blood_bank_id,
            user_id=user_id,
            old_values=dict(old_values),
            new_values=dict(new_values),
            updated_at=now,
        )
        self._store.stock_logs.append(entry)
        return deepcopy(entry)


_default_store = InMemoryDataStore(seed_demo_data=True)


def get_default_store() -> InMemoryDataStore:
    """Return the shared Phase 03 in-memory store for FastAPI app lifecycle."""
    return _default_store
