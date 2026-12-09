"""Wholesale order and order line-item models."""

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.mixins import BusinessOwnedMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Order(UUIDPrimaryKeyMixin, BusinessOwnedMixin, TimestampMixin, Base):
    """Order draft or approved order belonging to a business and retailer."""

    __tablename__ = "orders"
    __table_args__ = (
        UniqueConstraint("business_id", "order_number", name="business_order_number"),
        UniqueConstraint("business_id", "source_message_id", name="business_source_message"),
        CheckConstraint(
            "status IN ('received', 'processing', 'needs_clarification', "
            "'pending_approval', 'confirmed', 'approved', 'rejected', "
            "'scheduled', 'dispatched', 'delivered', 'cancelled')",
            name="valid_status",
        ),
        CheckConstraint(
            "source IN ('whatsapp', 'dashboard', 'ai_assistant')",
            name="valid_source",
        ),
        CheckConstraint(
            "subtotal_amount >= 0 AND tax_amount >= 0 AND total_amount >= 0",
            name="amounts_non_negative",
        ),
        Index("ix_orders_business_status_created", "business_id", "status", "created_at"),
    )

    retailer_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("retailers.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    order_number: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="pending_approval", index=True
    )
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="whatsapp")
    subtotal_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00")
    )
    tax_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00")
    )
    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00")
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_message_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    approved_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("business_users.id", ondelete="SET NULL"),
        nullable=True,
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    requested_delivery_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    scheduled_delivery_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    business: Mapped["Business"] = relationship(back_populates="orders")
    retailer: Mapped["Retailer"] = relationship(back_populates="orders")
    items: Mapped[list["OrderItem"]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )
    approvals: Mapped[list["OrderApproval"]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
        order_by="desc(OrderApproval.created_at)",
    )
    payments: Mapped[list["Payment"]] = relationship(
        back_populates="order",
        order_by="desc(Payment.payment_date)",
    )
    delivery: Mapped["Delivery | None"] = relationship(
        back_populates="order",
        uselist=False,
    )


class OrderItem(UUIDPrimaryKeyMixin, BusinessOwnedMixin, TimestampMixin, Base):
    """Line item belonging to an Order, storing historical price/SKU snapshots."""

    __tablename__ = "order_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint("unit_price >= 0", name="unit_price_non_negative"),
        CheckConstraint("line_total >= 0", name="line_total_non_negative"),
    )

    order_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    product_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    product_name_snapshot: Mapped[str] = mapped_column(String(255), nullable=False)
    sku_snapshot: Mapped[str] = mapped_column(String(64), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    line_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    order: Mapped["Order"] = relationship(back_populates="items")
    product: Mapped["Product"] = relationship(back_populates="order_items")
