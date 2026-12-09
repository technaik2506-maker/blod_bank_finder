"""Initial schema for blood_banks, users, blood_stock, and stock_update_logs.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-09
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    json_dict_type = sa.JSON().with_variant(
        postgresql.JSONB(astext_type=sa.Text()), "postgresql"
    )

    op.create_table(
        "blood_banks",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("address", sa.Text(), nullable=False),
        sa.Column("city", sa.String(length=100), nullable=True),
        sa.Column("state", sa.String(length=100), nullable=True),
        sa.Column("pincode", sa.String(length=20), nullable=True),
        sa.Column("phone", sa.String(length=20), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column(
            "stock_last_updated_at", sa.DateTime(timezone=True), nullable=True
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "latitude >= -90.0 AND latitude <= 90.0",
            name=op.f("ck_blood_banks_latitude_range"),
        ),
        sa.CheckConstraint(
            "longitude >= -180.0 AND longitude <= 180.0",
            name=op.f("ck_blood_banks_longitude_range"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_blood_banks")),
    )
    op.create_index(
        "ix_blood_banks_active_coords",
        "blood_banks",
        ["is_active", "latitude", "longitude"],
        unique=False,
    )

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("username", sa.String(length=64), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("blood_bank_id", sa.Integer(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "role IN ('admin', 'staff')",
            name=op.f("ck_users_role_valid"),
        ),
        sa.CheckConstraint(
            "(role = 'admin' AND blood_bank_id IS NULL) OR "
            "(role = 'staff' AND blood_bank_id IS NOT NULL)",
            name=op.f("ck_users_role_bank_consistency"),
        ),
        sa.ForeignKeyConstraint(
            ["blood_bank_id"],
            ["blood_banks.id"],
            name=op.f("fk_users_blood_bank_id_blood_banks"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("username", name="uq_users_username"),
    )
    op.create_index("ix_users_blood_bank_id", "users", ["blood_bank_id"], unique=False)

    op.create_table(
        "blood_stock",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("blood_bank_id", sa.Integer(), nullable=False),
        sa.Column("blood_group", sa.String(length=4), nullable=False),
        sa.Column("units_available", sa.Integer(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "blood_group IN ('A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-')",
            name=op.f("ck_blood_stock_blood_group_valid"),
        ),
        sa.CheckConstraint(
            "units_available >= 0",
            name=op.f("ck_blood_stock_units_non_negative"),
        ),
        sa.ForeignKeyConstraint(
            ["blood_bank_id"],
            ["blood_banks.id"],
            name=op.f("fk_blood_stock_blood_bank_id_blood_banks"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_blood_stock")),
        sa.UniqueConstraint(
            "blood_bank_id", "blood_group", name="uq_blood_stock_bank_group"
        ),
    )
    op.create_index(
        "ix_blood_stock_group_units",
        "blood_stock",
        ["blood_group", "units_available"],
        unique=False,
    )

    op.create_table(
        "stock_update_logs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("blood_bank_id", sa.Integer(), nullable=False),
        sa.Column("actor_user_id", sa.Integer(), nullable=True),
        sa.Column("old_values", json_dict_type, nullable=False),
        sa.Column("new_values", json_dict_type, nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["actor_user_id"],
            ["users.id"],
            name=op.f("fk_stock_update_logs_actor_user_id_users"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["blood_bank_id"],
            ["blood_banks.id"],
            name=op.f("fk_stock_update_logs_blood_bank_id_blood_banks"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_stock_update_logs")),
    )
    op.create_index(
        "ix_stock_update_logs_actor_user_id",
        "stock_update_logs",
        ["actor_user_id"],
        unique=False,
    )
    op.create_index(
        "ix_stock_update_logs_bank_created",
        "stock_update_logs",
        ["blood_bank_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_stock_update_logs_bank_created", table_name="stock_update_logs")
    op.drop_index("ix_stock_update_logs_actor_user_id", table_name="stock_update_logs")
    op.drop_table("stock_update_logs")

    op.drop_index("ix_blood_stock_group_units", table_name="blood_stock")
    op.drop_table("blood_stock")

    op.drop_index("ix_users_blood_bank_id", table_name="users")
    op.drop_table("users")

    op.drop_index("ix_blood_banks_active_coords", table_name="blood_banks")
    op.drop_table("blood_banks")
