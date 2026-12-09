from datetime import datetime
from pydantic import BaseModel, Field, model_validator

from app.core.constants import ALL_BLOOD_GROUPS, BloodGroup


class StockItemInput(BaseModel):
    blood_group: BloodGroup
    units_available: int = Field(..., ge=0)


class StockUpdateRequest(BaseModel):
    stocks: list[StockItemInput]

    @model_validator(mode="after")
    def validate_all_eight_groups(self) -> "StockUpdateRequest":
        groups = [item.blood_group for item in self.stocks]
        if len(groups) != len(set(groups)):
            raise ValueError("Duplicate blood groups are not allowed in stock update payload.")
        if set(groups) != set(ALL_BLOOD_GROUPS):
            raise ValueError(
                "All eight blood groups (A+, A-, B+, B-, AB+, AB-, O+, O-) must be provided."
            )
        return self


class StockItemResponse(BaseModel):
    blood_group: BloodGroup
    units_available: int = Field(..., ge=0)
    updated_at: datetime


class BankSummaryResponse(BaseModel):
    id: int
    name: str
    address: str
    phone: str
    is_active: bool
    stock_last_updated_at: datetime | None


class BankStockOverviewResponse(BaseModel):
    blood_bank: BankSummaryResponse
    stocks: list[StockItemResponse]


class StockUpdateLogResponse(BaseModel):
    id: int
    blood_bank_id: int
    updated_by_user_id: int | None
    updated_by_username: str | None
    old_values: dict[str, int]
    new_values: dict[str, int]
    updated_at: datetime
