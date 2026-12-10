"""Meta WhatsApp Cloud API webhook and development simulation endpoints."""

import hmac
import json
from typing import Any
import uuid

from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_business_user
from app.core.config import Settings, get_settings
from app.core.exceptions import DomainError, ForbiddenError, UnauthorizedError
from app.database.session import get_db
from app.integrations.groq_whatsapp_extractor import (
    GroqWhatsAppExtractor,
    get_groq_whatsapp_extractor,
)
from app.models.business_user import BusinessUser
from app.schemas.whatsapp import (
    WhatsAppProcessingResult,
    WhatsAppSimulateRequest,
    WhatsAppWebhookResponse,
)
from app.services.whatsapp_service import WhatsAppService, verify_whatsapp_signature

router = APIRouter(prefix="/whatsapp", tags=["WhatsApp"])


@router.get("/webhook", response_class=PlainTextResponse)
def verify_webhook(
    hub_mode: str | None = Query(default=None, alias="hub.mode"),
    hub_verify_token: str | None = Query(default=None, alias="hub.verify_token"),
    hub_challenge: str | None = Query(default=None, alias="hub.challenge"),
    settings: Settings = Depends(get_settings),
) -> PlainTextResponse:
    """Handle Meta WhatsApp Cloud API webhook verification challenge."""
    if not settings.whatsapp_verify_token:
        raise DomainError(
            "WhatsApp verify token is not configured. Set WHATSAPP_VERIFY_TOKEN.",
            status_code=503,
            code="whatsapp_not_configured",
        )

    if (
        hub_mode == "subscribe"
        and hub_verify_token is not None
        and hmac.compare_digest(hub_verify_token, settings.whatsapp_verify_token)
    ):
        return PlainTextResponse(content=hub_challenge or "", status_code=200)

    raise UnauthorizedError("Invalid WhatsApp webhook verification token.")


@router.post("/webhook", response_model=WhatsAppWebhookResponse)
async def receive_webhook(
    request: Request,
    x_hub_signature_256: str | None = Header(default=None, alias="X-Hub-Signature-256"),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    extractor: GroqWhatsAppExtractor = Depends(get_groq_whatsapp_extractor),
) -> WhatsAppWebhookResponse:
    """Receive Meta WhatsApp webhook events authenticated via X-Hub-Signature-256."""
    raw_body = await request.body()
    verify_whatsapp_signature(raw_body, x_hub_signature_256, settings)

    try:
        payload: dict[str, Any] = json.loads(raw_body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise DomainError("Invalid JSON webhook payload.", status_code=400, code="invalid_json") from exc

    results: list[WhatsAppProcessingResult] = []
    status_callbacks_count = 0

    for entry in payload.get("entry") or []:
        if not isinstance(entry, dict):
            continue
        for change in entry.get("changes") or []:
            if not isinstance(change, dict):
                continue
            value = change.get("value")
            if not isinstance(value, dict):
                continue

            statuses = value.get("statuses") or []
            if isinstance(statuses, list):
                status_callbacks_count += len(statuses)

            messages = value.get("messages") or []
            if not isinstance(messages, list) or not messages:
                continue

            metadata = value.get("metadata") or {}
            phone_number_id = (
                str(metadata.get("phone_number_id")).strip()
                if isinstance(metadata, dict) and metadata.get("phone_number_id")
                else ""
            )
            if not phone_number_id:
                continue

            business = WhatsAppService.resolve_business_by_phone_number_id(
                db, phone_number_id
            )
            if business is None:
                continue

            for msg in messages:
                if not isinstance(msg, dict):
                    continue
                if msg.get("type") != "text":
                    continue
                wa_message_id = str(msg.get("id") or "").strip()
                sender_phone = str(msg.get("from") or "").strip()
                text_obj = msg.get("text")
                message_text = (
                    str(text_obj.get("body") or "").strip()
                    if isinstance(text_obj, dict)
                    else ""
                )
                if not wa_message_id or not sender_phone or not message_text:
                    continue

                results.append(
                    WhatsAppService.process_incoming_text_message(
                        db,
                        business_id=business.id,
                        wa_message_id=wa_message_id,
                        sender_phone=sender_phone,
                        message_text=message_text,
                        extractor=extractor,
                        is_simulated=False,
                    )
                )

    return WhatsAppWebhookResponse(
        status="ok",
        processed_messages=results,
        status_callbacks_count=status_callbacks_count,
    )


@router.post("/simulate", response_model=WhatsAppProcessingResult)
def simulate_incoming_message(
    payload: WhatsAppSimulateRequest,
    actor: BusinessUser = Depends(get_current_business_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    extractor: GroqWhatsAppExtractor = Depends(get_groq_whatsapp_extractor),
) -> WhatsAppProcessingResult:
    """Development-only simulation endpoint scoped strictly to the authenticated business."""
    if settings.app_env.lower() == "production":
        raise ForbiddenError(
            "WhatsApp message simulation is disabled in production mode."
        )

    raw_id = payload.wa_message_id or uuid.uuid4().hex
    wa_message_id = raw_id if raw_id.startswith("sim-") else f"sim-{raw_id}"

    return WhatsAppService.process_incoming_text_message(
        db,
        business_id=actor.business_id,
        wa_message_id=wa_message_id,
        sender_phone=payload.sender_phone,
        message_text=payload.message_text,
        extractor=extractor,
        is_simulated=True,
    )
