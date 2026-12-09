"""Pydantic schemas for Inventory products and stock movement history."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

StockStatus = Literal["in_stock", "low_stock", "out_of_stock"]
MovementType = Literal["initial_stock", "stock_in", "stock_out", "order_deduction", "adjustment"]
ProductSortField = Literal[
    "name",
    "sku",
    "category",
    "purchase_price",
    "selling_price",
    "stock_quantity",
    "updated_at",
]
SortOrder = Literal["asc", "desc"]


def _clean_required_text(value: str, field_label: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field_label} cannot be blank.")
    return cleaned


class ProductCreate(BaseModel):
    """Payload to create a new product in the authenticated business catalog."""

    name: str = Field(min_length=1, max_length=255)
    sku: str = Field(min_length=1, max_length=64)
    category: str | None = Field(default=None, max_length=120)
    unit: str = Field(default="unit", min_length=1, max_length=32)
    purchase_price: Decimal = Field(gt=Decimal("0"), max_digits=12, decimal_places=2)
    selling_price: Decimal = Field(gt=Decimal("0"), max_digits=12, decimal_places=2)
    stock_quantity: int = Field(default=0, ge=0)
    minimum_stock_level: int = Field(default=0, ge=0)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return _clean_required_text(value, "Product name")

    @field_validator("sku")
    @classmethod
    def validate_sku(cls, value: str) -> str:
        return _clean_required_text(value, "SKU").upper()

    @field_validator("unit")
    @classmethod
    def validate_unit(cls, value: str) -> str:
        return _clean_required_text(value, "Unit")

    @field_validator("category")
    @classmethod
    def validate_category(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ProductUpdate(BaseModel):
    """Payload to edit product metadata (stock_quantity must go through stock adjustments)."""

    name: str | None = Field(default=None, min_length=1, max_length=255)
    sku: str | None = Field(default=None, min_length=1, max_length=64)
    category: str | None = Field(default=None, max_length=120)
    unit: str | None = Field(default=None, min_length=1, max_length=32)
    purchase_price: Decimal | None = Field(default=None, gt=Decimal("0"), max_digits=12, decimal_places=2)
    selling_price: Decimal | None = Field(default=None, gt=Decimal("0"), max_digits=12, decimal_places=2)
    minimum_stock_level: int | None = Field(default=None, ge=0)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str | None) -> str | None:
        return _clean_required_text(value, "Product name") if value is not None else None

    @field_validator("sku")
    @classmethod
    def validate_sku(cls, value: str | None) -> str | None:
        return _clean_required_text(value, "SKU").upper() if value is not None else None

    @field_validator("unit")
    @classmethod
    def validate_unit(cls, value: str | None) -> str | None:
        return _clean_required_text(value, "Unit") if value is not None else None

    @field_validator("category")
    @classmethod
    def validate_category(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ProductResponse(BaseModel):
    """Serialized product returned to the frontend."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    business_id: uuid.UUID
    name: str
    sku: str
    category: str | None
    unit: str
    purchase_price: Decimal
    selling_price: Decimal
    stock_quantity: int
    minimum_stock_level: int
    stock_status: StockStatus
    is_active: bool
    created_at: datetime
    updated_at: datetime


class InventorySummary(BaseModel):
    """Aggregate inventory counts for the authenticated business."""

    total_products: int
    in_stock_count: int
    low_stock_count: int
    out_of_stock_count: int


class ProductListResponse(BaseModel):
    """Paginated product catalog response with filter metadata."""

    items: list[ProductResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
    categories: list[str]
    summary: InventorySummary


class StockAdjustmentRequest(BaseModel):
    """Validated stock-in or stock-out adjustment request."""

    movement_type: Literal["stock_in", "stock_out"]
    quantity: int = Field(gt=0)
    reason: str = Field(min_length=3, max_length=255)

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        cleaned = _clean_required_text(value, "Adjustment reason")
        if len(cleaned) < 3:
            raise ValueError("Adjustment reason must be at least 3 characters.")
        return cleaned


class InventoryMovementResponse(BaseModel):
    """Serialized inventory movement audit record."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    business_id: uuid.UUID
    product_id: uuid.UUID
    performed_by_user_id: uuid.UUID | None
    movement_type: MovementType
    quantity: int
    previous_stock: int
    new_stock: int
    reason: str
    created_at: datetime


class StockAdjustmentResponse(BaseModel):
    """Combined response returning updated product state and the recorded movement."""

    product: ProductResponse
    movement: InventoryMovementResponse


class InventoryMovementListResponse(BaseModel):
    """Paginated movement history for a product."""

    items: list[InventoryMovementResponse]
    total: int
    page: int
    page_size: int
