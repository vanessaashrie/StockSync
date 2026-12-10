"""Pydantic schemas for AI Business Assistant chat and conversation history."""

from datetime import datetime
from typing import Literal
import uuid

from pydantic import BaseModel, Field, field_validator

from app.schemas.assistant_pending_action import AssistantPendingActionResponse

AssistantRole = Literal["user", "assistant"]


class AssistantChatRequest(BaseModel):
    """User chat turn sent to the StockSync AI Assistant."""

    message: str = Field(min_length=1, max_length=2000)
    conversation_id: uuid.UUID | None = None

    @field_validator("message")
    @classmethod
    def clean_message(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Message cannot be blank.")
        return cleaned


class AssistantMessageResponse(BaseModel):
    """Single persisted chat message."""

    id: uuid.UUID
    role: AssistantRole
    content: str
    tools_used: list[str] = Field(default_factory=list)
    pending_action: AssistantPendingActionResponse | None = None
    created_at: datetime


class AssistantConversationSummary(BaseModel):
    """Sidebar list item for a user's past assistant conversations."""

    id: uuid.UUID
    title: str
    created_at: datetime
    updated_at: datetime


class AssistantConversationDetail(BaseModel):
    """Full conversation with persisted message turns."""

    id: uuid.UUID
    title: str
    created_at: datetime
    updated_at: datetime
    messages: list[AssistantMessageResponse]


class AssistantChatResponse(BaseModel):
    """Response returned after completing a chat turn."""

    conversation_id: uuid.UUID
    conversation_title: str
    reply: AssistantMessageResponse
    tools_used: list[str] = Field(default_factory=list)
