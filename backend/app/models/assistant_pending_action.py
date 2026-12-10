"""Server-side confirmation actions proposed by the AI Assistant."""

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base
from app.models.mixins import BusinessOwnedMixin, TimestampMixin, UUIDPrimaryKeyMixin


class AssistantPendingAction(UUIDPrimaryKeyMixin, BusinessOwnedMixin, TimestampMixin, Base):
    __tablename__ = "assistant_pending_actions"
    __table_args__ = (
        CheckConstraint(
            "operation IN ('stock_in')",
            name="valid_assistant_pending_operation",
        ),
        CheckConstraint(
            "status IN ('pending', 'confirmed', 'cancelled', 'expired')",
            name="valid_assistant_pending_status",
        ),
        CheckConstraint("quantity > 0", name="assistant_pending_quantity_positive"),
        Index(
            "ix_assistant_pending_action_lookup",
            "business_id",
            "business_user_id",
            "status",
            "expires_at",
        ),
    )

    business_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("business_users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    product_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    operation: Mapped[str] = mapped_column(String(32), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )
