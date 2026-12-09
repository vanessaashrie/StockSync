"""Align retailers table with shop_name, owner_name, and email fields.

Revision ID: 0003_retailer_module
Revises: 0002_inventory_module
Create Date: 2026-12-09 17:30:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_retailer_module"
down_revision: str | Sequence[str] | None = "0002_inventory_module"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Preserve existing retailer name data: move name -> owner_name and backfill shop_name
    op.alter_column(
        "retailers",
        "name",
        new_column_name="owner_name",
        existing_type=sa.String(length=255),
        nullable=True,
    )
    op.execute(
        "UPDATE retailers SET shop_name = COALESCE(NULLIF(TRIM(shop_name), ''), owner_name, 'Unnamed Shop') "
        "WHERE shop_name IS NULL OR TRIM(shop_name) = ''"
    )
    op.alter_column(
        "retailers",
        "shop_name",
        existing_type=sa.String(length=255),
        nullable=False,
    )
    op.add_column("retailers", sa.Column("email", sa.String(length=255), nullable=True))
    op.create_index(
        "ix_retailers_business_active_shop",
        "retailers",
        ["business_id", "is_active", "shop_name"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_retailers_business_active_shop", table_name="retailers")
    op.drop_column("retailers", "email")
    op.alter_column(
        "retailers",
        "shop_name",
        existing_type=sa.String(length=255),
        nullable=True,
    )
    op.execute(
        "UPDATE retailers SET owner_name = COALESCE(NULLIF(TRIM(owner_name), ''), shop_name, 'Unnamed Retailer') "
        "WHERE owner_name IS NULL OR TRIM(owner_name) = ''"
    )
    op.alter_column(
        "retailers",
        "owner_name",
        new_column_name="name",
        existing_type=sa.String(length=255),
        nullable=False,
    )
