"""Add server-side pending AI inventory confirmation actions.

Revision ID: 0009_pending_actions
Revises: 0008_auto_approval_settings
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009_pending_actions"
down_revision: str | Sequence[str] | None = "0008_auto_approval_settings"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "assistant_pending_actions",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("business_user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("product_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("operation", sa.String(length=32), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("operation IN ('stock_in')", name=op.f("ck_assistant_pending_actions_valid_assistant_pending_operation")),
        sa.CheckConstraint("status IN ('pending', 'confirmed', 'cancelled', 'expired')", name=op.f("ck_assistant_pending_actions_valid_assistant_pending_status")),
        sa.CheckConstraint("quantity > 0", name=op.f("ck_assistant_pending_actions_assistant_pending_quantity_positive")),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], name=op.f("fk_assistant_pending_actions_business_id_businesses"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["business_user_id"], ["business_users.id"], name=op.f("fk_assistant_pending_actions_business_user_id_business_users"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], name=op.f("fk_assistant_pending_actions_product_id_products"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_assistant_pending_actions")),
    )
    op.create_index(op.f("ix_assistant_pending_actions_business_id"), "assistant_pending_actions", ["business_id"], unique=False)
    op.create_index(op.f("ix_assistant_pending_actions_business_user_id"), "assistant_pending_actions", ["business_user_id"], unique=False)
    op.create_index(op.f("ix_assistant_pending_actions_product_id"), "assistant_pending_actions", ["product_id"], unique=False)
    op.create_index(op.f("ix_assistant_pending_actions_expires_at"), "assistant_pending_actions", ["expires_at"], unique=False)
    op.create_index(
        "ix_assistant_pending_action_lookup",
        "assistant_pending_actions",
        ["business_id", "business_user_id", "status", "expires_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_assistant_pending_action_lookup", table_name="assistant_pending_actions")
    op.drop_index(op.f("ix_assistant_pending_actions_expires_at"), table_name="assistant_pending_actions")
    op.drop_index(op.f("ix_assistant_pending_actions_product_id"), table_name="assistant_pending_actions")
    op.drop_index(op.f("ix_assistant_pending_actions_business_user_id"), table_name="assistant_pending_actions")
    op.drop_index(op.f("ix_assistant_pending_actions_business_id"), table_name="assistant_pending_actions")
    op.drop_table("assistant_pending_actions")
