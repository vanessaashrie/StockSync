"""Pydantic schemas for WhatsApp Cloud API webhooks and development simulation."""

from typing import Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field

WhatsAppProcessingStatus = Literal[
    "received",
    "order_created",
    "needs_clarification",
    "unknown_retailer",
    "insufficient_stock",
    "ignored",
    "failed",
]


class WhatsAppSimulateRequest(BaseModel):
    """Development-only payload to simulate an incoming WhatsApp text message."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    sender_phone: str = Field(..., min_length=7, max_length=32)
    message_text: str = Field(..., min_length=1, max_length=2000)
    wa_message_id: str | None = Field(default=None, min_length=1, max_length=100)


class WhatsAppProcessedItem(BaseModel):
    """Catalog-matched order item included in a created WhatsApp draft."""

    product_id: uuid.UUID
    product_name: str
    sku: str
    quantity: int


class WhatsAppProcessingResult(BaseModel):
    """Outcome of processing a single incoming WhatsApp message."""

    wa_message_id: str
    processing_status: WhatsAppProcessingStatus
    is_simulated: bool
    duplicate: bool = False
    retailer_id: uuid.UUID | None = None
    retailer_name: str | None = None
    order_id: uuid.UUID | None = None
    order_number: str | None = None
    clarification_reason: str | None = None
    items: list[WhatsAppProcessedItem] = Field(default_factory=list)


class WhatsAppWebhookResponse(BaseModel):
    """Summary returned by the WhatsApp webhook POST handler."""

    status: str = "ok"
    processed_messages: list[WhatsAppProcessingResult] = Field(default_factory=list)
    status_callbacks_count: int = 0
