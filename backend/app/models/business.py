"""Wholesaler business tenant model."""

from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class Business(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Represents a wholesaler business tenant in StockSync."""

    __tablename__ = "businesses"
    __table_args__ = (
        CheckConstraint(
            "daily_delivery_capacity >= 0",
            name="daily_delivery_capacity_non_negative",
        ),
        CheckConstraint(
            "auto_approval_limit > 0",
            name="auto_approval_limit_positive",
        ),
    )

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(120), nullable=False, unique=True, index=True)
    gstin: Mapped[str | None] = mapped_column(String(20), nullable=True)
    phone_number: Mapped[str | None] = mapped_column(String(32), nullable=True)
    whatsapp_phone_number_id: Mapped[str | None] = mapped_column(
        String(64), nullable=True, unique=True
    )
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    daily_delivery_capacity: Mapped[int] = mapped_column(Integer, nullable=False, default=50)
    auto_approval_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    auto_approval_limit: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("10000.00")
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    users: Mapped[list["BusinessUser"]] = relationship(
        back_populates="business", cascade="all, delete-orphan"
    )
    products: Mapped[list["Product"]] = relationship(
        back_populates="business", cascade="all, delete-orphan"
    )
    retailers: Mapped[list["Retailer"]] = relationship(
        back_populates="business", cascade="all, delete-orphan"
    )
    orders: Mapped[list["Order"]] = relationship(
        back_populates="business", cascade="all, delete-orphan"
    )
