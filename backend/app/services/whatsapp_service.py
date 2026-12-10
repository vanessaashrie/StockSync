"""Service layer for Meta WhatsApp webhook verification, idempotency, and order drafts."""

import hashlib
import hmac
import logging
import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import BusinessValidationError, DomainError, UnauthorizedError
from app.core.validators import normalize_phone_number
from app.integrations.groq_whatsapp_extractor import GroqWhatsAppExtractor
from app.models.business import Business
from app.models.order import Order
from app.models.product import Product
from app.models.retailer import Retailer
from app.models.whatsapp_message import WhatsAppMessage
from app.schemas.order import OrderItemInput
from app.schemas.whatsapp import WhatsAppProcessedItem, WhatsAppProcessingResult
from app.services.order_service import OrderService

logger = logging.getLogger(__name__)


def verify_whatsapp_signature(
    raw_body: bytes,
    signature_header: str | None,
    settings: Settings,
) -> None:
    """Verify Meta X-Hub-Signature-256 HMAC-SHA256 signature; fail closed if unconfigured."""
    if not settings.whatsapp_app_secret:
        raise DomainError(
            "WhatsApp webhook secret is not configured. Set WHATSAPP_APP_SECRET.",
            status_code=503,
            code="whatsapp_not_configured",
        )

    if not signature_header or not signature_header.startswith("sha256="):
        raise UnauthorizedError("Missing or malformed X-Hub-Signature-256 header.")

    expected_hex = hmac.new(
        settings.whatsapp_app_secret.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()
    provided_hex = signature_header[len("sha256=") :].strip()

    if not hmac.compare_digest(expected_hex, provided_hex):
        raise UnauthorizedError("Invalid WhatsApp webhook signature.")


def _match_catalog_product(
    db: Session,
    business_id: uuid.UUID,
    query: str,
) -> tuple[Product | None, str | None]:
    """Deterministically resolve a product query against active products in one business."""
    cleaned = query.strip()
    if not cleaned:
        return None, "Empty product name in message."

    base_filters = [Product.business_id == business_id, Product.is_active.is_(True)]

    # 1. Exact SKU match (case-insensitive)
    sku_matches = list(
        db.execute(
            select(Product).where(*base_filters, func.lower(Product.sku) == cleaned.lower())
        )
        .scalars()
        .all()
    )
    if len(sku_matches) == 1:
        return sku_matches[0], None

    # 2. Exact name match (case-insensitive)
    name_matches = list(
        db.execute(
            select(Product).where(*base_filters, func.lower(Product.name) == cleaned.lower())
        )
        .scalars()
        .all()
    )
    if len(name_matches) == 1:
        return name_matches[0], None

    # 3. Partial SKU or name match
    pattern = f"%{cleaned}%"
    partial_matches = list(
        db.execute(
            select(Product)
            .where(
                *base_filters,
                or_(Product.name.ilike(pattern), Product.sku.ilike(pattern)),
            )
            .limit(5)
        )
        .scalars()
        .all()
    )
    if len(partial_matches) == 1:
        return partial_matches[0], None
    if len(partial_matches) > 1:
        names = ", ".join(f"{p.name} ({p.sku})" for p in partial_matches[:3])
        return None, f"Ambiguous product '{cleaned}'. Matching options: {names}."

    return None, f"Product '{cleaned}' was not found in the active catalog."


class WhatsAppService:
    """Processes verified or simulated WhatsApp text messages into order drafts."""

    @staticmethod
    def resolve_business_by_phone_number_id(
        db: Session, phone_number_id: str
    ) -> Business | None:
        return db.execute(
            select(Business)
            .where(
                Business.whatsapp_phone_number_id == phone_number_id,
                Business.is_active.is_(True),
            )
            .limit(1)
        ).scalar_one_or_none()

    @staticmethod
    def process_incoming_text_message(
        db: Session,
        *,
        business_id: uuid.UUID,
        wa_message_id: str,
        sender_phone: str,
        message_text: str,
        extractor: GroqWhatsAppExtractor,
        is_simulated: bool = False,
    ) -> WhatsAppProcessingResult:
        """Idempotently process one incoming WhatsApp text message for a single tenant."""
        # Normalize phone early if valid, otherwise preserve truncated raw for audit
        normalized_phone: str | None = None
        phone_error: str | None = None
        try:
            normalized_phone = normalize_phone_number(sender_phone)
        except ValueError as exc:
            phone_error = str(exc)

        log_entry = WhatsAppMessage(
            business_id=business_id,
            wa_message_id=wa_message_id[:128],
            sender_phone=(normalized_phone or sender_phone.strip())[:32],
            message_type="text",
            processing_status="received",
            is_simulated=is_simulated,
        )
        db.add(log_entry)
        try:
            db.flush()
        except IntegrityError:
            db.rollback()
            existing = db.execute(
                select(WhatsAppMessage)
                .where(
                    WhatsAppMessage.business_id == business_id,
                    WhatsAppMessage.wa_message_id == wa_message_id[:128],
                )
                .limit(1)
            ).scalar_one_or_none()

            order_number: str | None = None
            if existing and existing.order_id:
                existing_order = db.get(Order, existing.order_id)
                order_number = existing_order.order_number if existing_order else None

            return WhatsAppProcessingResult(
                wa_message_id=wa_message_id,
                processing_status=(
                    existing.processing_status if existing else "ignored"  # type: ignore[arg-type]
                ),
                is_simulated=existing.is_simulated if existing else is_simulated,
                duplicate=True,
                retailer_id=existing.retailer_id if existing else None,
                order_id=existing.order_id if existing else None,
                order_number=order_number,
                clarification_reason=existing.clarification_reason if existing else None,
            )

        # 1. Identify retailer within this business
        if normalized_phone is None:
            log_entry.processing_status = "unknown_retailer"
            log_entry.clarification_reason = phone_error or "Invalid sender phone number."
            db.commit()
            return WhatsAppProcessingResult(
                wa_message_id=wa_message_id,
                processing_status="unknown_retailer",
                is_simulated=is_simulated,
                clarification_reason=log_entry.clarification_reason,
            )

        retailer = db.execute(
            select(Retailer)
            .where(
                Retailer.business_id == business_id,
                Retailer.phone_number == normalized_phone,
                Retailer.is_active.is_(True),
            )
            .limit(1)
        ).scalar_one_or_none()

        if retailer is None:
            log_entry.processing_status = "unknown_retailer"
            log_entry.clarification_reason = (
                f"No active retailer registered with phone {normalized_phone}."
            )
            db.commit()
            return WhatsAppProcessingResult(
                wa_message_id=wa_message_id,
                processing_status="unknown_retailer",
                is_simulated=is_simulated,
                clarification_reason=log_entry.clarification_reason,
            )

        log_entry.retailer_id = retailer.id

        # 2. Extract structured order intent using Groq (transient errors roll back for retry)
        try:
            extracted = extractor.extract_order(message_text)
        except DomainError:
            db.rollback()
            raise

        if extracted.needs_clarification or not extracted.items:
            reason = (
                extracted.clarification_reason
                or "Could not identify specific products and quantities in the message."
            )
            log_entry.processing_status = "needs_clarification"
            log_entry.clarification_reason = reason
            db.commit()
            return WhatsAppProcessingResult(
                wa_message_id=wa_message_id,
                processing_status="needs_clarification",
                is_simulated=is_simulated,
                retailer_id=retailer.id,
                retailer_name=retailer.shop_name,
                clarification_reason=reason,
            )

        # 3. Match extracted products against actual business catalog
        order_inputs: list[OrderItemInput] = []
        matched_items: list[WhatsAppProcessedItem] = []
        for line in extracted.items:
            product, match_err = _match_catalog_product(
                db, business_id, line.product_query
            )
            if product is None:
                log_entry.processing_status = "needs_clarification"
                log_entry.clarification_reason = match_err
                db.commit()
                return WhatsAppProcessingResult(
                    wa_message_id=wa_message_id,
                    processing_status="needs_clarification",
                    is_simulated=is_simulated,
                    retailer_id=retailer.id,
                    retailer_name=retailer.shop_name,
                    clarification_reason=match_err,
                )
            order_inputs.append(
                OrderItemInput(product_id=product.id, quantity=line.quantity)
            )
            matched_items.append(
                WhatsAppProcessedItem(
                    product_id=product.id,
                    product_name=product.name,
                    sku=product.sku,
                    quantity=line.quantity,
                )
            )

        # 4. Create pending_approval order draft via OrderService (no stock deduction)
        try:
            order = OrderService.create_whatsapp_order_draft(
                db,
                business_id=business_id,
                retailer_id=retailer.id,
                items=order_inputs,
                source_message_id=wa_message_id[:128],
                notes=extracted.notes,
                requested_delivery_date=extracted.requested_delivery_date,
            )
        except BusinessValidationError as exc:
            log_entry.processing_status = "insufficient_stock"
            log_entry.clarification_reason = exc.message
            db.commit()
            return WhatsAppProcessingResult(
                wa_message_id=wa_message_id,
                processing_status="insufficient_stock",
                is_simulated=is_simulated,
                retailer_id=retailer.id,
                retailer_name=retailer.shop_name,
                clarification_reason=exc.message,
                items=matched_items,
            )

        log_entry.processing_status = "order_created"
        log_entry.order_id = order.id
        db.commit()

        from app.services.approval_service import ApprovalService

        auto_decision = ApprovalService.try_auto_approve_order(
            db,
            business_id,
            order.id,
        )
        if auto_decision is not None:
            log_entry.processing_status = "order_created"
            db.commit()

        logger.info(
            "Processed WhatsApp message wa_message_id=%s business_id=%s order_id=%s simulated=%s",
            wa_message_id,
            business_id,
            order.id,
            is_simulated,
        )

        return WhatsAppProcessingResult(
            wa_message_id=wa_message_id,
            processing_status="order_created",
            is_simulated=is_simulated,
            retailer_id=retailer.id,
            retailer_name=retailer.shop_name,
            order_id=order.id,
            order_number=order.order_number,
            items=matched_items,
        )
