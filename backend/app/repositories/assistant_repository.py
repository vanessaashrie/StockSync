"""Repository layer for user- and business-scoped AI Assistant conversations."""

from datetime import UTC, datetime
import json
import uuid

from sqlalchemy import desc, select
from sqlalchemy.orm import Session, selectinload

from app.models.assistant import AssistantConversation, AssistantMessage


class AssistantRepository:
    """Ensures every conversation query is scoped to both business_id and business_user_id."""

    @staticmethod
    def list_conversations(
        db: Session,
        business_id: uuid.UUID,
        business_user_id: uuid.UUID,
        limit: int = 30,
    ) -> list[AssistantConversation]:
        return list(
            db.execute(
                select(AssistantConversation)
                .where(
                    AssistantConversation.business_id == business_id,
                    AssistantConversation.business_user_id == business_user_id,
                )
                .order_by(desc(AssistantConversation.updated_at))
                .limit(limit)
            )
            .scalars()
            .all()
        )

    @staticmethod
    def get_conversation(
        db: Session,
        business_id: uuid.UUID,
        business_user_id: uuid.UUID,
        conversation_id: uuid.UUID,
    ) -> AssistantConversation | None:
        return db.execute(
            select(AssistantConversation)
            .options(selectinload(AssistantConversation.messages))
            .where(
                AssistantConversation.id == conversation_id,
                AssistantConversation.business_id == business_id,
                AssistantConversation.business_user_id == business_user_id,
            )
        ).scalar_one_or_none()

    @staticmethod
    def create_conversation(
        db: Session,
        business_id: uuid.UUID,
        business_user_id: uuid.UUID,
        title: str,
    ) -> AssistantConversation:
        conv = AssistantConversation(
            business_id=business_id,
            business_user_id=business_user_id,
            title=title[:255],
        )
        db.add(conv)
        db.flush()
        return conv

    @staticmethod
    def add_message(
        db: Session,
        business_id: uuid.UUID,
        conversation: AssistantConversation,
        *,
        role: str,
        content: str,
        tools_used: list[str] | None = None,
    ) -> AssistantMessage:
        msg = AssistantMessage(
            business_id=business_id,
            conversation_id=conversation.id,
            role=role,
            content=content,
            tools_used=json.dumps(tools_used) if tools_used else None,
        )
        conversation.updated_at = datetime.now(UTC)
        db.add(msg)
        db.flush()
        return msg
