"""Delivery tracking model created atomically upon order confirmation."""

from datetime import date, datetime
import uuid

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.mixins import BusinessOwnedMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Delivery(UUIDPrimaryKeyMixin, BusinessOwnedMixin, TimestampMixin, Base):
    """Represents a single delivery record for a confirmed wholesale order."""

    __tablename__ = "deliveries"
    __table_args__ = (
        UniqueConstraint("order_id", name="order_id"),
        UniqueConstraint("business_id", "delivery_reference", name="business_delivery_reference"),
        CheckConstraint(
            "status IN ('scheduled', 'dispatched', 'delivered', 'failed')",
            name="valid_delivery_status",
        ),
        Index(
            "ix_deliveries_business_status_scheduled",
            "business_id",
            "status",
            "scheduled_date",
        ),
    )

    order_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("orders.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    delivery_reference: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="scheduled", index=True
    )
    delivery_address_snapshot: Mapped[str | None] = mapped_column(Text, nullable=True)
    retailer_name_snapshot: Mapped[str] = mapped_column(String(255), nullable=False)
    retailer_phone_snapshot: Mapped[str] = mapped_column(String(32), nullable=False)
    scheduled_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    dispatched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    failure_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    order: Mapped["Order"] = relationship(back_populates="delivery")
