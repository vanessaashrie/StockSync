"""Pydantic schemas for Retailer directory, CRUD, and detailed profile."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.core.validators import normalize_phone_number, validate_optional_email

BalanceStatusFilter = Literal["all", "with_balance", "settled"]
RetailerSortField = Literal[
    "shop_name",
    "owner_name",
    "total_purchases",
    "outstanding_balance",
    "last_order_date",
    "created_at",
]
SortOrder = Literal["asc", "desc"]


def _clean_required(value: str, label: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{label} cannot be blank.")
    return cleaned


def _clean_optional(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


class RetailerCreate(BaseModel):
    """Validated payload to create a retailer (financial totals are backend-calculated only)."""

    shop_name: str = Field(min_length=1, max_length=255)
    owner_name: str | None = Field(default=None, max_length=255)
    phone_number: str = Field(min_length=10, max_length=32)
    address: str | None = Field(default=None, max_length=1000)
    email: str | None = Field(default=None, max_length=255)

    @field_validator("shop_name")
    @classmethod
    def validate_shop_name(cls, value: str) -> str:
        return _clean_required(value, "Shop name")

    @field_validator("owner_name", "address")
    @classmethod
    def validate_optional_text(cls, value: str | None) -> str | None:
        return _clean_optional(value)

    @field_validator("phone_number")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        return normalize_phone_number(value)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str | None) -> str | None:
        return validate_optional_email(value)


class RetailerUpdate(BaseModel):
    """Validated payload to edit retailer contact details."""

    shop_name: str | None = Field(default=None, min_length=1, max_length=255)
    owner_name: str | None = Field(default=None, max_length=255)
    phone_number: str | None = Field(default=None, min_length=10, max_length=32)
    address: str | None = Field(default=None, max_length=1000)
    email: str | None = Field(default=None, max_length=255)

    @field_validator("shop_name")
    @classmethod
    def validate_shop_name(cls, value: str | None) -> str | None:
        return _clean_required(value, "Shop name") if value is not None else None

    @field_validator("owner_name", "address")
    @classmethod
    def validate_optional_text(cls, value: str | None) -> str | None:
        return _clean_optional(value)

    @field_validator("phone_number")
    @classmethod
    def validate_phone(cls, value: str | None) -> str | None:
        return normalize_phone_number(value) if value is not None else None

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str | None) -> str | None:
        return validate_optional_email(value)


class RetailerResponse(BaseModel):
    """Retailer summary row returned in directory and CRUD responses."""

    id: uuid.UUID
    business_id: uuid.UUID
    shop_name: str
    owner_name: str | None
    phone_number: str
    email: str | None
    address: str | None
    total_purchases: Decimal
    total_payments_received: Decimal
    outstanding_balance: Decimal
    last_order_date: datetime | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class RetailerSummary(BaseModel):
    """Aggregate metrics across all active retailers for the authenticated business."""

    total_retailers: int
    retailers_with_balance: int
    total_purchases: Decimal
    total_outstanding: Decimal


class RetailerListResponse(BaseModel):
    """Paginated retailer directory response."""

    items: list[RetailerResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
    summary: RetailerSummary


class RetailerOrderHistoryItem(BaseModel):
    """Order record displayed on an individual retailer profile."""

    id: uuid.UUID
    order_number: str
    status: str
    source: str
    total_amount: Decimal
    created_at: datetime


class RetailerPaymentHistoryItem(BaseModel):
    """Persisted payment record displayed on a retailer profile."""

    id: uuid.UUID
    order_id: uuid.UUID | None = None
    order_number: str | None = None
    amount: Decimal
    method: str
    reference: str | None
    payment_date: date
    received_at: datetime


class RetailerUnpaidOrderItem(BaseModel):
    """Confirmed order with remaining unpaid balance."""

    order_id: uuid.UUID
    order_number: str
    status: str
    total_amount: Decimal
    paid_amount: Decimal
    remaining_due: Decimal
    created_at: datetime


class RetailerActivityItem(BaseModel):
    """Timeline entry derived from persisted retailer, order, and payment events."""

    id: str
    event_type: Literal["retailer_created", "order_created", "payment_received"]
    title: str
    description: str
    timestamp: datetime


class RetailerProfileResponse(BaseModel):
    """Detailed retailer profile with backend-calculated financials and history."""

    retailer: RetailerResponse
    order_count: int
    order_history: list[RetailerOrderHistoryItem]
    unpaid_orders: list[RetailerUnpaidOrderItem] = Field(default_factory=list)
    payment_history: list[RetailerPaymentHistoryItem]
    recent_activity: list[RetailerActivityItem]
