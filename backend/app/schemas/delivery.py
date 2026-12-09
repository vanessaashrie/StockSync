"""Pydantic schemas for Delivery dashboard, details, and status transitions."""

from datetime import date, datetime
from decimal import Decimal
from typing import Literal
import uuid

from pydantic import BaseModel, Field, field_validator

DeliveryStatus = Literal["scheduled", "dispatched", "delivered", "failed"]
DeliveryTransitionTarget = Literal["dispatched", "delivered", "failed"]
DeliverySortField = Literal["scheduled_date", "created_at", "delivery_reference", "status"]
SortOrder = Literal["asc", "desc"]


class DeliveryStatusUpdateRequest(BaseModel):
    """Validated payload to transition a delivery status."""

    status: DeliveryTransitionTarget
    failure_reason: str | None = Field(default=None, max_length=500)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("failure_reason", "notes")
    @classmethod
    def clean_optional(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class DeliveryListItemResponse(BaseModel):
    """Row in the Deliveries dashboard table."""

    id: uuid.UUID
    delivery_reference: str
    order_id: uuid.UUID
    order_number: str
    retailer_name_snapshot: str
    retailer_phone_snapshot: str
    delivery_address_snapshot: str | None
    status: DeliveryStatus
    scheduled_date: date | None
    dispatched_at: datetime | None
    delivered_at: datetime | None
    created_at: datetime


class DeliverySummaryMetrics(BaseModel):
    """Delivery status counts for the authenticated business."""

    total_deliveries: int
    scheduled_count: int
    dispatched_count: int
    delivered_count: int
    failed_count: int


class DeliveryListResponse(BaseModel):
    """Paginated deliveries response."""

    items: list[DeliveryListItemResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
    summary: DeliverySummaryMetrics


class DeliveryOrderItemSummary(BaseModel):
    """Order line item displayed on delivery details."""

    id: uuid.UUID
    product_name_snapshot: str
    sku_snapshot: str
    quantity: int


class DeliveryStatusHistoryEntry(BaseModel):
    """Timeline entry derived from persisted delivery timestamps."""

    status: DeliveryStatus
    label: str
    timestamp: datetime
    detail: str | None = None


class DeliveryDetailResponse(BaseModel):
    """Full delivery details including snapshots, order items, and allowed transitions."""

    id: uuid.UUID
    business_id: uuid.UUID
    delivery_reference: str
    order_id: uuid.UUID
    order_number: str
    order_status: str
    order_total_amount: Decimal
    status: DeliveryStatus
    retailer_name_snapshot: str
    retailer_phone_snapshot: str
    delivery_address_snapshot: str | None
    scheduled_date: date | None
    dispatched_at: datetime | None
    delivered_at: datetime | None
    failure_reason: str | None
    notes: str | None
    created_at: datetime
    updated_at: datetime
    items: list[DeliveryOrderItemSummary]
    allowed_transitions: list[DeliveryTransitionTarget]
    status_history: list[DeliveryStatusHistoryEntry]
