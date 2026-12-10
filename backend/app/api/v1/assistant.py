"""FastAPI routes for the StockSync AI Business Assistant."""

import uuid

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_business_user
from app.database.session import get_db
from app.integrations.groq_client import (
    GroqAssistantClient,
    get_groq_assistant_client,
)
from app.models.business_user import BusinessUser
from app.schemas.assistant import (
    AssistantChatRequest,
    AssistantChatResponse,
    AssistantConversationDetail,
    AssistantConversationSummary,
)
from app.schemas.assistant_pending_action import AssistantPendingActionDecisionResponse
from app.services.assistant_service import AssistantService

router = APIRouter(prefix="/assistant", tags=["assistant"])


@router.post("/chat", response_model=AssistantChatResponse)
def chat_with_assistant(
    payload: AssistantChatRequest,
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
    ai_client: GroqAssistantClient = Depends(get_groq_assistant_client),
) -> AssistantChatResponse:
    """Send a question to the read-only, business-aware Groq AI assistant."""
    return AssistantService.chat(db, actor, payload, ai_client)


@router.get("/conversations", response_model=list[AssistantConversationSummary])
def list_conversations(
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> list[AssistantConversationSummary]:
    """List the authenticated user's assistant conversations within their business."""
    return AssistantService.list_conversations(db, actor)


@router.get(
    "/conversations/{conversation_id}",
    response_model=AssistantConversationDetail,
)
def get_conversation(
    conversation_id: uuid.UUID,
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> AssistantConversationDetail:
    """Load persisted messages for a single conversation."""
    return AssistantService.get_conversation_detail(db, actor, conversation_id)


@router.delete(
    "/conversations/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_conversation(
    conversation_id: uuid.UUID,
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> Response:
    """Delete/clear a conversation belonging to the authenticated user."""
    AssistantService.delete_conversation(db, actor, conversation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/pending-actions/{action_id}/confirm",
    response_model=AssistantPendingActionDecisionResponse,
)
def confirm_pending_action(
    action_id: uuid.UUID,
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> AssistantPendingActionDecisionResponse:
    return AssistantService.confirm_pending_action(db, actor, action_id)


@router.post(
    "/pending-actions/{action_id}/cancel",
    response_model=AssistantPendingActionDecisionResponse,
)
def cancel_pending_action(
    action_id: uuid.UUID,
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> AssistantPendingActionDecisionResponse:
    return AssistantService.cancel_pending_action(db, actor, action_id)
