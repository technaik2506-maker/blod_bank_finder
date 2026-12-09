from app.core.exceptions import NotFoundError
from app.repositories.interfaces import (
    BloodBankRepository,
    BloodStockRepository,
    StockUpdateLogRepository,
    UserRepository,
)
from app.schemas.stock import (
    BankStockOverviewResponse,
    BankSummaryResponse,
    StockItemResponse,
    StockUpdateLogResponse,
    StockUpdateRequest,
)
from app.utils.time import ensure_utc, utc_now


class StockService:
    """Reusable business logic for blood bank stock retrieval and updates."""

    def __init__(
        self,
        *,
        bank_repo: BloodBankRepository,
        stock_repo: BloodStockRepository,
        log_repo: StockUpdateLogRepository,
        user_repo: UserRepository,
    ) -> None:
        self._bank_repo = bank_repo
        self._stock_repo = stock_repo
        self._log_repo = log_repo
        self._user_repo = user_repo

    def get_bank_stock_overview(self, bank_id: int) -> BankStockOverviewResponse:
        bank = self._bank_repo.get_by_id(bank_id)
        if not bank:
            raise NotFoundError(f"Blood bank #{bank_id} was not found.")

        stocks = self._stock_repo.get_by_bank_id(bank_id)
        return BankStockOverviewResponse(
            blood_bank=BankSummaryResponse(
                id=bank.id,
                name=bank.name,
                address=bank.address,
                phone=bank.phone,
                is_active=bank.is_active,
                stock_last_updated_at=(
                    ensure_utc(bank.stock_last_updated_at)
                    if bank.stock_last_updated_at
                    else None
                ),
            ),
            stocks=[
                StockItemResponse(
                    blood_group=row.blood_group,
                    units_available=row.units_available,
                    updated_at=ensure_utc(row.updated_at),
                )
                for row in stocks
            ],
        )

    def update_bank_stock(
        self,
        bank_id: int,
        payload: StockUpdateRequest,
        *,
        updated_by_user_id: int | None = None,
    ) -> BankStockOverviewResponse:
        bank = self._bank_repo.get_by_id(bank_id)
        if not bank:
            raise NotFoundError(f"Blood bank #{bank_id} was not found.")

        now = utc_now()
        updates = {
            item.blood_group: item.units_available for item in payload.stocks
        }
        old_values, new_values, updated_rows = self._stock_repo.update_bank_stocks(
            bank_id, updates, now=now
        )
        updated_bank = self._bank_repo.touch_stock_timestamp(bank_id, now=now)
        assert updated_bank is not None

        self._log_repo.create_log(
            blood_bank_id=bank_id,
            user_id=updated_by_user_id,
            old_values=old_values,
            new_values=new_values,
            now=now,
        )

        return BankStockOverviewResponse(
            blood_bank=BankSummaryResponse(
                id=updated_bank.id,
                name=updated_bank.name,
                address=updated_bank.address,
                phone=updated_bank.phone,
                is_active=updated_bank.is_active,
                stock_last_updated_at=(
                    ensure_utc(updated_bank.stock_last_updated_at)
                    if updated_bank.stock_last_updated_at
                    else None
                ),
            ),
            stocks=[
                StockItemResponse(
                    blood_group=row.blood_group,
                    units_available=row.units_available,
                    updated_at=ensure_utc(row.updated_at),
                )
                for row in updated_rows
            ],
        )

    def get_stock_history(
        self, bank_id: int, *, limit: int = 20, offset: int = 0
    ) -> list[StockUpdateLogResponse]:
        bank = self._bank_repo.get_by_id(bank_id)
        if not bank:
            raise NotFoundError(f"Blood bank #{bank_id} was not found.")

        logs = self._log_repo.list_by_bank_id(bank_id, limit=limit, offset=offset)
        responses: list[StockUpdateLogResponse] = []
        for entry in logs:
            username: str | None = None
            if entry.user_id is not None:
                user = self._user_repo.get_by_id(entry.user_id)
                username = user.username if user else None
            responses.append(
                StockUpdateLogResponse(
                    id=entry.id,
                    blood_bank_id=entry.blood_bank_id,
                    updated_by_user_id=entry.user_id,
                    updated_by_username=username,
                    old_values=entry.old_values,
                    new_values=entry.new_values,
                    updated_at=ensure_utc(entry.updated_at),
                )
            )
        return responses
