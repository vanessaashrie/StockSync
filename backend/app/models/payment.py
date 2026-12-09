"""Retailer payment and order settlement model."""

from datetime import date
from decimal import Decimal
import uuid

from sqlalchemy import (
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.mixins import BusinessOwnedMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Payment(UUIDPrimaryKeyMixin, BusinessOwnedMixin, TimestampMixin, Base):
    """Records a payment received from a retailer, optionally allocated to an order."""

    __tablename__ = "payments"
    __table_args__ = (
        CheckConstraint("amount > 0", name="amount_positive"),
        CheckConstraint(
            "payment_method IN ('cash', 'upi', 'bank_transfer')",
            name="valid_payment_method",
        ),
        UniqueConstraint("business_id", "reference_id", name="business_reference_id"),
        Index(
            "ix_payments_business_retailer_date",
            "business_id",
            "retailer_id",
            "payment_date",
        ),
    )

    retailer_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("retailers.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    order_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("orders.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    recorded_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("business_users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    payment_method: Mapped[str] = mapped_column(String(32), nullable=False)
    payment_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    reference_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    retailer: Mapped["Retailer"] = relationship(back_populates="payments")
    order: Mapped["Order | None"] = relationship(back_populates="payments")
    recorded_by: Mapped["BusinessUser | None"] = relationship()
