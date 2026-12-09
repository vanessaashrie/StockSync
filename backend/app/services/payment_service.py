"""Transactional payment recording and overpayment prevention service."""

from datetime import date
from decimal import Decimal
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessValidationError, ConflictError, NotFoundError
from app.models.business_user import BusinessUser
from app.models.payment import Payment
from app.repositories.payment_repository import PaymentRepository
from app.repositories.retailer_repository import CONFIRMED_ORDER_STATUSES
from app.schemas.payment import (
    PaymentCreate,
    PaymentListResponse,
    PaymentMethod,
    PaymentResponse,
    PaymentSortField,
    PaymentSummaryMetrics,
    SortOrder,
)


def _to_payment_response(
    payment: Payment, *, retailer_shop_name: str, order_number: str | None
) -> PaymentResponse:
    return PaymentResponse(
        id=payment.id,
        business_id=payment.business_id,
        retailer_id=payment.retailer_id,
        retailer_shop_name=retailer_shop_name,
        order_id=payment.order_id,
        order_number=order_number,
        amount=Decimal(str(payment.amount)).quantize(Decimal("0.01")),
        payment_method=payment.payment_method,  # type: ignore[arg-type]
        payment_date=payment.payment_date,
        reference_id=payment.reference_id,
        notes=payment.notes,
        recorded_by_user_id=payment.recorded_by_user_id,
        created_at=payment.created_at,
    )


class PaymentService:
    """Enforces transactional payment validation, overpayment guards, and tenant isolation."""

    @staticmethod
    def list_payments(
        db: Session,
        actor: BusinessUser,
        *,
        search: str | None = None,
        payment_method: PaymentMethod | None = None,
        retailer_id: uuid.UUID | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        sort_by: PaymentSortField = "payment_date",
        sort_order: SortOrder = "desc",
        page: int = 1,
        page_size: int = 20,
    ) -> PaymentListResponse:
        payments, total, summary_tuple = PaymentRepository.list_payments(
            db,
            actor.business_id,
            search=search,
            payment_method=payment_method,
            retailer_id=retailer_id,
            date_from=date_from,
            date_to=date_to,
            sort_by=sort_by,
            sort_order=sort_order,
            page=page,
            page_size=page_size,
        )

        items = [
            _to_payment_response(
                p,
                retailer_shop_name=p.retailer.shop_name,
                order_number=p.order.order_number if p.order else None,
            )
            for p in payments
        ]

        return PaymentListResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=PaymentRepository.compute_total_pages(total, page_size),
            summary=PaymentSummaryMetrics(
                total_collected=summary_tuple[0],
                total_outstanding=summary_tuple[1],
                collected_today=summary_tuple[2],
                payment_count=summary_tuple[3],
            ),
        )

    @staticmethod
    def record_payment(
        db: Session, actor: BusinessUser, payload: PaymentCreate
    ) -> PaymentResponse:
        amount = Decimal(str(payload.amount)).quantize(Decimal("0.01"))

        # Lock retailer row scoped to authenticated business
        retailer = PaymentRepository.get_retailer_locked(
            db, actor.business_id, payload.retailer_id
        )
        if retailer is None:
            raise NotFoundError("Retailer not found.")

        order_number: str | None = None
        if payload.order_id is not None:
            order = PaymentRepository.get_order_locked(
                db, actor.business_id, payload.order_id
            )
            if order is None:
                raise NotFoundError("Associated order not found.")
            if order.retailer_id != retailer.id:
                raise BusinessValidationError(
                    "Selected order does not belong to this retailer."
                )
            if order.status not in CONFIRMED_ORDER_STATUSES:
                raise BusinessValidationError(
                    f"Cannot record payment for order '{order.order_number}' in '{order.status}' status."
                )

            order_total = Decimal(str(order.total_amount)).quantize(Decimal("0.01"))
            order_paid = PaymentRepository.get_order_paid_total(
                db, actor.business_id, order.id
            )
            order_remaining = (order_total - order_paid).quantize(Decimal("0.01"))
            if amount > order_remaining:
                raise BusinessValidationError(
                    f"Payment amount (INR {amount}) exceeds remaining order due (INR {order_remaining})."
                )
            order_number = order.order_number

        # Enforce retailer-wide remaining balance ceiling
        retailer_confirmed = PaymentRepository.get_retailer_confirmed_total(
            db, actor.business_id, retailer.id
        )
        retailer_paid = PaymentRepository.get_retailer_paid_total(
            db, actor.business_id, retailer.id
        )
        retailer_remaining = (retailer_confirmed - retailer_paid).quantize(Decimal("0.01"))
        if amount > retailer_remaining:
            raise BusinessValidationError(
                f"Payment amount (INR {amount}) exceeds retailer's outstanding balance (INR {retailer_remaining})."
            )

        if payload.reference_id is not None:
            duplicate = PaymentRepository.get_by_reference_id(
                db, actor.business_id, payload.reference_id
            )
            if duplicate is not None:
                raise ConflictError(
                    f"A payment with reference ID '{payload.reference_id}' has already been recorded."
                )

        payment = Payment(
            business_id=actor.business_id,
            retailer_id=retailer.id,
            order_id=payload.order_id,
            recorded_by_user_id=actor.id,
            amount=amount,
            payment_method=payload.payment_method,
            payment_date=payload.payment_date,
            reference_id=payload.reference_id,
            notes=payload.notes,
        )
        db.add(payment)
        try:
            db.commit()
            db.refresh(payment)
        except IntegrityError as exc:
            db.rollback()
            raise ConflictError(
                "Unable to record payment due to a duplicate reference or constraint violation."
            ) from exc
        except Exception:
            db.rollback()
            raise

        return _to_payment_response(
            payment,
            retailer_shop_name=retailer.shop_name,
            order_number=order_number,
        )
