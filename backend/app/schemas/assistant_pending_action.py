import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class AssistantPendingActionResponse(BaseModel):
    id: uuid.UUID
    product_id: uuid.UUID
    product_name: str
    sku: str
    unit: str
    operation: Literal["stock_in"]
    quantity: int
    current_stock: int
    expected_stock: int
    status: Literal["pending", "confirmed", "cancelled", "expired"]
    expires_at: datetime


class AssistantPendingActionDecisionResponse(BaseModel):
    action: AssistantPendingActionResponse
