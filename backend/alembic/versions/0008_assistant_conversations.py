"""Add assistant_conversations and assistant_messages tables.

Revision ID: 0008_assistant_conversations
Revises: 0007_deliveries_module
Create Date: 2026-12-09 19:02:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008_assistant_conversations"
down_revision: str | Sequence[str] | None = "0007_deliveries_module"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "assistant_conversations",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("business_user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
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
        sa.ForeignKeyConstraint(
            ["business_id"],
            ["businesses.id"],
            name=op.f("fk_assistant_conversations_business_id_businesses"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["business_user_id"],
            ["business_users.id"],
            name=op.f("fk_assistant_conversations_business_user_id_business_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_assistant_conversations")),
    )
    op.create_index(
        op.f("ix_assistant_conversations_business_id"),
        "assistant_conversations",
        ["business_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_assistant_conversations_business_user_id"),
        "assistant_conversations",
        ["business_user_id"],
        unique=False,
    )
    op.create_index(
        "ix_assistant_conversations_business_user_updated",
        "assistant_conversations",
        ["business_id", "business_user_id", "updated_at"],
        unique=False,
    )

    op.create_table(
        "assistant_messages",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("conversation_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("tools_used", sa.Text(), nullable=True),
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
            "role IN ('user', 'assistant')",
            name=op.f("ck_assistant_messages_valid_assistant_role"),
        ),
        sa.ForeignKeyConstraint(
            ["business_id"],
            ["businesses.id"],
            name=op.f("fk_assistant_messages_business_id_businesses"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["conversation_id"],
            ["assistant_conversations.id"],
            name=op.f("fk_assistant_messages_conversation_id_assistant_conversations"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_assistant_messages")),
    )
    op.create_index(
        op.f("ix_assistant_messages_business_id"),
        "assistant_messages",
        ["business_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_assistant_messages_conversation_id"),
        "assistant_messages",
        ["conversation_id"],
        unique=False,
    )
    op.create_index(
        "ix_assistant_messages_conversation_created",
        "assistant_messages",
        ["conversation_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_assistant_messages_conversation_created", table_name="assistant_messages")
    op.drop_index(op.f("ix_assistant_messages_conversation_id"), table_name="assistant_messages")
    op.drop_index(op.f("ix_assistant_messages_business_id"), table_name="assistant_messages")
    op.drop_table("assistant_messages")

    op.drop_index(
        "ix_assistant_conversations_business_user_updated",
        table_name="assistant_conversations",
    )
    op.drop_index(
        op.f("ix_assistant_conversations_business_user_id"),
        table_name="assistant_conversations",
    )
    op.drop_index(
        op.f("ix_assistant_conversations_business_id"),
        table_name="assistant_conversations",
    )
    op.drop_table("assistant_conversations")
