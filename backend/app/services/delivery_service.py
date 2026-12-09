"""Business logic for delivery creation on order approval and status transitions."""

from datetime import UTC, date, datetime
from decimal import Decimal
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessValidationError, ConflictError, NotFoundError
from app.models.business_user import BusinessUser
from app.models.delivery import Delivery
from app.models.order import Order
from app.repositories.delivery_repository import DeliveryRepository
from app.schemas.delivery import (
    DeliveryDetailResponse,
    DeliveryListItemResponse,
    DeliveryListResponse,
    DeliveryOrderItemSummary,
    DeliverySortField,
    DeliveryStatus,
    DeliveryStatusHistoryEntry,
    DeliveryStatusUpdateRequest,
    DeliverySummaryMetrics,
    DeliveryTransitionTarget,
    SortOrder,
)

ALLOWED_TRANSITIONS: dict[str, list[DeliveryTransitionTarget]] = {
    "scheduled": ["dispatched", "failed"],
    "dispatched": ["delivered", "failed"],
    "delivered": [],
    "failed": [],
}


def _build_status_history(delivery: Delivery) -> list[DeliveryStatusHistoryEntry]:
    entries: list[DeliveryStatusHistoryEntry] = [
        DeliveryStatusHistoryEntry(
            status="scheduled",
            label="Delivery scheduled",
            timestamp=delivery.created_at,
            detail=(
                f"Scheduled for {delivery.scheduled_date.isoformat()}"
                if delivery.scheduled_date
                else None
            ),
        )
    ]
    if delivery.dispatched_at is not None:
        entries.append(
            DeliveryStatusHistoryEntry(
                status="dispatched",
                label="Dispatched for delivery",
                timestamp=delivery.dispatched_at,
                detail=None,
            )
        )
    if delivery.delivered_at is not None:
        entries.append(
            DeliveryStatusHistoryEntry(
                status="delivered",
                label="Delivered to retailer",
                timestamp=delivery.delivered_at,
                detail=None,
            )
        )
    if delivery.status == "failed":
        entries.append(
            DeliveryStatusHistoryEntry(
                status="failed",
                label="Delivery failed",
                timestamp=delivery.updated_at,
                detail=delivery.failure_reason,
            )
        )
    return entries


def _to_delivery_detail(delivery: Delivery) -> DeliveryDetailResponse:
    allowed = ALLOWED_TRANSITIONS.get(delivery.status, [])
    return DeliveryDetailResponse(
        id=delivery.id,
        business_id=delivery.business_id,
        delivery_reference=delivery.delivery_reference,
        order_id=delivery.order_id,
        order_number=delivery.order.order_number,
        order_status=delivery.order.status,
        order_total_amount=Decimal(str(delivery.order.total_amount)).quantize(
            Decimal("0.01")
        ),
        status=delivery.status,  # type: ignore[arg-type]
        retailer_name_snapshot=delivery.retailer_name_snapshot,
        retailer_phone_snapshot=delivery.retailer_phone_snapshot,
        delivery_address_snapshot=delivery.delivery_address_snapshot,
        scheduled_date=delivery.scheduled_date,
        dispatched_at=delivery.dispatched_at,
        delivered_at=delivery.delivered_at,
        failure_reason=delivery.failure_reason,
        notes=delivery.notes,
        created_at=delivery.created_at,
        updated_at=delivery.updated_at,
        items=[
            DeliveryOrderItemSummary(
                id=item.id,
                product_name_snapshot=item.product_name_snapshot,
                sku_snapshot=item.sku_snapshot,
                quantity=item.quantity,
            )
            for item in delivery.order.items
        ],
        allowed_transitions=allowed,
        status_history=_build_status_history(delivery),
    )


class DeliveryService:
    """Enforces atomic delivery creation on approval and strict status transitions."""

    @staticmethod
    def create_delivery_for_confirmed_order(db: Session, order: Order) -> Delivery:
        """Create a Delivery snapshot inside the caller's active approval transaction."""
        if order.status != "confirmed":
            raise BusinessValidationError(
                "Deliveries can only be created for confirmed orders."
            )

        existing = DeliveryRepository.get_by_order_id(db, order.business_id, order.id)
        if existing is not None:
            raise ConflictError(
                f"A delivery already exists for order '{order.order_number}'."
            )

        scheduled_date = order.requested_delivery_date or datetime.now(UTC).date()
        order.scheduled_delivery_date = scheduled_date

        delivery = Delivery(
            business_id=order.business_id,
            order_id=order.id,
            delivery_reference=DeliveryRepository.generate_delivery_reference(
                db, order.business_id, order.order_number
            ),
            status="scheduled",
            delivery_address_snapshot=order.retailer.address,
            retailer_name_snapshot=order.retailer.shop_name,
            retailer_phone_snapshot=order.retailer.phone_number,
            scheduled_date=scheduled_date,
            notes=order.notes,
        )
        db.add(delivery)
        return delivery

    @staticmethod
    def list_deliveries(
        db: Session,
        actor: BusinessUser,
        *,
        search: str | None = None,
        status: DeliveryStatus | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        sort_by: DeliverySortField = "scheduled_date",
        sort_order: SortOrder = "desc",
        page: int = 1,
        page_size: int = 20,
    ) -> DeliveryListResponse:
        deliveries, total, summary_tuple = DeliveryRepository.list_deliveries(
            db,
            actor.business_id,
            search=search,
            status=status,
            date_from=date_from,
            date_to=date_to,
            sort_by=sort_by,
            sort_order=sort_order,
            page=page,
            page_size=page_size,
        )

        items = [
            DeliveryListItemResponse(
                id=d.id,
                delivery_reference=d.delivery_reference,
                order_id=d.order_id,
                order_number=d.order.order_number,
                retailer_name_snapshot=d.retailer_name_snapshot,
                retailer_phone_snapshot=d.retailer_phone_snapshot,
                delivery_address_snapshot=d.delivery_address_snapshot,
                status=d.status,  # type: ignore[arg-type]
                scheduled_date=d.scheduled_date,
                dispatched_at=d.dispatched_at,
                delivered_at=d.delivered_at,
                created_at=d.created_at,
            )
            for d in deliveries
        ]

        return DeliveryListResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=DeliveryRepository.compute_total_pages(total, page_size),
            summary=DeliverySummaryMetrics(
                total_deliveries=summary_tuple[0],
                scheduled_count=summary_tuple[1],
                dispatched_count=summary_tuple[2],
                delivered_count=summary_tuple[3],
                failed_count=summary_tuple[4],
            ),
        )

    @staticmethod
    def get_delivery_detail(
        db: Session, actor: BusinessUser, delivery_id: uuid.UUID
    ) -> DeliveryDetailResponse:
        delivery = DeliveryRepository.get_delivery_detail(
            db, actor.business_id, delivery_id
        )
        if delivery is None:
            raise NotFoundError("Delivery not found.")
        return _to_delivery_detail(delivery)

    @staticmethod
    def update_delivery_status(
        db: Session,
        actor: BusinessUser,
        delivery_id: uuid.UUID,
        payload: DeliveryStatusUpdateRequest,
    ) -> DeliveryDetailResponse:
        delivery = DeliveryRepository.get_delivery_locked(
            db, actor.business_id, delivery_id
        )
        if delivery is None:
            raise NotFoundError("Delivery not found.")

        allowed = ALLOWED_TRANSITIONS.get(delivery.status, [])
        if payload.status not in allowed:
            raise ConflictError(
                f"Cannot transition delivery '{delivery.delivery_reference}' "
                f"from '{delivery.status}' to '{payload.status}'."
            )

        if payload.status == "failed":
            if not payload.failure_reason or len(payload.failure_reason) < 3:
                raise BusinessValidationError(
                    "A failure reason (at least 3 characters) is required when marking delivery as failed."
                )
            delivery.failure_reason = payload.failure_reason

        now = datetime.now(UTC)
        delivery.status = payload.status
        if payload.notes is not None:
            delivery.notes = payload.notes

        if payload.status == "dispatched":
            delivery.dispatched_at = now
            delivery.order.status = "dispatched"
        elif payload.status == "delivered":
            delivery.delivered_at = now
            delivery.order.status = "delivered"

        try:
            db.commit()
            db.refresh(delivery)
        except IntegrityError as exc:
            db.rollback()
            raise ConflictError("Unable to update delivery status.") from exc

        refreshed = DeliveryRepository.get_delivery_detail(
            db, actor.business_id, delivery.id
        )
        if refreshed is None:
            raise NotFoundError("Delivery not found.")
        return _to_delivery_detail(refreshed)
