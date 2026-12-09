from app.core.constants import UserRole
from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.core.security import hash_password
from app.models.domain import BloodBankEntity, UserEntity
from app.repositories.interfaces import BloodBankRepository, UserRepository
from app.schemas.blood_bank import (
    BloodBankCreate,
    BloodBankDeactivateResponse,
    BloodBankResponse,
    BloodBankUpdate,
)
from app.schemas.user import StaffCreateRequest, StaffUpdateRequest, UserResponse
from app.utils.time import ensure_utc, utc_now


class AdminService:
    """Reusable administrative business logic for banks and staff assignments."""

    def __init__(
        self,
        *,
        bank_repo: BloodBankRepository,
        user_repo: UserRepository,
    ) -> None:
        self._bank_repo = bank_repo
        self._user_repo = user_repo

    @staticmethod
    def _to_bank_response(bank: BloodBankEntity) -> BloodBankResponse:
        return BloodBankResponse(
            id=bank.id,
            name=bank.name,
            address=bank.address,
            city=bank.city,
            state=bank.state,
            pincode=bank.pincode,
            phone=bank.phone,
            latitude=bank.latitude,
            longitude=bank.longitude,
            is_active=bank.is_active,
            stock_last_updated_at=(
                ensure_utc(bank.stock_last_updated_at)
                if bank.stock_last_updated_at
                else None
            ),
            created_at=ensure_utc(bank.created_at),
            updated_at=ensure_utc(bank.updated_at),
        )

    def _to_user_response(self, user: UserEntity) -> UserResponse:
        bank_name: str | None = None
        if user.blood_bank_id is not None:
            bank = self._bank_repo.get_by_id(user.blood_bank_id)
            bank_name = bank.name if bank else None
        return UserResponse(
            id=user.id,
            username=user.username,
            role=user.role,
            blood_bank_id=user.blood_bank_id,
            blood_bank_name=bank_name,
            is_active=user.is_active,
            created_at=ensure_utc(user.created_at),
        )

    def create_blood_bank(self, payload: BloodBankCreate) -> BloodBankResponse:
        created = self._bank_repo.create(
            name=payload.name,
            address=payload.address,
            city=payload.city,
            state=payload.state,
            pincode=payload.pincode,
            phone=payload.phone,
            latitude=payload.latitude,
            longitude=payload.longitude,
            now=utc_now(),
        )
        return self._to_bank_response(created)

    def list_blood_banks(
        self,
        *,
        is_active: bool | None = None,
        search: str | None = None,
    ) -> list[BloodBankResponse]:
        banks = self._bank_repo.list_all(active_only=False)
        if is_active is not None:
            banks = [b for b in banks if b.is_active == is_active]
        if search and search.strip():
            needle = search.strip().lower()
            banks = [
                b
                for b in banks
                if needle in b.name.lower()
                or needle in b.address.lower()
                or needle in b.phone.lower()
            ]
        return [self._to_bank_response(b) for b in banks]

    def get_blood_bank(self, bank_id: int) -> BloodBankResponse:
        bank = self._bank_repo.get_by_id(bank_id)
        if not bank:
            raise NotFoundError(f"Blood bank #{bank_id} was not found.")
        return self._to_bank_response(bank)

    def update_blood_bank(
        self, bank_id: int, payload: BloodBankUpdate
    ) -> BloodBankResponse:
        updated = self._bank_repo.update(
            bank_id,
            name=payload.name,
            address=payload.address,
            city=payload.city,
            state=payload.state,
            pincode=payload.pincode,
            phone=payload.phone,
            latitude=payload.latitude,
            longitude=payload.longitude,
            is_active=payload.is_active,
            now=utc_now(),
        )
        if not updated:
            raise NotFoundError(f"Blood bank #{bank_id} was not found.")
        return self._to_bank_response(updated)

    def deactivate_blood_bank(self, bank_id: int) -> BloodBankDeactivateResponse:
        deactivated = self._bank_repo.deactivate(bank_id, now=utc_now())
        if not deactivated:
            raise NotFoundError(f"Blood bank #{bank_id} was not found.")
        return BloodBankDeactivateResponse(
            id=deactivated.id,
            is_active=deactivated.is_active,
            message="Blood bank deactivated successfully.",
        )

    def create_staff_account(self, payload: StaffCreateRequest) -> UserResponse:
        existing = self._user_repo.get_by_username(payload.username)
        if existing:
            raise ConflictError(
                f"Username '{payload.username}' is already taken.",
                error_code="DUPLICATE_USERNAME",
            )

        bank = self._bank_repo.get_by_id(payload.blood_bank_id)
        if not bank:
            raise NotFoundError(
                f"Assigned blood bank #{payload.blood_bank_id} does not exist."
            )

        try:
            password_hash = hash_password(payload.password)
        except ValueError as exc:
            raise BadRequestError(str(exc), error_code="INVALID_PASSWORD") from exc

        user = self._user_repo.create_user(
            username=payload.username,
            password_hash=password_hash,
            role=UserRole.STAFF,
            blood_bank_id=bank.id,
            now=utc_now(),
        )
        return self._to_user_response(user)

    def list_staff_accounts(
        self,
        *,
        blood_bank_id: int | None = None,
        is_active: bool | None = None,
    ) -> list[UserResponse]:
        staff_list = self._user_repo.list_staff(
            blood_bank_id=blood_bank_id, is_active=is_active
        )
        return [self._to_user_response(u) for u in staff_list]

    def update_staff_account(
        self, user_id: int, payload: StaffUpdateRequest
    ) -> UserResponse:
        if payload.blood_bank_id is not None:
            bank = self._bank_repo.get_by_id(payload.blood_bank_id)
            if not bank:
                raise NotFoundError(
                    f"Assigned blood bank #{payload.blood_bank_id} does not exist."
                )

        updated = self._user_repo.update_staff(
            user_id,
            is_active=payload.is_active,
            blood_bank_id=payload.blood_bank_id,
            now=utc_now(),
        )
        if not updated:
            raise NotFoundError(f"Staff account #{user_id} was not found.")
        return self._to_user_response(updated)
