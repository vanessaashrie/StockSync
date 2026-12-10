"""WhatsApp incoming message log and idempotency model."""

import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base
from app.models.mixins import BusinessOwnedMixin, TimestampMixin, UUIDPrimaryKeyMixin


class WhatsAppMessage(UUIDPrimaryKeyMixin, BusinessOwnedMixin, TimestampMixin, Base):
    """Tracks incoming WhatsApp messages per business for idempotency and auditability."""

    __tablename__ = "whatsapp_messages"
    __table_args__ = (
        UniqueConstraint("business_id", "wa_message_id", name="business_wa_message"),
        CheckConstraint(
            "processing_status IN ('received', 'order_created', 'needs_clarification', "
            "'unknown_retailer', 'insufficient_stock', 'ignored', 'failed')",
            name="valid_processing_status",
        ),
        Index(
            "ix_whatsapp_messages_business_status_created",
            "business_id",
            "processing_status",
            "created_at",
        ),
    )

    wa_message_id: Mapped[str] = mapped_column(String(128), nullable=False)
    sender_phone: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    retailer_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("retailers.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    order_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("orders.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    message_type: Mapped[str] = mapped_column(String(32), nullable=False, default="text")
    processing_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="received", index=True
    )
    clarification_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_simulated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
