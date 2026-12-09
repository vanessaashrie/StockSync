"""Expand order lifecycle statuses and add requested_delivery_date.

Revision ID: 0004_orders_lifecycle
Revises: 0003_retailer_module
Create Date: 2026-12-09 18:10:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_orders_lifecycle"
down_revision: str | Sequence[str] | None = "0003_retailer_module"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_constraint(op.f("ck_orders_valid_status"), "orders", type_="check")
    op.create_check_constraint(
        "valid_status",
        "orders",
        "status IN ('received', 'processing', 'needs_clarification', "
        "'pending_approval', 'confirmed', 'approved', 'rejected', "
        "'scheduled', 'dispatched', 'delivered', 'cancelled')",
    )
    op.add_column(
        "orders",
        sa.Column("requested_delivery_date", sa.Date(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("orders", "requested_delivery_date")
    op.drop_constraint(op.f("ck_orders_valid_status"), "orders", type_="check")
    op.create_check_constraint(
        "valid_status",
        "orders",
        "status IN ('pending_approval', 'approved', 'rejected', "
        "'scheduled', 'dispatched', 'delivered', 'cancelled')",
    )
