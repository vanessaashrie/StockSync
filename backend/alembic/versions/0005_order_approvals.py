"""Add order_approvals audit table with unique order decision constraint.

Revision ID: 0005_order_approvals
Revises: 0004_orders_lifecycle
Create Date: 2026-12-09 18:20:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005_order_approvals"
down_revision: str | Sequence[str] | None = "0004_orders_lifecycle"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "order_approvals",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("order_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("performed_by_user_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("action", sa.String(length=32), nullable=False),
        sa.Column("reason", sa.String(length=500), nullable=True),
        sa.Column("order_total_snapshot", sa.Numeric(precision=12, scale=2), nullable=False),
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
            "action IN ('approved', 'rejected')",
            name=op.f("ck_order_approvals_valid_action"),
        ),
        sa.CheckConstraint(
            "order_total_snapshot >= 0",
            name=op.f("ck_order_approvals_order_total_snapshot_non_negative"),
        ),
        sa.ForeignKeyConstraint(
            ["business_id"],
            ["businesses.id"],
            name=op.f("fk_order_approvals_business_id_businesses"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["order_id"],
            ["orders.id"],
            name=op.f("fk_order_approvals_order_id_orders"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["performed_by_user_id"],
            ["business_users.id"],
            name=op.f("fk_order_approvals_performed_by_user_id_business_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_order_approvals")),
        sa.UniqueConstraint("order_id", name=op.f("uq_order_approvals_order_id")),
    )
    op.create_index(
        "ix_order_approvals_business_created",
        "order_approvals",
        ["business_id", "created_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_order_approvals_business_id"),
        "order_approvals",
        ["business_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_order_approvals_order_id"),
        "order_approvals",
        ["order_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_order_approvals_performed_by_user_id"),
        "order_approvals",
        ["performed_by_user_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_order_approvals_performed_by_user_id"),
        table_name="order_approvals",
    )
    op.drop_index(op.f("ix_order_approvals_order_id"), table_name="order_approvals")
    op.drop_index(op.f("ix_order_approvals_business_id"), table_name="order_approvals")
    op.drop_index("ix_order_approvals_business_created", table_name="order_approvals")
    op.drop_table("order_approvals")
