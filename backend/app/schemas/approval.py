"""Pydantic schemas for Approvals queue, order review, and audit decisions."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.order import OrderRetailerSummary, OrderSource, OrderStatus

ApprovalAction = Literal["approved", "rejected"]
ApprovalSource = Literal["manual", "automatic"]
ApprovalStatusFilter = Literal["pending_approval", "confirmed", "rejected", "all"]
ApprovalSortField = Literal["created_at", "order_number", "total_amount", "requested_delivery_date"]
SortOrder = Literal["asc", "desc"]
StockAvailability = Literal["sufficient", "insufficient"]


class OrderApprovalAuditResponse(BaseModel):
    """Persistent approval or rejection decision record."""

    id: uuid.UUID
    order_id: uuid.UUID
    action: ApprovalAction
    approval_source: ApprovalSource
    reason: str | None
    order_total_snapshot: Decimal
    performed_by_user_id: uuid.UUID | None
    performed_by_name: str | None
    performed_by_email: str | None
    created_at: datetime


class ApprovalQueueItemResponse(BaseModel):
    """Row in the Approvals dashboard queue."""

    id: uuid.UUID
    order_number: str
    retailer_id: uuid.UUID
    retailer_shop_name: str
    status: OrderStatus
    source: OrderSource
    item_count: int
    total_amount: Decimal
    requested_delivery_date: date | None
    stock_availability: StockAvailability
    insufficient_items_count: int
    created_at: datetime


class ApprovalSummaryMetrics(BaseModel):
    """Summary counts for orders awaiting review."""

    pending_approval_count: int
    total_pending_value: Decimal
    ready_to_approve_count: int
    stock_issue_count: int


class ApprovalQueueListResponse(BaseModel):
    """Paginated Approvals queue response."""

    items: list[ApprovalQueueItemResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
    summary: ApprovalSummaryMetrics


class ApprovalReviewItemResponse(BaseModel):
    """Line item enriched with live inventory availability for review."""

    id: uuid.UUID
    product_id: uuid.UUID
    product_name_snapshot: str
    sku_snapshot: str
    quantity: int
    available_stock: int
    has_stock_shortage: bool
    unit_price: Decimal
    line_total: Decimal


class ApprovalReviewDetailResponse(BaseModel):
    """Full order review view including stock warnings and audit history."""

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
    items: list[ApprovalReviewItemResponse]
    stock_warnings: list[str]
    can_approve: bool
    can_reject: bool
    can_edit: bool
    approval_history: list[OrderApprovalAuditResponse]


class RejectOrderRequest(BaseModel):
    """Validated rejection payload requiring a non-empty reason."""

    reason: str = Field(min_length=3, max_length=500)

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 3:
            raise ValueError("Rejection reason must be at least 3 characters.")
        return cleaned


class ApprovalDecisionResponse(BaseModel):
    """Result returned after approving or rejecting an order."""

    order_id: uuid.UUID
    order_number: str
    status: OrderStatus
    decision: ApprovalAction
    approval: OrderApprovalAuditResponse
    movements_created: int
