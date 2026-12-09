"""Add deliveries table linked 1-to-1 with confirmed orders.

Revision ID: 0007_deliveries_module
Revises: 0006_payments_module
Create Date: 2026-12-09 18:40:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007_deliveries_module"
down_revision: str | Sequence[str] | None = "0006_payments_module"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "deliveries",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("order_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("delivery_reference", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("delivery_address_snapshot", sa.Text(), nullable=True),
        sa.Column("retailer_name_snapshot", sa.String(length=255), nullable=False),
        sa.Column("retailer_phone_snapshot", sa.String(length=32), nullable=False),
        sa.Column("scheduled_date", sa.Date(), nullable=True),
        sa.Column("dispatched_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("failure_reason", sa.String(length=500), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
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
            "status IN ('scheduled', 'dispatched', 'delivered', 'failed')",
            name=op.f("ck_deliveries_valid_delivery_status"),
        ),
        sa.ForeignKeyConstraint(
            ["business_id"],
            ["businesses.id"],
            name=op.f("fk_deliveries_business_id_businesses"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["order_id"],
            ["orders.id"],
            name=op.f("fk_deliveries_order_id_orders"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_deliveries")),
        sa.UniqueConstraint("business_id", "delivery_reference", name="business_delivery_reference"),
        sa.UniqueConstraint("order_id", name=op.f("uq_deliveries_order_id")),
    )
    op.create_index(op.f("ix_deliveries_business_id"), "deliveries", ["business_id"], unique=False)
    op.create_index(
        "ix_deliveries_business_status_scheduled",
        "deliveries",
        ["business_id", "status", "scheduled_date"],
        unique=False,
    )
    op.create_index(op.f("ix_deliveries_order_id"), "deliveries", ["order_id"], unique=False)
    op.create_index(
        op.f("ix_deliveries_scheduled_date"), "deliveries", ["scheduled_date"], unique=False
    )
    op.create_index(op.f("ix_deliveries_status"), "deliveries", ["status"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_deliveries_status"), table_name="deliveries")
    op.drop_index(op.f("ix_deliveries_scheduled_date"), table_name="deliveries")
    op.drop_index(op.f("ix_deliveries_order_id"), table_name="deliveries")
    op.drop_index("ix_deliveries_business_status_scheduled", table_name="deliveries")
    op.drop_index(op.f("ix_deliveries_business_id"), table_name="deliveries")
    op.drop_table("deliveries")
