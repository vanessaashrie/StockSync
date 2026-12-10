"""Merge the auto-approval and assistant/WhatsApp migration branches.

Revision ID: 0010_feature_merge
Revises: 0009_pending_actions, 0009_whatsapp_messages
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0010_feature_merge"
down_revision: str | tuple[str, str] = (
    "0009_pending_actions",
    "0009_whatsapp_messages",
)
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
