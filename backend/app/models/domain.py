from dataclasses import dataclass
from datetime import datetime

from app.core.constants import BloodGroup, UserRole


@dataclass
class BloodBankEntity:
    id: int
    name: str
    address: str
    phone: str
    latitude: float
    longitude: float
    is_active: bool
    stock_last_updated_at: datetime | None
    created_at: datetime
    updated_at: datetime


@dataclass
class BloodStockEntity:
    id: int
    blood_bank_id: int
    blood_group: BloodGroup
    units_available: int
    updated_at: datetime


@dataclass
class UserEntity:
    id: int
    username: str
    role: UserRole
    blood_bank_id: int | None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    # Phase 05 will store Argon2id password_hash here; Phase 03 keeps no plaintext passwords.
    password_placeholder: str = ""


@dataclass
class StockUpdateLogEntity:
    id: int
    blood_bank_id: int
    user_id: int | None
    old_values: dict[str, int]
    new_values: dict[str, int]
    updated_at: datetime
