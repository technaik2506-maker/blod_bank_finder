from fastapi import APIRouter, Depends, Query, status

from app.api.deps import get_admin_service, require_admin
from app.models.domain import UserEntity
from app.schemas.blood_bank import (
    BloodBankCreate,
    BloodBankDeactivateResponse,
    BloodBankResponse,
    BloodBankUpdate,
)
from app.schemas.user import StaffCreateRequest, StaffUpdateRequest, UserResponse
from app.services.admin_service import AdminService

router = APIRouter(
    prefix="/admin",
    tags=["Admin (Auth Required - Phase 05)"],
    dependencies=[Depends(require_admin)],
)


@router.post(
    "/blood-banks",
    response_model=BloodBankResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Blood Bank",
)
def create_blood_bank(
    payload: BloodBankCreate,
    _admin: UserEntity = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service),
) -> BloodBankResponse:
    return admin_service.create_blood_bank(payload)


@router.get(
    "/blood-banks",
    response_model=list[BloodBankResponse],
    summary="List All Blood Banks",
)
def list_blood_banks(
    is_active: bool | None = Query(default=None),
    search: str | None = Query(default=None),
    _admin: UserEntity = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service),
) -> list[BloodBankResponse]:
    return admin_service.list_blood_banks(is_active=is_active, search=search)


@router.get(
    "/blood-banks/{bank_id}",
    response_model=BloodBankResponse,
    summary="Get Single Blood Bank",
)
def get_blood_bank(
    bank_id: int,
    _admin: UserEntity = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service),
) -> BloodBankResponse:
    return admin_service.get_blood_bank(bank_id)


@router.put(
    "/blood-banks/{bank_id}",
    response_model=BloodBankResponse,
    summary="Update Blood Bank",
)
def update_blood_bank(
    bank_id: int,
    payload: BloodBankUpdate,
    _admin: UserEntity = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service),
) -> BloodBankResponse:
    return admin_service.update_blood_bank(bank_id, payload)


@router.patch(
    "/blood-banks/{bank_id}/deactivate",
    response_model=BloodBankDeactivateResponse,
    summary="Deactivate Blood Bank",
)
def deactivate_blood_bank(
    bank_id: int,
    _admin: UserEntity = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service),
) -> BloodBankDeactivateResponse:
    return admin_service.deactivate_blood_bank(bank_id)


@router.post(
    "/staff",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Staff Account",
)
def create_staff_account(
    payload: StaffCreateRequest,
    _admin: UserEntity = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service),
) -> UserResponse:
    return admin_service.create_staff_account(payload)


@router.get(
    "/staff",
    response_model=list[UserResponse],
    summary="List Staff Accounts",
)
def list_staff_accounts(
    blood_bank_id: int | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    _admin: UserEntity = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service),
) -> list[UserResponse]:
    return admin_service.list_staff_accounts(
        blood_bank_id=blood_bank_id, is_active=is_active
    )


@router.patch(
    "/staff/{user_id}",
    response_model=UserResponse,
    summary="Update Staff Access or Bank Assignment",
)
def update_staff_account(
    user_id: int,
    payload: StaffUpdateRequest,
    _admin: UserEntity = Depends(require_admin),
    admin_service: AdminService = Depends(get_admin_service),
) -> UserResponse:
    return admin_service.update_staff_account(user_id, payload)
