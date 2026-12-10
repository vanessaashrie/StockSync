"""Compatibility migration for databases already stamped at 0011_auto_approval_settings.

Revision ID: 0011_auto_approval_settings
Revises: 0010_feature_merge
"""

from collections.abc import Sequence

revision: str = "0011_auto_approval_settings"
down_revision: str | Sequence[str] | None = "0010_feature_merge"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
