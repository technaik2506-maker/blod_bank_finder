from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

JSON_DICT_TYPE = JSON().with_variant(JSONB(), "postgresql")


class BloodBankModel(Base):
    """Registered blood bank facility."""

    __tablename__ = "blood_banks"
    __table_args__ = (
        CheckConstraint(
            "latitude >= -90.0 AND latitude <= 90.0",
            name="latitude_range",
        ),
        CheckConstraint(
            "longitude >= -180.0 AND longitude <= 180.0",
            name="longitude_range",
        ),
        Index(
            "ix_blood_banks_active_coords",
            "is_active",
            "latitude",
            "longitude",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    address: Mapped[str] = mapped_column(Text, nullable=False)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    pincode: Mapped[str | None] = mapped_column(String(20), nullable=True)
    phone: Mapped[str] = mapped_column(String(20), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    stock_last_updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    stocks: Mapped[list["BloodStockModel"]] = relationship(
        back_populates="blood_bank",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    staff_users: Mapped[list["UserModel"]] = relationship(
        back_populates="blood_bank",
        passive_deletes=True,
    )
    stock_update_logs: Mapped[list["StockUpdateLogModel"]] = relationship(
        back_populates="blood_bank",
        passive_deletes=True,
    )


class UserModel(Base):
    """Authenticated Staff and Administrator user accounts."""

    __tablename__ = "users"
    __table_args__ = (
        UniqueConstraint("username", name="uq_users_username"),
        CheckConstraint("role IN ('admin', 'staff')", name="role_valid"),
        CheckConstraint(
            "(role = 'admin' AND blood_bank_id IS NULL) OR "
            "(role = 'staff' AND blood_bank_id IS NOT NULL)",
            name="role_bank_consistency",
        ),
        Index("ix_users_blood_bank_id", "blood_bank_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(64), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    blood_bank_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("blood_banks.id", ondelete="RESTRICT"),
        nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    blood_bank: Mapped["BloodBankModel | None"] = relationship(
        back_populates="staff_users"
    )
    stock_update_logs: Mapped[list["StockUpdateLogModel"]] = relationship(
        back_populates="actor_user",
        passive_deletes=True,
    )
    auth_sessions: Mapped[list["AuthSessionModel"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class BloodStockModel(Base):
    """Per-blood-group unit inventory for a blood bank (8 records per bank)."""

    __tablename__ = "blood_stock"
    __table_args__ = (
        UniqueConstraint(
            "blood_bank_id", "blood_group", name="uq_blood_stock_bank_group"
        ),
        CheckConstraint(
            "blood_group IN ('A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-')",
            name="blood_group_valid",
        ),
        CheckConstraint(
            "units_available >= 0",
            name="units_non_negative",
        ),
        Index("ix_blood_stock_group_units", "blood_group", "units_available"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    blood_bank_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("blood_banks.id", ondelete="CASCADE"),
        nullable=False,
    )
    blood_group: Mapped[str] = mapped_column(String(4), nullable=False)
    units_available: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    blood_bank: Mapped["BloodBankModel"] = relationship(back_populates="stocks")


class StockUpdateLogModel(Base):
    """Append-only audit record tracking every stock update transaction."""

    __tablename__ = "stock_update_logs"
    __table_args__ = (
        Index(
            "ix_stock_update_logs_bank_created",
            "blood_bank_id",
            "created_at",
        ),
        Index("ix_stock_update_logs_actor_user_id", "actor_user_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    blood_bank_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("blood_banks.id", ondelete="RESTRICT"),
        nullable=False,
    )
    actor_user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=True,
    )
    old_values: Mapped[dict[str, int]] = mapped_column(JSON_DICT_TYPE, nullable=False)
    new_values: Mapped[dict[str, int]] = mapped_column(JSON_DICT_TYPE, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    blood_bank: Mapped["BloodBankModel"] = relationship(
        back_populates="stock_update_logs"
    )
    actor_user: Mapped["UserModel | None"] = relationship(
        back_populates="stock_update_logs"
    )


class AuthSessionModel(Base):
    """Database-backed refresh-token session store (hashed tokens only)."""

    __tablename__ = "auth_sessions"
    __table_args__ = (
        UniqueConstraint("token_jti", name="uq_auth_sessions_token_jti"),
        UniqueConstraint("token_hash", name="uq_auth_sessions_token_hash"),
        Index("ix_auth_sessions_user_id", "user_id"),
        Index("ix_auth_sessions_family_id", "family_id"),
        Index("ix_auth_sessions_expires_at", "expires_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    family_id: Mapped[str] = mapped_column(String(64), nullable=False)
    token_jti: Mapped[str] = mapped_column(String(64), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    last_used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    revoked_reason: Mapped[str | None] = mapped_column(String(64), nullable=True)

    user: Mapped["UserModel"] = relationship(back_populates="auth_sessions")
