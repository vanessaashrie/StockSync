"""Add whatsapp_messages table for webhook idempotency and auditability.

Revision ID: 0009_whatsapp_messages
Revises: 0008_assistant_conversations
Create Date: 2026-12-10 00:10:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009_whatsapp_messages"
down_revision: str | Sequence[str] | None = "0008_assistant_conversations"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "whatsapp_messages",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("wa_message_id", sa.String(length=128), nullable=False),
        sa.Column("sender_phone", sa.String(length=32), nullable=False),
        sa.Column("retailer_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("order_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("message_type", sa.String(length=32), nullable=False, server_default="text"),
        sa.Column(
            "processing_status",
            sa.String(length=32),
            nullable=False,
            server_default="received",
        ),
        sa.Column("clarification_reason", sa.Text(), nullable=True),
        sa.Column("is_simulated", sa.Boolean(), nullable=False, server_default=sa.false()),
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
            "processing_status IN ('received', 'order_created', 'needs_clarification', "
            "'unknown_retailer', 'insufficient_stock', 'ignored', 'failed')",
            name=op.f("ck_whatsapp_messages_valid_processing_status"),
        ),
        sa.ForeignKeyConstraint(
            ["business_id"],
            ["businesses.id"],
            name=op.f("fk_whatsapp_messages_business_id_businesses"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["order_id"],
            ["orders.id"],
            name=op.f("fk_whatsapp_messages_order_id_orders"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["retailer_id"],
            ["retailers.id"],
            name=op.f("fk_whatsapp_messages_retailer_id_retailers"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_whatsapp_messages")),
        sa.UniqueConstraint(
            "business_id",
            "wa_message_id",
            name=op.f("uq_whatsapp_messages_business_wa_message"),
        ),
    )
    op.create_index(
        op.f("ix_whatsapp_messages_business_id"),
        "whatsapp_messages",
        ["business_id"],
        unique=False,
    )
    op.create_index(
        "ix_whatsapp_messages_business_status_created",
        "whatsapp_messages",
        ["business_id", "processing_status", "created_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_whatsapp_messages_order_id"),
        "whatsapp_messages",
        ["order_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_whatsapp_messages_processing_status"),
        "whatsapp_messages",
        ["processing_status"],
        unique=False,
    )
    op.create_index(
        op.f("ix_whatsapp_messages_retailer_id"),
        "whatsapp_messages",
        ["retailer_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_whatsapp_messages_sender_phone"),
        "whatsapp_messages",
        ["sender_phone"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_whatsapp_messages_sender_phone"), table_name="whatsapp_messages")
    op.drop_index(op.f("ix_whatsapp_messages_retailer_id"), table_name="whatsapp_messages")
    op.drop_index(op.f("ix_whatsapp_messages_processing_status"), table_name="whatsapp_messages")
    op.drop_index(op.f("ix_whatsapp_messages_order_id"), table_name="whatsapp_messages")
    op.drop_index("ix_whatsapp_messages_business_status_created", table_name="whatsapp_messages")
    op.drop_index(op.f("ix_whatsapp_messages_business_id"), table_name="whatsapp_messages")
    op.drop_table("whatsapp_messages")
