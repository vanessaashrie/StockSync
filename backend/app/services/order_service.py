"""Business logic for wholesale Order creation, validation, editing, and cancellation."""

from collections import OrderedDict
from datetime import date
from decimal import Decimal
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessValidationError, ConflictError, NotFoundError
from app.models.business_user import BusinessUser
from app.models.order import Order, OrderItem
from app.repositories.order_repository import OrderRepository
from app.repositories.retailer_repository import RetailerRepository
from app.schemas.order import (
    OrderApprovalSummary,
    OrderCancelRequest,
    OrderCreate,
    OrderDetailResponse,
    OrderItemInput,
    OrderItemResponse,
    OrderListItemResponse,
    OrderListResponse,
    OrderRetailerSummary,
    OrderSortField,
    OrderStatus,
    OrderSummaryMetrics,
    OrderUpdate,
    SortOrder,
)

EDITABLE_STATUSES = frozenset(
    {"received", "processing", "needs_clarification", "pending_approval"}
)
CANCELLABLE_STATUSES = frozenset(
    {"received", "processing", "needs_clarification", "pending_approval"}
)


def _consolidate_and_build_items(
    db: Session,
    business_id: uuid.UUID,
    raw_items: list[OrderItemInput],
) -> tuple[list[OrderItem], Decimal]:
    """Consolidate duplicate product lines, verify stock, and compute decimal totals."""
    consolidated: OrderedDict[uuid.UUID, int] = OrderedDict()
    for line in raw_items:
        consolidated[line.product_id] = consolidated.get(line.product_id, 0) + line.quantity

    products_map = OrderRepository.get_active_products_by_ids(
        db, business_id, list(consolidated.keys())
    )

    built_items: list[OrderItem] = []
    subtotal = Decimal("0.00")

    for product_id, quantity in consolidated.items():
        product = products_map.get(product_id)
        if product is None:
            raise BusinessValidationError(
                f"Product '{product_id}' was not found or is inactive in this business."
            )

        if quantity > product.stock_quantity:
            raise BusinessValidationError(
                f"Insufficient stock for '{product.name}' ({product.sku}): "
                f"requested {quantity}, available {product.stock_quantity}."
            )

        unit_price = Decimal(str(product.selling_price)).quantize(Decimal("0.01"))
        line_total = (unit_price * quantity).quantize(Decimal("0.01"))
        subtotal = (subtotal + line_total).quantize(Decimal("0.01"))

        built_items.append(
            OrderItem(
                business_id=business_id,
                product_id=product.id,
                product_name_snapshot=product.name,
                sku_snapshot=product.sku,
                quantity=quantity,
                unit_price=unit_price,
                line_total=line_total,
            )
        )

    return built_items, subtotal


def _to_order_detail(order: Order) -> OrderDetailResponse:
    return OrderDetailResponse(
        id=order.id,
        business_id=order.business_id,
        order_number=order.order_number,
        status=order.status,  # type: ignore[arg-type]
        source=order.source,  # type: ignore[arg-type]
        subtotal_amount=Decimal(str(order.subtotal_amount)).quantize(Decimal("0.01")),
        tax_amount=Decimal(str(order.tax_amount)).quantize(Decimal("0.01")),
        total_amount=Decimal(str(order.total_amount)).quantize(Decimal("0.01")),
        notes=order.notes,
        requested_delivery_date=order.requested_delivery_date,
        scheduled_delivery_date=order.scheduled_delivery_date,
        created_at=order.created_at,
        updated_at=order.updated_at,
        retailer=OrderRetailerSummary(
            id=order.retailer.id,
            shop_name=order.retailer.shop_name,
            owner_name=order.retailer.owner_name,
            phone_number=order.retailer.phone_number,
            address=order.retailer.address,
        ),
        items=[
            OrderItemResponse(
                id=item.id,
                product_id=item.product_id,
                product_name_snapshot=item.product_name_snapshot,
                sku_snapshot=item.sku_snapshot,
                quantity=item.quantity,
                unit_price=Decimal(str(item.unit_price)).quantize(Decimal("0.01")),
                line_total=Decimal(str(item.line_total)).quantize(Decimal("0.01")),
            )
            for item in order.items
        ],
        approval_history=[
            OrderApprovalSummary(
                id=a.id,
                action=a.action,  # type: ignore[arg-type]
                approval_source=a.approval_source,  # type: ignore[arg-type]
                reason=a.reason,
                order_total_snapshot=Decimal(str(a.order_total_snapshot)).quantize(Decimal("0.01")),
                performed_by_user_id=a.performed_by_user_id,
                performed_by_name=a.performed_by.full_name if a.performed_by else None,
                performed_by_email=a.performed_by.email if a.performed_by else None,
                created_at=a.created_at,
            )
            for a in order.approvals
        ],
        can_edit=order.status in EDITABLE_STATUSES,
        can_cancel=order.status in CANCELLABLE_STATUSES,
    )


class OrderService:
    """Manages order creation and edits without deducting inventory prematurely."""

    @staticmethod
    def list_orders(
        db: Session,
        actor: BusinessUser,
        *,
        search: str | None = None,
        status: OrderStatus | None = None,
        retailer_id: uuid.UUID | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        sort_by: OrderSortField = "created_at",
        sort_order: SortOrder = "desc",
        page: int = 1,
        page_size: int = 20,
    ) -> OrderListResponse:
        orders, total, summary_tuple = OrderRepository.list_orders(
            db,
            actor.business_id,
            search=search,
            status=status,
            retailer_id=retailer_id,
            date_from=date_from,
            date_to=date_to,
            sort_by=sort_by,
            sort_order=sort_order,
            page=page,
            page_size=page_size,
        )

        items = [
            OrderListItemResponse(
                id=order.id,
                order_number=order.order_number,
                retailer_id=order.retailer_id,
                retailer_shop_name=order.retailer.shop_name,
                status=order.status,  # type: ignore[arg-type]
                source=order.source,  # type: ignore[arg-type]
                item_count=len(order.items),
                total_amount=Decimal(str(order.total_amount)).quantize(Decimal("0.01")),
                requested_delivery_date=order.requested_delivery_date,
                created_at=order.created_at,
                updated_at=order.updated_at,
            )
            for order in orders
        ]

        summary = OrderSummaryMetrics(
            total_orders=summary_tuple[0],
            pending_approval_count=summary_tuple[1],
            confirmed_count=summary_tuple[2],
            total_pending_value=summary_tuple[3],
        )

        return OrderListResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=OrderRepository.compute_total_pages(total, page_size),
            summary=summary,
        )

    @staticmethod
    def create_order(
        db: Session, actor: BusinessUser, payload: OrderCreate
    ) -> OrderDetailResponse:
        retailer = RetailerRepository.get_retailer_by_id(
            db, actor.business_id, payload.retailer_id
        )
        if retailer is None:
            raise BusinessValidationError(
                "Selected retailer was not found in your business."
            )

        order_items, subtotal = _consolidate_and_build_items(
            db, actor.business_id, payload.items
        )
        order_number = OrderRepository.generate_order_number(db, actor.business_id)

        order = Order(
            business_id=actor.business_id,
            retailer_id=retailer.id,
            order_number=order_number,
            status="pending_approval",
            source="dashboard",
            subtotal_amount=subtotal,
            tax_amount=Decimal("0.00"),
            total_amount=subtotal,
            notes=payload.notes,
            requested_delivery_date=payload.requested_delivery_date,
            items=order_items,
        )
        db.add(order)
        try:
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            raise ConflictError("Unable to create order due to a duplicate reference.") from exc

        # Automatic approval runs only after the order draft is durably committed.
        # Insufficient stock or concurrent conflicts leave the order pending for manual review.
        from app.services.approval_service import ApprovalService

        ApprovalService.try_auto_approve_order(db, actor.business_id, order.id)

        saved = OrderRepository.get_order_by_id(db, actor.business_id, order.id)
        if saved is None:
            raise NotFoundError("Order not found after creation.")
        return _to_order_detail(saved)

    @staticmethod
    def create_whatsapp_order_draft(
        db: Session,
        *,
        business_id: uuid.UUID,
        retailer_id: uuid.UUID,
        items: list[OrderItemInput],
        source_message_id: str,
        notes: str | None = None,
        requested_delivery_date: date | None = None,
    ) -> Order:
        """Create a pending_approval WhatsApp order draft without deducting inventory."""
        retailer = RetailerRepository.get_retailer_by_id(db, business_id, retailer_id)
        if retailer is None:
            raise BusinessValidationError(
                "Matched retailer was not found or is inactive in this business."
            )

        order_items, subtotal = _consolidate_and_build_items(db, business_id, items)
        order_number = OrderRepository.generate_order_number(db, business_id)

        order = Order(
            business_id=business_id,
            retailer_id=retailer.id,
            order_number=order_number,
            status="pending_approval",
            source="whatsapp",
            subtotal_amount=subtotal,
            tax_amount=Decimal("0.00"),
            total_amount=subtotal,
            notes=notes,
            source_message_id=source_message_id,
            requested_delivery_date=requested_delivery_date,
            items=order_items,
        )
        db.add(order)
        db.flush()
        return order

    @staticmethod
    def get_order_detail(
        db: Session, actor: BusinessUser, order_id: uuid.UUID
    ) -> OrderDetailResponse:
        order = OrderRepository.get_order_by_id(db, actor.business_id, order_id)
        if order is None:
            raise NotFoundError("Order not found.")
        return _to_order_detail(order)

    @staticmethod
    def update_order(
        db: Session,
        actor: BusinessUser,
        order_id: uuid.UUID,
        payload: OrderUpdate,
    ) -> OrderDetailResponse:
        order = OrderRepository.get_order_by_id(db, actor.business_id, order_id)
        if order is None:
            raise NotFoundError("Order not found.")

        if order.status not in EDITABLE_STATUSES:
            raise ConflictError(
                f"Cannot edit order in '{order.status}' status. Only pending orders can be edited."
            )

        updates = payload.model_dump(exclude_unset=True)
        if "notes" in updates:
            order.notes = payload.notes
        if "requested_delivery_date" in updates:
            order.requested_delivery_date = payload.requested_delivery_date

        if payload.items is not None:
            new_items, subtotal = _consolidate_and_build_items(
                db, actor.business_id, payload.items
            )
            order.items.clear()
            db.flush()
            for item in new_items:
                order.items.append(item)
            order.subtotal_amount = subtotal
            order.tax_amount = Decimal("0.00")
            order.total_amount = subtotal

        db.commit()
        refreshed = OrderRepository.get_order_by_id(db, actor.business_id, order.id)
        if refreshed is None:
            raise NotFoundError("Order not found.")
        return _to_order_detail(refreshed)

    @staticmethod
    def cancel_order(
        db: Session,
        actor: BusinessUser,
        order_id: uuid.UUID,
        payload: OrderCancelRequest | None = None,
    ) -> OrderDetailResponse:
        order = OrderRepository.get_order_by_id(db, actor.business_id, order_id)
        if order is None:
            raise NotFoundError("Order not found.")

        if order.status not in CANCELLABLE_STATUSES:
            raise ConflictError(
                f"Cannot cancel order in '{order.status}' status."
            )

        order.status = "cancelled"
        if payload and payload.reason:
            prefix = f"{order.notes}\n" if order.notes else ""
            order.notes = f"{prefix}Cancelled: {payload.reason}"

        db.commit()
        refreshed = OrderRepository.get_order_by_id(db, actor.business_id, order.id)
        if refreshed is None:
            raise NotFoundError("Order not found.")
        return _to_order_detail(refreshed)
