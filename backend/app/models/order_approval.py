"""Persistent audit trail for order approval and rejection decisions."""

import uuid
from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Index, Numeric, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.mixins import BusinessOwnedMixin, TimestampMixin, UUIDPrimaryKeyMixin


class OrderApproval(UUIDPrimaryKeyMixin, BusinessOwnedMixin, TimestampMixin, Base):
    """Records a single terminal approval or rejection decision for an order."""

    __tablename__ = "order_approvals"
    __table_args__ = (
        UniqueConstraint("order_id", name="order_id"),
        CheckConstraint("action IN ('approved', 'rejected')", name="valid_action"),
        CheckConstraint(
            "approval_source IN ('manual', 'automatic')",
            name="valid_approval_source",
        ),
        CheckConstraint(
            "order_total_snapshot >= 0", name="order_total_snapshot_non_negative"
        ),
        Index(
            "ix_order_approvals_business_created",
            "business_id",
            "created_at",
        ),
    )

    order_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    performed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("business_users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    approval_source: Mapped[str] = mapped_column(
        String(16), nullable=False, default="manual"
    )
    reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    order_total_snapshot: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    order: Mapped["Order"] = relationship(back_populates="approvals")
    performed_by: Mapped["BusinessUser | None"] = relationship()
