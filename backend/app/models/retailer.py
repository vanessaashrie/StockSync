"""Retailer / customer model for a wholesaler business."""

from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, Index, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.mixins import BusinessOwnedMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Retailer(UUIDPrimaryKeyMixin, BusinessOwnedMixin, TimestampMixin, Base):
    """Represents a retailer customer buying from a wholesaler."""

    __tablename__ = "retailers"
    __table_args__ = (
        UniqueConstraint("business_id", "phone_number", name="business_phone"),
        CheckConstraint("credit_limit >= 0", name="credit_limit_non_negative"),
        CheckConstraint("outstanding_balance >= 0", name="outstanding_balance_non_negative"),
        Index("ix_retailers_business_active_shop", "business_id", "is_active", "shop_name"),
    )

    shop_name: Mapped[str] = mapped_column(String(255), nullable=False)
    owner_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone_number: Mapped[str] = mapped_column(String(32), nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    whatsapp_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    city: Mapped[str | None] = mapped_column(String(120), nullable=True)
    credit_limit: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00")
    )
    outstanding_balance: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00")
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    business: Mapped["Business"] = relationship(back_populates="retailers")
    orders: Mapped[list["Order"]] = relationship(back_populates="retailer")
    payments: Mapped[list["Payment"]] = relationship(
        back_populates="retailer", order_by="desc(Payment.payment_date)"
    )
