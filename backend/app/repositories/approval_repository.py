"""Repository layer for Approvals queue, row-locked approval transactions, and audit logs."""

from datetime import UTC, date, datetime, time
import math
import uuid

from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.inventory_movement import InventoryMovement
from app.models.order import Order, OrderItem
from app.models.order_approval import OrderApproval
from app.models.product import Product
from app.models.retailer import Retailer
from app.schemas.approval import ApprovalSortField, ApprovalStatusFilter, SortOrder

SORT_COLUMN_MAP = {
    "created_at": Order.created_at,
    "order_number": Order.order_number,
    "total_amount": Order.total_amount,
    "requested_delivery_date": Order.requested_delivery_date,
}


class ApprovalRepository:
    """Encapsulates queries and row locks for order approval and rejection workflows."""

    @staticmethod
    def list_queue(
        db: Session,
        business_id: uuid.UUID,
        *,
        search: str | None = None,
        status_filter: ApprovalStatusFilter = "pending_approval",
        date_from: date | None = None,
        date_to: date | None = None,
        sort_by: ApprovalSortField = "created_at",
        sort_order: SortOrder = "desc",
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Order], int, list[Order]]:
        # Load pending orders for accurate business-wide summary metrics (stock readiness)
        pending_orders = list(
            db.execute(
                select(Order)
                .options(selectinload(Order.items).joinedload(OrderItem.product))
                .where(
                    Order.business_id == business_id,
                    Order.status == "pending_approval",
                )
            )
            .scalars()
            .unique()
            .all()
        )

        filters = [Order.business_id == business_id]
        if status_filter != "all":
            filters.append(Order.status == status_filter)
        else:
            filters.append(Order.status.in_(("pending_approval", "confirmed", "rejected")))

        needs_retailer_join = False
        if search:
            needs_retailer_join = True
            pattern = f"%{search.strip()}%"
            filters.append(
                or_(
                    Order.order_number.ilike(pattern),
                    Retailer.shop_name.ilike(pattern),
                    Retailer.phone_number.ilike(pattern),
                )
            )

        if date_from:
            filters.append(Order.created_at >= datetime.combine(date_from, time.min, tzinfo=UTC))
        if date_to:
            filters.append(Order.created_at <= datetime.combine(date_to, time.max, tzinfo=UTC))

        count_stmt = select(func.count(Order.id)).select_from(Order)
        if needs_retailer_join:
            count_stmt = count_stmt.join(Retailer, Order.retailer_id == Retailer.id)
        total = db.execute(count_stmt.where(*filters)).scalar_one()

        sort_col = SORT_COLUMN_MAP[sort_by]
        order_expr = asc(sort_col) if sort_order == "asc" else desc(sort_col)
        offset = (page - 1) * page_size

        stmt = select(Order).options(
            joinedload(Order.retailer),
            selectinload(Order.items).joinedload(OrderItem.product),
        )
        if needs_retailer_join:
            stmt = stmt.join(Retailer, Order.retailer_id == Retailer.id)

        items = list(
            db.execute(
                stmt.where(*filters)
                .order_by(order_expr, desc(Order.created_at))
                .offset(offset)
                .limit(page_size)
            )
            .scalars()
            .unique()
            .all()
        )

        return items, int(total), pending_orders

    @staticmethod
    def compute_total_pages(total: int, page_size: int) -> int:
        return max(1, math.ceil(total / page_size)) if total > 0 else 1

    @staticmethod
    def get_order_for_review(
        db: Session, business_id: uuid.UUID, order_id: uuid.UUID
    ) -> Order | None:
        return db.execute(
            select(Order)
            .options(
                joinedload(Order.retailer),
                selectinload(Order.items).joinedload(OrderItem.product),
                selectinload(Order.approvals).joinedload(OrderApproval.performed_by),
            )
            .where(Order.id == order_id, Order.business_id == business_id)
        ).scalar_one_or_none()

    @staticmethod
    def get_order_locked(
        db: Session, business_id: uuid.UUID, order_id: uuid.UUID
    ) -> Order | None:
        return db.execute(
            select(Order)
            .options(selectinload(Order.retailer), selectinload(Order.items))
            .where(Order.id == order_id, Order.business_id == business_id)
            .with_for_update()
        ).scalar_one_or_none()

    @staticmethod
    def get_products_locked(
        db: Session, business_id: uuid.UUID, product_ids: list[uuid.UUID]
    ) -> dict[uuid.UUID, Product]:
        if not product_ids:
            return {}
        sorted_ids = sorted(set(product_ids))
        rows = (
            db.execute(
                select(Product)
                .where(
                    Product.business_id == business_id,
                    Product.id.in_(sorted_ids),
                )
                .order_by(asc(Product.id))
                .with_for_update()
            )
            .scalars()
            .all()
        )
        return {p.id: p for p in rows}

    @staticmethod
    def has_order_deduction_movements(
        db: Session, business_id: uuid.UUID, order_id: uuid.UUID
    ) -> bool:
        count = db.execute(
            select(func.count())
            .select_from(InventoryMovement)
            .where(
                InventoryMovement.business_id == business_id,
                InventoryMovement.reference_type == "order",
                InventoryMovement.reference_id == order_id,
                InventoryMovement.movement_type == "order_deduction",
            )
        ).scalar_one()
        return int(count) > 0
