"""Service layer orchestrating AI Assistant conversations and Gemini responses."""

import json
import uuid
from datetime import UTC, datetime
 
from sqlalchemy import select

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.integrations.groq_client import GroqAssistantClient
from app.models.assistant import AssistantMessage
from app.models.assistant_pending_action import AssistantPendingAction
from app.models.product import Product
from app.models.business_user import BusinessUser
from app.repositories.assistant_repository import AssistantRepository
from app.schemas.assistant import (
    AssistantChatRequest,
    AssistantChatResponse,
    AssistantConversationDetail,
    AssistantConversationSummary,
    AssistantMessageResponse,
)
from app.schemas.assistant_pending_action import (
    AssistantPendingActionDecisionResponse,
    AssistantPendingActionResponse,
)
from app.schemas.inventory import StockAdjustmentRequest
from app.services.inventory_service import InventoryService


def _pending_action_response(
    db: Session,
    action: AssistantPendingAction,
) -> AssistantPendingActionResponse:
    product = db.get(Product, action.product_id)
    if product is None:
        raise NotFoundError("Pending action product not found.")
    return AssistantPendingActionResponse(
        id=action.id,
        product_id=action.product_id,
        product_name=product.name,
        sku=product.sku,
        unit=product.unit,
        operation="stock_in",
        quantity=action.quantity,
        current_stock=product.stock_quantity,
        expected_stock=(
            product.stock_quantity + action.quantity
            if action.status == "pending"
            else product.stock_quantity
        ),
        status=action.status,  # type: ignore[arg-type]
        expires_at=action.expires_at,
    )


def _to_message_response(msg: AssistantMessage) -> AssistantMessageResponse:
    tools: list[str] = []
    if msg.tools_used:
        try:
            parsed = json.loads(msg.tools_used)
            if isinstance(parsed, list):
                tools = [str(item) for item in parsed]
        except json.JSONDecodeError:
            tools = []
    return AssistantMessageResponse(
        id=msg.id,
        role=msg.role,  # type: ignore[arg-type]
        content=msg.content,
        tools_used=tools,
        pending_action=None,
        created_at=msg.created_at,
    )


class AssistantService:
    """Handles chat turns, conversation persistence, and tenant/user isolation."""

    @staticmethod
    def list_conversations(
        db: Session, actor: BusinessUser
    ) -> list[AssistantConversationSummary]:
        convs = AssistantRepository.list_conversations(
            db, actor.business_id, actor.id
        )
        return [
            AssistantConversationSummary(
                id=c.id,
                title=c.title,
                created_at=c.created_at,
                updated_at=c.updated_at,
            )
            for c in convs
        ]

    @staticmethod
    def get_conversation_detail(
        db: Session, actor: BusinessUser, conversation_id: uuid.UUID
    ) -> AssistantConversationDetail:
        conv = AssistantRepository.get_conversation(
            db, actor.business_id, actor.id, conversation_id
        )
        if conv is None:
            raise NotFoundError("Conversation not found.")
        return AssistantConversationDetail(
            id=conv.id,
            title=conv.title,
            created_at=conv.created_at,
            updated_at=conv.updated_at,
            messages=[_to_message_response(m) for m in conv.messages],
        )

    @staticmethod
    def delete_conversation(
        db: Session, actor: BusinessUser, conversation_id: uuid.UUID
    ) -> None:
        conv = AssistantRepository.get_conversation(
            db, actor.business_id, actor.id, conversation_id
        )
        if conv is None:
            raise NotFoundError("Conversation not found.")
        db.delete(conv)
        db.commit()

    @staticmethod
    def confirm_pending_action(
        db: Session,
        actor: BusinessUser,
        action_id: uuid.UUID,
    ) -> AssistantPendingActionDecisionResponse:
        action = db.execute(
            select(AssistantPendingAction)
            .where(
                AssistantPendingAction.id == action_id,
                AssistantPendingAction.business_id == actor.business_id,
                AssistantPendingAction.business_user_id == actor.id,
            )
            .with_for_update()
        ).scalar_one_or_none()
        if action is None:
            raise NotFoundError("Pending inventory action not found.")
        if action.status == "confirmed":
            raise ConflictError("This inventory action has already been confirmed.")
        if action.status == "cancelled":
            raise ConflictError("This inventory action was cancelled.")
        expires_at = (
            action.expires_at.replace(tzinfo=UTC)
            if action.expires_at.tzinfo is None
            else action.expires_at
        )
        if action.status == "expired" or expires_at <= datetime.now(UTC):
            action.status = "expired"
            db.commit()
            raise ConflictError("This inventory action has expired.")

        action.status = "confirmed"
        try:
            result = InventoryService.adjust_stock(
                db,
                actor,
                action.product_id,
                StockAdjustmentRequest(
                    movement_type="stock_in",
                    quantity=action.quantity,
                    reason="Confirmed AI Assistant inventory update",
                ),
            )
        except Exception:
            action.status = "pending"
            db.rollback()
            raise

        response_action = _pending_action_response(db, action)
        response_action.status = "confirmed"
        response_action.expected_stock = result.product.stock_quantity
        response_action.current_stock = result.product.stock_quantity - action.quantity
        return AssistantPendingActionDecisionResponse(action=response_action)

    @staticmethod
    def cancel_pending_action(
        db: Session,
        actor: BusinessUser,
        action_id: uuid.UUID,
    ) -> AssistantPendingActionDecisionResponse:
        action = db.execute(
            select(AssistantPendingAction)
            .where(
                AssistantPendingAction.id == action_id,
                AssistantPendingAction.business_id == actor.business_id,
                AssistantPendingAction.business_user_id == actor.id,
            )
            .with_for_update()
        ).scalar_one_or_none()
        if action is None:
            raise NotFoundError("Pending inventory action not found.")
        if action.status == "confirmed":
            raise ConflictError("This inventory action has already been confirmed.")
        if action.status == "cancelled":
            raise ConflictError("This inventory action was already cancelled.")
        expires_at = (
            action.expires_at.replace(tzinfo=UTC)
            if action.expires_at.tzinfo is None
            else action.expires_at
        )
        if action.status == "expired" or expires_at <= datetime.now(UTC):
            action.status = "expired"
            db.commit()
            raise ConflictError("This inventory action has expired.")

        action.status = "cancelled"
        db.commit()
        db.refresh(action)
        return AssistantPendingActionDecisionResponse(action=_pending_action_response(db, action))

    @staticmethod
    def chat(
        db: Session,
        actor: BusinessUser,
        payload: AssistantChatRequest,
        ai_client: GroqAssistantClient,
    ) -> AssistantChatResponse:
        if payload.conversation_id is not None:
            conv = AssistantRepository.get_conversation(
                db, actor.business_id, actor.id, payload.conversation_id
            )
            if conv is None:
                raise NotFoundError("Conversation not found.")
            history = [(m.role, m.content) for m in conv.messages]
        else:
            conv = None
            history = []

        reply_text, tools_used = ai_client.generate_reply(
            db=db,
            actor=actor,
            history=history,
            user_message=payload.message,
        )

        pending_action_response = None
        if "prepare_inventory_stock_in" in tools_used:
            pending_action = db.execute(
                select(AssistantPendingAction)
                .where(
                    AssistantPendingAction.business_id == actor.business_id,
                    AssistantPendingAction.business_user_id == actor.id,
                    AssistantPendingAction.status == "pending",
                )
                .order_by(AssistantPendingAction.created_at.desc())
                .limit(1)
            ).scalar_one_or_none()
            if pending_action is not None:
                pending_action_response = _pending_action_response(db, pending_action)

        if conv is None:
            title = payload.message[:77] + "..." if len(payload.message) > 80 else payload.message
            conv = AssistantRepository.create_conversation(
                db, actor.business_id, actor.id, title=title
            )

        AssistantRepository.add_message(
            db,
            actor.business_id,
            conv,
            role="user",
            content=payload.message,
        )
        assistant_msg = AssistantRepository.add_message(
            db,
            actor.business_id,
            conv,
            role="assistant",
            content=reply_text,
            tools_used=tools_used,
        )
        db.commit()
        db.refresh(assistant_msg)
        db.refresh(conv)

        return AssistantChatResponse(
            conversation_id=conv.id,
            conversation_title=conv.title,
            reply=_to_message_response(assistant_msg),
            tools_used=tools_used,
        )
