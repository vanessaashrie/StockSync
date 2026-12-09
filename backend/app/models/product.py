"""Product catalog and stock quantity model."""

from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, Index, Integer, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.mixins import BusinessOwnedMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Product(UUIDPrimaryKeyMixin, BusinessOwnedMixin, TimestampMixin, Base):
    """Represents a sellable wholesale SKU owned by a business."""

    __tablename__ = "products"
    __table_args__ = (
        UniqueConstraint("business_id", "sku", name="business_sku"),
        CheckConstraint("purchase_price >= 0", name="purchase_price_non_negative"),
        CheckConstraint("selling_price >= 0", name="selling_price_non_negative"),
        CheckConstraint("stock_quantity >= 0", name="stock_quantity_non_negative"),
        CheckConstraint("minimum_stock_level >= 0", name="minimum_stock_level_non_negative"),
        Index("ix_products_business_active_name", "business_id", "is_active", "name"),
    )

    sku: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    unit: Mapped[str] = mapped_column(String(32), nullable=False, default="unit")
    purchase_price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00")
    )
    selling_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    stock_quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    minimum_stock_level: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    business: Mapped["Business"] = relationship(back_populates="products")
    order_items: Mapped[list["OrderItem"]] = relationship(back_populates="product")
    movements: Mapped[list["InventoryMovement"]] = relationship(
        back_populates="product",
        order_by="desc(InventoryMovement.created_at)",
    )

    @property
    def stock_status(self) -> str:
        """Compute inventory availability status from current stock and minimum threshold."""
        if self.stock_quantity <= 0:
            return "out_of_stock"
        if self.stock_quantity <= self.minimum_stock_level:
            return "low_stock"
        return "in_stock"
