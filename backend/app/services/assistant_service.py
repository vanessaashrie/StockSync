"""Service layer orchestrating AI Assistant conversations and Gemini responses."""

import json
import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.integrations.groq_client import GroqAssistantClient
from app.models.assistant import AssistantMessage
from app.models.business_user import BusinessUser
from app.repositories.assistant_repository import AssistantRepository
from app.schemas.assistant import (
    AssistantChatRequest,
    AssistantChatResponse,
    AssistantConversationDetail,
    AssistantConversationSummary,
    AssistantMessageResponse,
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
