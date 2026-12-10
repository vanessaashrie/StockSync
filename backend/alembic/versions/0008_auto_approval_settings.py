"""Add business automatic approval settings and approval source audit field.

Revision ID: 0008_auto_approval_settings
Revises: 0007_deliveries_module
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008_auto_approval_settings"
down_revision: str | Sequence[str] | None = "0007_deliveries_module"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "businesses",
        sa.Column("auto_approval_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column(
        "businesses",
        sa.Column(
            "auto_approval_limit",
            sa.Numeric(precision=12, scale=2),
            nullable=False,
            server_default="10000.00",
        ),
    )
    op.create_check_constraint(
        op.f("ck_businesses_auto_approval_limit_positive"),
        "businesses",
        "auto_approval_limit > 0",
    )

    op.add_column(
        "order_approvals",
        sa.Column(
            "approval_source",
            sa.String(length=16),
            nullable=False,
            server_default="manual",
        ),
    )
    op.create_check_constraint(
        op.f("ck_order_approvals_valid_approval_source"),
        "order_approvals",
        "approval_source IN ('manual', 'automatic')",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("ck_order_approvals_valid_approval_source"),
        "order_approvals",
        type_="check",
    )
    op.drop_column("order_approvals", "approval_source")
    op.drop_constraint(
        op.f("ck_businesses_auto_approval_limit_positive"),
        "businesses",
        type_="check",
    )
    op.drop_column("businesses", "auto_approval_limit")
    op.drop_column("businesses", "auto_approval_enabled")
