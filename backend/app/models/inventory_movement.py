"""Immutable inventory movement ledger for stock-in, stock-out, and audit history."""

import uuid

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.mixins import BusinessOwnedMixin, TimestampMixin, UUIDPrimaryKeyMixin


class InventoryMovement(UUIDPrimaryKeyMixin, BusinessOwnedMixin, TimestampMixin, Base):
    """Records every stock quantity change for auditability and negative-stock prevention."""

    __tablename__ = "inventory_movements"
    __table_args__ = (
        CheckConstraint(
            "movement_type IN ('initial_stock', 'stock_in', 'stock_out', 'order_deduction', 'adjustment')",
            name="valid_movement_type",
        ),
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint("previous_stock >= 0", name="previous_stock_non_negative"),
        CheckConstraint("new_stock >= 0", name="new_stock_non_negative"),
        Index(
            "ix_inventory_movements_business_product_created",
            "business_id",
            "product_id",
            "created_at",
        ),
    )

    product_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    performed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("business_users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    movement_type: Mapped[str] = mapped_column(String(32), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    previous_stock: Mapped[int] = mapped_column(Integer, nullable=False)
    new_stock: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(String(255), nullable=False)
    reference_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    reference_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)

    product: Mapped["Product"] = relationship(back_populates="movements")
