from fastapi import APIRouter, Depends, Query

from app.api.deps import get_stock_service, require_staff
from app.models.domain import UserEntity
from app.schemas.stock import (
    BankStockOverviewResponse,
    StockUpdateLogResponse,
    StockUpdateRequest,
)
from app.services.stock_service import StockService

router = APIRouter(prefix="/staff", tags=["Staff (Auth Required - Phase 05)"])


@router.get(
    "/blood-stock",
    response_model=BankStockOverviewResponse,
    summary="Get Assigned Blood Bank Stock",
    description="Protected staff endpoint (enforced in Phase 05). Resolves blood bank strictly from authenticated identity.",
)
def get_staff_blood_stock(
    current_user: UserEntity = Depends(require_staff),
    stock_service: StockService = Depends(get_stock_service),
) -> BankStockOverviewResponse:
    assert current_user.blood_bank_id is not None
    return stock_service.get_bank_stock_overview(current_user.blood_bank_id)


@router.put(
    "/blood-stock",
    response_model=BankStockOverviewResponse,
    summary="Update Assigned Blood Bank Stock",
    description="Protected staff endpoint (enforced in Phase 05). Updates all 8 blood groups for the staff member's assigned bank.",
)
def update_staff_blood_stock(
    payload: StockUpdateRequest,
    current_user: UserEntity = Depends(require_staff),
    stock_service: StockService = Depends(get_stock_service),
) -> BankStockOverviewResponse:
    assert current_user.blood_bank_id is not None
    return stock_service.update_bank_stock(
        current_user.blood_bank_id,
        payload,
        updated_by_user_id=current_user.id,
    )


@router.get(
    "/stock-history",
    response_model=list[StockUpdateLogResponse],
    summary="Get Assigned Bank Stock Update History",
    description="Protected staff endpoint (enforced in Phase 05). Returns stock audit logs for the assigned bank.",
)
def get_staff_stock_history(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: UserEntity = Depends(require_staff),
    stock_service: StockService = Depends(get_stock_service),
) -> list[StockUpdateLogResponse]:
    assert current_user.blood_bank_id is not None
    return stock_service.get_stock_history(
        current_user.blood_bank_id, limit=limit, offset=offset
    )
