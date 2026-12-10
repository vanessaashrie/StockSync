"""Transactional order approval, rejection, and stock deduction service."""

from datetime import UTC, date, datetime
from decimal import Decimal
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.core.exceptions import BusinessValidationError, ConflictError, NotFoundError
from app.models.business_user import BusinessUser
from app.models.business import Business
from app.models.inventory_movement import InventoryMovement
from app.models.order import Order
from app.models.order_approval import OrderApproval
from app.repositories.approval_repository import ApprovalRepository
from app.schemas.approval import (
    ApprovalDecisionResponse,
    ApprovalQueueItemResponse,
    ApprovalQueueListResponse,
    ApprovalReviewDetailResponse,
    ApprovalReviewItemResponse,
    ApprovalSortField,
    ApprovalStatusFilter,
    ApprovalSummaryMetrics,
    OrderApprovalAuditResponse,
    RejectOrderRequest,
    SortOrder,
)
from app.schemas.order import OrderRetailerSummary
from app.services.delivery_service import DeliveryService
from app.services.order_service import EDITABLE_STATUSES


def _count_shortages(order: Order) -> int:
    shortages = 0
    for item in order.items:
        product = item.product
        available = product.stock_quantity if (product and product.is_active) else 0
        if item.quantity > available:
            shortages += 1
    return shortages


def _to_audit_response(approval: OrderApproval) -> OrderApprovalAuditResponse:
    return OrderApprovalAuditResponse(
        id=approval.id,
        order_id=approval.order_id,
        action=approval.action,  # type: ignore[arg-type]
        approval_source=approval.approval_source,  # type: ignore[arg-type]
        reason=approval.reason,
        order_total_snapshot=Decimal(str(approval.order_total_snapshot)).quantize(Decimal("0.01")),
        performed_by_user_id=approval.performed_by_user_id,
        performed_by_name=approval.performed_by.full_name if approval.performed_by else None,
        performed_by_email=approval.performed_by.email if approval.performed_by else None,
        created_at=approval.created_at,
    )


class ApprovalService:
    """Enforces transactional approval, stock deduction, audit logging, and rejection rules."""

    @staticmethod
    def list_queue(
        db: Session,
        actor: BusinessUser,
        *,
        search: str | None = None,
        status_filter: ApprovalStatusFilter = "pending_approval",
        date_from: date | None = None,
        date_to: date | None = None,
        sort_by: ApprovalSortField = "created_at",
        sort_order: SortOrder = "desc",
        page: int = 1,
        page_size: int = 20,
    ) -> ApprovalQueueListResponse:
        orders, total, pending_orders = ApprovalRepository.list_queue(
            db,
            actor.business_id,
            search=search,
            status_filter=status_filter,
            date_from=date_from,
            date_to=date_to,
            sort_by=sort_by,
            sort_order=sort_order,
            page=page,
            page_size=page_size,
        )

        ready_count = 0
        issue_count = 0
        pending_value = Decimal("0.00")
        for po in pending_orders:
            pending_value = (
                pending_value + Decimal(str(po.total_amount))
            ).quantize(Decimal("0.01"))
            if _count_shortages(po) == 0:
                ready_count += 1
            else:
                issue_count += 1

        items: list[ApprovalQueueItemResponse] = []
        for order in orders:
            shortages = _count_shortages(order)
            items.append(
                ApprovalQueueItemResponse(
                    id=order.id,
                    order_number=order.order_number,
                    retailer_id=order.retailer_id,
                    retailer_shop_name=order.retailer.shop_name,
                    status=order.status,  # type: ignore[arg-type]
                    source=order.source,  # type: ignore[arg-type]
                    item_count=len(order.items),
                    total_amount=Decimal(str(order.total_amount)).quantize(Decimal("0.01")),
                    requested_delivery_date=order.requested_delivery_date,
                    stock_availability="sufficient" if shortages == 0 else "insufficient",
                    insufficient_items_count=shortages,
                    created_at=order.created_at,
                )
            )

        return ApprovalQueueListResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=ApprovalRepository.compute_total_pages(total, page_size),
            summary=ApprovalSummaryMetrics(
                pending_approval_count=len(pending_orders),
                total_pending_value=pending_value,
                ready_to_approve_count=ready_count,
                stock_issue_count=issue_count,
            ),
        )

    @staticmethod
    def get_review_detail(
        db: Session, actor: BusinessUser, order_id: uuid.UUID
    ) -> ApprovalReviewDetailResponse:
        order = ApprovalRepository.get_order_for_review(db, actor.business_id, order_id)
        if order is None:
            raise NotFoundError("Order not found.")

        review_items: list[ApprovalReviewItemResponse] = []
        warnings: list[str] = []

        for item in order.items:
            product = item.product
            available = product.stock_quantity if (product and product.is_active) else 0
            shortage = item.quantity > available
            if shortage:
                warnings.append(
                    f"{item.product_name_snapshot} ({item.sku_snapshot}): "
                    f"requested {item.quantity}, available {available}."
                )
            review_items.append(
                ApprovalReviewItemResponse(
                    id=item.id,
                    product_id=item.product_id,
                    product_name_snapshot=item.product_name_snapshot,
                    sku_snapshot=item.sku_snapshot,
                    quantity=item.quantity,
                    available_stock=available,
                    has_stock_shortage=shortage,
                    unit_price=Decimal(str(item.unit_price)).quantize(Decimal("0.01")),
                    line_total=Decimal(str(item.line_total)).quantize(Decimal("0.01")),
                )
            )

        is_pending = order.status == "pending_approval"
        return ApprovalReviewDetailResponse(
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
            items=review_items,
            stock_warnings=warnings,
            can_approve=is_pending and len(warnings) == 0 and len(review_items) > 0,
            can_reject=is_pending,
            can_edit=order.status in EDITABLE_STATUSES,
            approval_history=[_to_audit_response(a) for a in order.approvals],
        )

    @staticmethod
    def approve_order(
        db: Session,
        actor: BusinessUser | None,
        order_id: uuid.UUID,
        *,
        approval_source: str = "manual",
        business_id: uuid.UUID | None = None,
    ) -> ApprovalDecisionResponse:
        # Step 3 & 4: Fetch and row-lock the order scoped to actor's business
        scoped_business_id = business_id or (actor.business_id if actor is not None else None)
        if scoped_business_id is None:
            raise NotFoundError("Business context is required.")
        order = ApprovalRepository.get_order_locked(
            db,
            scoped_business_id,
            order_id,
        )
        if order is None:
            raise NotFoundError("Order not found.")

        # Step 5: Verify order is still pending_approval
        if order.status != "pending_approval":
            raise ConflictError(
                f"Order '{order.order_number}' cannot be approved because its status is '{order.status}'."
            )

        if not order.items:
            raise BusinessValidationError("Cannot approve an order with no line items.")

        business_id = actor.business_id if actor is not None else order.business_id

        if ApprovalRepository.has_order_deduction_movements(db, business_id, order.id):
            raise ConflictError("Inventory deductions have already been recorded for this order.")

        # Step 3 (products): Lock all referenced products in deterministic ID order
        product_ids = [item.product_id for item in order.items]
        products_map = ApprovalRepository.get_products_locked(
            db, business_id, product_ids
        )

        # Step 6 & 7: Recheck current stock for EVERY item before mutating anything
        for item in order.items:
            product = products_map.get(item.product_id)
            if product is None or not product.is_active:
                raise BusinessValidationError(
                    f"Product '{item.product_name_snapshot}' ({item.sku_snapshot}) is no longer active."
                )
            if product.stock_quantity < item.quantity:
                raise BusinessValidationError(
                    f"Insufficient stock for '{product.name}' ({product.sku}): "
                    f"requested {item.quantity}, available {product.stock_quantity}."
                )

        # Step 8 & 9: Deduct quantities and create one InventoryMovement per affected product
        movements_created = 0
        for item in order.items:
            product = products_map[item.product_id]
            previous_stock = product.stock_quantity
            new_stock = previous_stock - item.quantity
            product.stock_quantity = new_stock

            db.add(
                InventoryMovement(
                    business_id=business_id,
                    product_id=product.id,
                    performed_by_user_id=actor.id if actor is not None else None,
                    movement_type="order_deduction",
                    quantity=item.quantity,
                    previous_stock=previous_stock,
                    new_stock=new_stock,
                    reason=f"Order {order.order_number} confirmed",
                    reference_type="order",
                    reference_id=order.id,
                )
            )
            movements_created += 1

        # Step 10 & 11: Record approval audit + update order status to confirmed
        now = datetime.now(UTC)
        order.status = "confirmed"
        order.approved_by_user_id = actor.id if actor is not None else None
        order.approved_at = now

        approval = OrderApproval(
            business_id=business_id,
            order_id=order.id,
            performed_by_user_id=actor.id if actor is not None else None,
            action="approved",
            approval_source=approval_source,
            reason=None,
            order_total_snapshot=Decimal(str(order.total_amount)).quantize(Decimal("0.01")),
        )
        db.add(approval)

        # Create scheduled delivery snapshot atomically in the same transaction
        DeliveryService.create_delivery_for_confirmed_order(db, order)

        # Step 12: Atomic commit (rollback on any failure or concurrent unique violation)
        try:
            db.commit()
            db.refresh(approval)
        except IntegrityError as exc:
            db.rollback()
            raise ConflictError(
                f"Order '{order.order_number}' has already been processed."
            ) from exc
        except Exception:
            db.rollback()
            raise

        return ApprovalDecisionResponse(
            order_id=order.id,
            order_number=order.order_number,
            status="confirmed",
            decision="approved",
            approval=_to_audit_response(approval),
            movements_created=movements_created,
        )

    @staticmethod
    def try_auto_approve_order(
        db: Session,
        business_id: uuid.UUID,
        order_id: uuid.UUID,
    ) -> ApprovalDecisionResponse | None:
        """Approve an eligible order through the existing locked approval transaction."""
        business = db.execute(
            select(Business).where(Business.id == business_id, Business.is_active.is_(True))
        ).scalar_one_or_none()
        if business is None or not business.auto_approval_enabled:
            return None

        order = ApprovalRepository.get_order_for_review(db, business_id, order_id)
        if order is None:
            return None

        total = Decimal(str(order.total_amount)).quantize(Decimal("0.01"))
        limit = Decimal(str(business.auto_approval_limit)).quantize(Decimal("0.01"))
        if total > limit:
            return None

        try:
            return ApprovalService.approve_order(
                db,
                None,
                order_id,
                approval_source="automatic",
                business_id=business_id,
            )
        except (BusinessValidationError, ConflictError):
            db.rollback()
            return None

    @staticmethod
    def reject_order(
        db: Session,
        actor: BusinessUser,
        order_id: uuid.UUID,
        payload: RejectOrderRequest,
    ) -> ApprovalDecisionResponse:
        order = ApprovalRepository.get_order_locked(db, actor.business_id, order_id)
        if order is None:
            raise NotFoundError("Order not found.")

        if order.status != "pending_approval":
            raise ConflictError(
                f"Order '{order.order_number}' cannot be rejected because its status is '{order.status}'."
            )

        order.status = "rejected"
        order.approved_by_user_id = actor.id
        order.approved_at = datetime.now(UTC)

        approval = OrderApproval(
            business_id=actor.business_id,
            order_id=order.id,
            performed_by_user_id=actor.id,
            action="rejected",
            reason=payload.reason,
            order_total_snapshot=Decimal(str(order.total_amount)).quantize(Decimal("0.01")),
        )
        db.add(approval)

        try:
            db.commit()
            db.refresh(approval)
        except IntegrityError as exc:
            db.rollback()
            raise ConflictError(
                f"Order '{order.order_number}' has already been processed."
            ) from exc

        return ApprovalDecisionResponse(
            order_id=order.id,
            order_number=order.order_number,
            status="rejected",
            decision="rejected",
            approval=_to_audit_response(approval),
            movements_created=0,
        )
