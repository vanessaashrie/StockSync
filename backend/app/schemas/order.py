"""Pydantic schemas for Orders listing, creation, editing, cancellation, and details."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator

OrderStatus = Literal[
    "received",
    "processing",
    "needs_clarification",
    "pending_approval",
    "confirmed",
    "approved",
    "rejected",
    "scheduled",
    "dispatched",
    "delivered",
    "cancelled",
]
OrderSource = Literal["whatsapp", "dashboard", "ai_assistant"]
OrderSortField = Literal["created_at", "order_number", "total_amount", "status"]
SortOrder = Literal["asc", "desc"]


class OrderItemInput(BaseModel):
    """Product line requested by the wholesaler (prices are always resolved on backend)."""

    product_id: uuid.UUID
    quantity: int = Field(gt=0)


class OrderCreate(BaseModel):
    """Payload to create a manual wholesale order in pending_approval status."""

    retailer_id: uuid.UUID
    items: list[OrderItemInput] = Field(min_length=1)
    notes: str | None = Field(default=None, max_length=2000)
    requested_delivery_date: date | None = None

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class OrderUpdate(BaseModel):
    """Payload to edit a pending order (status transitions are never accepted here)."""

    items: list[OrderItemInput] | None = Field(default=None, min_length=1)
    notes: str | None = Field(default=None, max_length=2000)
    requested_delivery_date: date | None = None

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class OrderCancelRequest(BaseModel):
    """Optional reason when cancelling a pre-dispatch order."""

    reason: str | None = Field(default=None, max_length=500)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class OrderItemResponse(BaseModel):
    """Serialized line item with snapshot metadata."""

    id: uuid.UUID
    product_id: uuid.UUID
    product_name_snapshot: str
    sku_snapshot: str
    quantity: int
    unit_price: Decimal
    line_total: Decimal


class OrderRetailerSummary(BaseModel):
    """Retailer details embedded in order detail responses."""

    id: uuid.UUID
    shop_name: str
    owner_name: str | None
    phone_number: str
    address: str | None


class OrderListItemResponse(BaseModel):
    """Compact order row for the Orders directory table."""

    id: uuid.UUID
    order_number: str
    retailer_id: uuid.UUID
    retailer_shop_name: str
    status: OrderStatus
    source: OrderSource
    item_count: int
    total_amount: Decimal
    requested_delivery_date: date | None
    created_at: datetime
    updated_at: datetime


class OrderApprovalSummary(BaseModel):
    """Compact approval audit entry embedded in order detail responses."""

    id: uuid.UUID
    action: Literal["approved", "rejected"]
    approval_source: Literal["manual", "automatic"]
    reason: str | None
    order_total_snapshot: Decimal
    performed_by_user_id: uuid.UUID | None
    performed_by_name: str | None
    performed_by_email: str | None
    created_at: datetime


class OrderDetailResponse(BaseModel):
    """Full order details including retailer info, line items, and allowed actions."""

    id: uuid.UUID
    business_id: uuid.UUID
    order_number: str
    status: OrderStatus
    source: OrderSource
    subtotal_amount: Decimal
    tax_amount: Decimal
    total_amount: Decimal
    notes: str | None
    requested_delivery_date: date | None
    scheduled_delivery_date: date | None
    created_at: datetime
    updated_at: datetime
    retailer: OrderRetailerSummary
    items: list[OrderItemResponse]
    approval_history: list[OrderApprovalSummary] = Field(default_factory=list)
    can_edit: bool
    can_cancel: bool


class OrderSummaryMetrics(BaseModel):
    """Business-wide order counts and pending value."""

    total_orders: int
    pending_approval_count: int
    confirmed_count: int
    total_pending_value: Decimal


class OrderListResponse(BaseModel):
    """Paginated Orders response."""

    items: list[OrderListItemResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
    summary: OrderSummaryMetrics
