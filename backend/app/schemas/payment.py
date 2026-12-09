"""Pydantic schemas for Payments recording, filtering, and receivables summary."""

from datetime import date, datetime
from decimal import Decimal
from typing import Literal
import uuid

from pydantic import BaseModel, Field, field_validator

PaymentMethod = Literal["cash", "upi", "bank_transfer"]
PaymentSortField = Literal["payment_date", "amount", "created_at"]
SortOrder = Literal["asc", "desc"]


class PaymentCreate(BaseModel):
    """Validated payload to record a retailer payment (optionally linked to an order)."""

    retailer_id: uuid.UUID
    order_id: uuid.UUID | None = None
    amount: Decimal = Field(gt=Decimal("0"), max_digits=12, decimal_places=2)
    payment_method: PaymentMethod
    payment_date: date
    reference_id: str | None = Field(default=None, max_length=128)
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("reference_id", "notes")
    @classmethod
    def clean_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class PaymentResponse(BaseModel):
    """Serialized payment record returned to the frontend."""

    id: uuid.UUID
    business_id: uuid.UUID
    retailer_id: uuid.UUID
    retailer_shop_name: str
    order_id: uuid.UUID | None
    order_number: str | None
    amount: Decimal
    payment_method: PaymentMethod
    payment_date: date
    reference_id: str | None
    notes: str | None
    recorded_by_user_id: uuid.UUID | None
    created_at: datetime


class PaymentSummaryMetrics(BaseModel):
    """Business-wide receivables and collection metrics."""

    total_collected: Decimal
    total_outstanding: Decimal
    collected_today: Decimal
    payment_count: int


class PaymentListResponse(BaseModel):
    """Paginated payments list with receivables summary."""

    items: list[PaymentResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
    summary: PaymentSummaryMetrics
