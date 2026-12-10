"""Ensure pending inventory action schema exists on upgraded databases."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect

revision: str = "0012_pending_actions"
down_revision: str | Sequence[str] | None = "0011_auto_approval_settings"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)

    if "assistant_pending_actions" not in inspector.get_table_names():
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


def downgrade() -> None:
    if inspect(op.get_bind()).has_table("assistant_pending_actions"):
        op.drop_table("assistant_pending_actions")
