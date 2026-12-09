from contextlib import contextmanager
from datetime import datetime
from typing import Iterator

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.constants import ALL_BLOOD_GROUPS, BloodGroup, UserRole
from app.core.exceptions import ConflictError, NotFoundError, RepositoryError
from app.models.domain import (
    AuthSessionEntity,
    BloodBankEntity,
    BloodStockEntity,
    StockUpdateLogEntity,
    UserEntity,
)
from app.models.orm import (
    AuthSessionModel,
    BloodBankModel,
    BloodStockModel,
    StockUpdateLogModel,
    UserModel,
)
from app.utils.time import ensure_utc


def _to_bank_entity(model: BloodBankModel) -> BloodBankEntity:
    return BloodBankEntity(
        id=model.id,
        name=model.name,
        address=model.address,
        city=model.city,
        state=model.state,
        pincode=model.pincode,
        phone=model.phone,
        latitude=model.latitude,
        longitude=model.longitude,
        is_active=model.is_active,
        stock_last_updated_at=model.stock_last_updated_at,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


def _to_stock_entity(model: BloodStockModel) -> BloodStockEntity:
    return BloodStockEntity(
        id=model.id,
        blood_bank_id=model.blood_bank_id,
        blood_group=BloodGroup(model.blood_group),
        units_available=model.units_available,
        updated_at=model.updated_at,
    )


def _to_user_entity(model: UserModel) -> UserEntity:
    return UserEntity(
        id=model.id,
        username=model.username,
        role=UserRole(model.role),
        blood_bank_id=model.blood_bank_id,
        is_active=model.is_active,
        created_at=model.created_at,
        updated_at=model.updated_at,
        password_hash=model.password_hash,
    )


def _to_auth_session_entity(model: AuthSessionModel) -> AuthSessionEntity:
    return AuthSessionEntity(
        id=model.id,
        user_id=model.user_id,
        family_id=model.family_id,
        token_jti=model.token_jti,
        token_hash=model.token_hash,
        created_at=model.created_at,
        expires_at=model.expires_at,
        last_used_at=model.last_used_at,
        revoked_at=model.revoked_at,
        revoked_reason=model.revoked_reason,
    )


def _to_log_entity(model: StockUpdateLogModel) -> StockUpdateLogEntity:
    return StockUpdateLogEntity(
        id=model.id,
        blood_bank_id=model.blood_bank_id,
        user_id=model.actor_user_id,
        old_values=dict(model.old_values),
        new_values=dict(model.new_values),
        updated_at=model.created_at,
    )


@contextmanager
def _atomic_transaction(session: Session) -> Iterator[None]:
    """Ensure a block executes inside a single atomic DB transaction."""
    if session.in_transaction():
        with session.begin_nested():
            yield
        session.commit()
    else:
        with session.begin():
            yield


class SqlAlchemyBloodBankRepository:
    """PostgreSQL/SQLAlchemy repository for blood_banks."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def list_all(self, *, active_only: bool = False) -> list[BloodBankEntity]:
        stmt = select(BloodBankModel).order_by(BloodBankModel.id.asc())
        if active_only:
            stmt = stmt.where(BloodBankModel.is_active.is_(True))
        rows = self._session.scalars(stmt).all()
        return [_to_bank_entity(row) for row in rows]

    def get_by_id(self, bank_id: int) -> BloodBankEntity | None:
        row = self._session.get(BloodBankModel, bank_id)
        return _to_bank_entity(row) if row else None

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
    ) -> BloodBankEntity:
        try:
            with _atomic_transaction(self._session):
                bank = BloodBankModel(
                    name=name,
                    address=address,
                    city=city,
                    state=state,
                    pincode=pincode,
                    phone=phone,
                    latitude=latitude,
                    longitude=longitude,
                    is_active=True,
                    stock_last_updated_at=None,
                    created_at=now,
                    updated_at=now,
                )
                self._session.add(bank)
                self._session.flush()

                # Atomically initialize all 8 blood groups with zero units
                for group in ALL_BLOOD_GROUPS:
                    self._session.add(
                        BloodStockModel(
                            blood_bank_id=bank.id,
                            blood_group=group.value,
                            units_available=0,
                            updated_at=now,
                        )
                    )
            self._session.refresh(bank)
            return _to_bank_entity(bank)
        except SQLAlchemyError as exc:
            raise RepositoryError("Failed to create blood bank record.") from exc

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
    ) -> BloodBankEntity | None:
        try:
            with _atomic_transaction(self._session):
                bank = self._session.get(BloodBankModel, bank_id)
                if not bank:
                    return None
                bank.name = name
                bank.address = address
                bank.city = city
                bank.state = state
                bank.pincode = pincode
                bank.phone = phone
                bank.latitude = latitude
                bank.longitude = longitude
                bank.is_active = is_active
                bank.updated_at = now
            self._session.refresh(bank)
            return _to_bank_entity(bank)
        except SQLAlchemyError as exc:
            raise RepositoryError("Failed to update blood bank record.") from exc

    def deactivate(self, bank_id: int, *, now: datetime) -> BloodBankEntity | None:
        try:
            with _atomic_transaction(self._session):
                bank = self._session.get(BloodBankModel, bank_id)
                if not bank:
                    return None
                bank.is_active = False
                bank.updated_at = now
            self._session.refresh(bank)
            return _to_bank_entity(bank)
        except SQLAlchemyError as exc:
            raise RepositoryError("Failed to deactivate blood bank.") from exc

    def touch_stock_timestamp(
        self, bank_id: int, *, now: datetime
    ) -> BloodBankEntity | None:
        try:
            with _atomic_transaction(self._session):
                bank = self._session.get(BloodBankModel, bank_id)
                if not bank:
                    return None
                bank.stock_last_updated_at = now
                bank.updated_at = now
            self._session.refresh(bank)
            return _to_bank_entity(bank)
        except SQLAlchemyError as exc:
            raise RepositoryError("Failed to update bank stock timestamp.") from exc


class SqlAlchemyBloodStockRepository:
    """PostgreSQL/SQLAlchemy repository for blood_stock and atomic stock updates."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_bank_id(self, bank_id: int) -> list[BloodStockEntity]:
        stmt = select(BloodStockModel).where(
            BloodStockModel.blood_bank_id == bank_id
        )
        rows = self._session.scalars(stmt).all()
        by_group = {BloodGroup(row.blood_group): row for row in rows}
        return [
            _to_stock_entity(by_group[group])
            for group in ALL_BLOOD_GROUPS
            if group in by_group
        ]

    def get_active_positive_by_group(
        self, blood_group: BloodGroup
    ) -> list[tuple[BloodBankEntity, BloodStockEntity]]:
        stmt = (
            select(BloodBankModel, BloodStockModel)
            .join(
                BloodStockModel,
                BloodStockModel.blood_bank_id == BloodBankModel.id,
            )
            .where(
                BloodBankModel.is_active.is_(True),
                BloodStockModel.blood_group == blood_group.value,
                BloodStockModel.units_available > 0,
            )
        )
        rows = self._session.execute(stmt).all()
        return [
            (_to_bank_entity(bank), _to_stock_entity(stock))
            for bank, stock in rows
        ]

    def apply_stock_update_transaction(
        self,
        bank_id: int,
        updates: dict[BloodGroup, int],
        *,
        actor_user_id: int | None,
        now: datetime,
    ) -> tuple[BloodBankEntity, list[BloodStockEntity], StockUpdateLogEntity]:
        """Atomically read, lock, validate, update 8 stock rows, refresh timestamp, and log audit."""
        if set(updates.keys()) != set(ALL_BLOOD_GROUPS):
            raise ValueError("All eight blood groups must be provided.")
        for group, qty in updates.items():
            if not isinstance(qty, int) or isinstance(qty, bool) or qty < 0:
                raise ValueError(
                    f"Stock quantity for {group.value} must be a non-negative integer."
                )

        use_for_update = (
            self._session.bind is not None
            and self._session.bind.dialect.name == "postgresql"
        )

        try:
            with _atomic_transaction(self._session):
                bank_stmt = select(BloodBankModel).where(BloodBankModel.id == bank_id)
                if use_for_update:
                    bank_stmt = bank_stmt.with_for_update()
                bank = self._session.scalars(bank_stmt).first()
                if not bank:
                    raise NotFoundError(f"Blood bank #{bank_id} was not found.")

                stock_stmt = select(BloodStockModel).where(
                    BloodStockModel.blood_bank_id == bank_id
                )
                if use_for_update:
                    stock_stmt = stock_stmt.with_for_update()
                stock_rows = self._session.scalars(stock_stmt).all()
                by_group = {BloodGroup(row.blood_group): row for row in stock_rows}

                if set(by_group.keys()) != set(ALL_BLOOD_GROUPS):
                    raise RepositoryError(
                        f"Blood bank #{bank_id} does not have all 8 stock records."
                    )

                old_values: dict[str, int] = {}
                new_values: dict[str, int] = {}

                for group in ALL_BLOOD_GROUPS:
                    row = by_group[group]
                    old_values[group.value] = row.units_available
                    next_qty = updates[group]
                    new_values[group.value] = next_qty
                    if row.units_available != next_qty:
                        row.units_available = next_qty
                        row.updated_at = now

                bank.stock_last_updated_at = now
                bank.updated_at = now

                log_entry = StockUpdateLogModel(
                    blood_bank_id=bank_id,
                    actor_user_id=actor_user_id,
                    old_values=old_values,
                    new_values=new_values,
                    created_at=now,
                )
                self._session.add(log_entry)
                self._session.flush()

            self._session.refresh(bank)
            for group in ALL_BLOOD_GROUPS:
                self._session.refresh(by_group[group])
            self._session.refresh(log_entry)

            ordered_stocks = [
                _to_stock_entity(by_group[group]) for group in ALL_BLOOD_GROUPS
            ]
            return _to_bank_entity(bank), ordered_stocks, _to_log_entity(log_entry)
        except NotFoundError:
            raise
        except ValueError:
            raise
        except SQLAlchemyError as exc:
            raise RepositoryError("Atomic stock update transaction failed.") from exc


class SqlAlchemyUserRepository:
    """PostgreSQL/SQLAlchemy repository for users."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def list_staff(
        self,
        *,
        blood_bank_id: int | None = None,
        is_active: bool | None = None,
    ) -> list[UserEntity]:
        stmt = (
            select(UserModel)
            .where(UserModel.role == UserRole.STAFF.value)
            .order_by(UserModel.id.asc())
        )
        if blood_bank_id is not None:
            stmt = stmt.where(UserModel.blood_bank_id == blood_bank_id)
        if is_active is not None:
            stmt = stmt.where(UserModel.is_active.is_(is_active))
        rows = self._session.scalars(stmt).all()
        return [_to_user_entity(row) for row in rows]

    def get_by_id(self, user_id: int) -> UserEntity | None:
        row = self._session.get(UserModel, user_id)
        return _to_user_entity(row) if row else None

    def get_by_username(self, username: str) -> UserEntity | None:
        normalized = username.strip().lower()
        stmt = select(UserModel).where(UserModel.username == normalized)
        row = self._session.scalars(stmt).first()
        return _to_user_entity(row) if row else None

    def list_admins(self) -> list[UserEntity]:
        stmt = (
            select(UserModel)
            .where(UserModel.role == UserRole.ADMIN.value)
            .order_by(UserModel.id.asc())
        )
        rows = self._session.scalars(stmt).all()
        return [_to_user_entity(row) for row in rows]

    def create_user(
        self,
        *,
        username: str,
        password_hash: str,
        role: UserRole,
        blood_bank_id: int | None,
        now: datetime,
    ) -> UserEntity:
        try:
            with _atomic_transaction(self._session):
                user = UserModel(
                    username=username.strip().lower(),
                    password_hash=password_hash,
                    role=role.value,
                    blood_bank_id=blood_bank_id,
                    is_active=True,
                    created_at=now,
                    updated_at=now,
                )
                self._session.add(user)
            self._session.refresh(user)
            return _to_user_entity(user)
        except IntegrityError as exc:
            raise ConflictError(
                f"Username '{username}' already exists or conflicts with database constraints.",
                error_code="DUPLICATE_USERNAME",
            ) from exc
        except SQLAlchemyError as exc:
            raise RepositoryError("Failed to create user record.") from exc

    def update_staff(
        self,
        user_id: int,
        *,
        is_active: bool | None = None,
        blood_bank_id: int | None = None,
        now: datetime,
    ) -> UserEntity | None:
        try:
            with _atomic_transaction(self._session):
                user = self._session.get(UserModel, user_id)
                if not user or user.role != UserRole.STAFF.value:
                    return None
                if is_active is not None:
                    user.is_active = is_active
                if blood_bank_id is not None:
                    user.blood_bank_id = blood_bank_id
                user.updated_at = now
            self._session.refresh(user)
            return _to_user_entity(user)
        except SQLAlchemyError as exc:
            raise RepositoryError("Failed to update staff record.") from exc


class SqlAlchemyStockUpdateLogRepository:
    """PostgreSQL/SQLAlchemy repository for stock_update_logs."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def list_by_bank_id(
        self, bank_id: int, *, limit: int = 20, offset: int = 0
    ) -> list[StockUpdateLogEntity]:
        stmt = (
            select(StockUpdateLogModel)
            .where(StockUpdateLogModel.blood_bank_id == bank_id)
            .order_by(
                StockUpdateLogModel.created_at.desc(),
                StockUpdateLogModel.id.desc(),
            )
            .limit(limit)
            .offset(offset)
        )
        rows = self._session.scalars(stmt).all()
        return [_to_log_entity(row) for row in rows]

    def create_log(
        self,
        *,
        blood_bank_id: int,
        user_id: int | None,
        old_values: dict[str, int],
        new_values: dict[str, int],
        now: datetime,
    ) -> StockUpdateLogEntity:
        try:
            with _atomic_transaction(self._session):
                entry = StockUpdateLogModel(
                    blood_bank_id=blood_bank_id,
                    actor_user_id=user_id,
                    old_values=dict(old_values),
                    new_values=dict(new_values),
                    created_at=now,
                )
                self._session.add(entry)
            self._session.refresh(entry)
            return _to_log_entity(entry)
        except SQLAlchemyError as exc:
            raise RepositoryError("Failed to persist stock update audit log.") from exc


class SqlAlchemyAuthSessionRepository:
    """PostgreSQL/SQLAlchemy repository for refresh-token sessions."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def create_session(
        self,
        *,
        user_id: int,
        family_id: str,
        token_jti: str,
        token_hash: str,
        expires_at: datetime,
        now: datetime,
    ) -> AuthSessionEntity:
        try:
            with _atomic_transaction(self._session):
                row = AuthSessionModel(
                    user_id=user_id,
                    family_id=family_id,
                    token_jti=token_jti,
                    token_hash=token_hash,
                    created_at=now,
                    expires_at=expires_at,
                    last_used_at=now,
                )
                self._session.add(row)
            self._session.refresh(row)
            return _to_auth_session_entity(row)
        except SQLAlchemyError as exc:
            raise RepositoryError("Failed to create authentication session.") from exc

    def get_by_jti(self, token_jti: str) -> AuthSessionEntity | None:
        stmt = select(AuthSessionModel).where(
            AuthSessionModel.token_jti == token_jti
        )
        row = self._session.scalars(stmt).first()
        return _to_auth_session_entity(row) if row else None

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
        use_for_update = (
            self._session.bind is not None
            and self._session.bind.dialect.name == "postgresql"
        )
        try:
            with _atomic_transaction(self._session):
                stmt = select(AuthSessionModel).where(
                    AuthSessionModel.token_jti == current_jti
                )
                if use_for_update:
                    stmt = stmt.with_for_update()
                current = self._session.scalars(stmt).first()
                if not current:
                    return "not_found", None

                if (
                    current.revoked_at is not None
                    or current.token_hash != current_token_hash
                ):
                    self._session.execute(
                        update(AuthSessionModel)
                        .where(
                            AuthSessionModel.family_id == current.family_id,
                            AuthSessionModel.revoked_at.is_(None),
                        )
                        .values(
                            revoked_at=now,
                            revoked_reason="reuse_detected",
                        )
                    )
                    return "reuse_detected", None

                if ensure_utc(current.expires_at) <= ensure_utc(now):
                    current.revoked_at = now
                    current.revoked_reason = "expired"
                    return "expired", None

                current.revoked_at = now
                current.last_used_at = now
                current.revoked_reason = "rotated"

                replacement = AuthSessionModel(
                    user_id=current.user_id,
                    family_id=current.family_id,
                    token_jti=new_jti,
                    token_hash=new_token_hash,
                    created_at=now,
                    expires_at=new_expires_at,
                    last_used_at=now,
                )
                self._session.add(replacement)
                self._session.flush()

            self._session.refresh(replacement)
            return "ok", _to_auth_session_entity(replacement)
        except SQLAlchemyError as exc:
            raise RepositoryError("Failed to rotate refresh session.") from exc

    def revoke_session_by_jti(
        self, token_jti: str, *, reason: str, now: datetime
    ) -> bool:
        try:
            with _atomic_transaction(self._session):
                stmt = select(AuthSessionModel).where(
                    AuthSessionModel.token_jti == token_jti
                )
                row = self._session.scalars(stmt).first()
                if not row:
                    return False
                if row.revoked_at is None:
                    row.revoked_at = now
                    row.revoked_reason = reason
                return True
        except SQLAlchemyError as exc:
            raise RepositoryError("Failed to revoke session.") from exc

    def revoke_family(
        self, family_id: str, *, reason: str, now: datetime
    ) -> int:
        try:
            with _atomic_transaction(self._session):
                result = self._session.execute(
                    update(AuthSessionModel)
                    .where(
                        AuthSessionModel.family_id == family_id,
                        AuthSessionModel.revoked_at.is_(None),
                    )
                    .values(revoked_at=now, revoked_reason=reason)
                )
                return int(result.rowcount or 0)
        except SQLAlchemyError as exc:
            raise RepositoryError("Failed to revoke token family.") from exc
