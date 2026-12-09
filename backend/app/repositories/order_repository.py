"""Repository layer for tenant-scoped Order and OrderItem queries."""

from datetime import UTC, date, datetime, time
from decimal import Decimal
import math
import uuid

from sqlalchemy import asc, case, desc, func, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.order import Order, OrderItem
from app.models.order_approval import OrderApproval
from app.models.product import Product
from app.models.retailer import Retailer
from app.schemas.order import OrderSortField, OrderStatus, SortOrder

SORT_COLUMN_MAP = {
    "created_at": Order.created_at,
    "order_number": Order.order_number,
    "total_amount": Order.total_amount,
    "status": Order.status,
}


class OrderRepository:
    """Encapsulates SQLAlchemy queries for orders with eager loading to avoid N+1."""

    @staticmethod
    def list_orders(
        db: Session,
        business_id: uuid.UUID,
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
    ) -> tuple[list[Order], int, tuple[int, int, int, Decimal]]:
        summary_row = db.execute(
            select(
                func.count(Order.id).label("total_orders"),
                func.coalesce(
                    func.sum(case((Order.status == "pending_approval", 1), else_=0)),
                    0,
                ).label("pending_approval_count"),
                func.coalesce(
                    func.sum(
                        case(
                            (
                                Order.status.in_(
                                    ("confirmed", "approved", "scheduled", "dispatched", "delivered")
                                ),
                                1,
                            ),
                            else_=0,
                        )
                    ),
                    0,
                ).label("confirmed_count"),
                func.coalesce(
                    func.sum(
                        case(
                            (Order.status == "pending_approval", Order.total_amount),
                            else_=Decimal("0.00"),
                        )
                    ),
                    Decimal("0.00"),
                ).label("total_pending_value"),
            ).where(Order.business_id == business_id)
        ).one()

        filters = [Order.business_id == business_id]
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

        if status:
            filters.append(Order.status == status)

        if retailer_id:
            filters.append(Order.retailer_id == retailer_id)

        if date_from:
            start_dt = datetime.combine(date_from, time.min, tzinfo=UTC)
            filters.append(Order.created_at >= start_dt)

        if date_to:
            end_dt = datetime.combine(date_to, time.max, tzinfo=UTC)
            filters.append(Order.created_at <= end_dt)

        count_stmt = select(func.count(Order.id)).select_from(Order)
        if needs_retailer_join:
            count_stmt = count_stmt.join(Retailer, Order.retailer_id == Retailer.id)
        total = db.execute(count_stmt.where(*filters)).scalar_one()

        sort_col = SORT_COLUMN_MAP[sort_by]
        order_expr = asc(sort_col) if sort_order == "asc" else desc(sort_col)
        offset = (page - 1) * page_size

        stmt = (
            select(Order)
            .options(joinedload(Order.retailer), selectinload(Order.items))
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

        summary_tuple = (
            int(summary_row.total_orders or 0),
            int(summary_row.pending_approval_count or 0),
            int(summary_row.confirmed_count or 0),
            Decimal(str(summary_row.total_pending_value or "0.00")).quantize(Decimal("0.01")),
        )
        return items, int(total), summary_tuple

    @staticmethod
    def compute_total_pages(total: int, page_size: int) -> int:
        return max(1, math.ceil(total / page_size)) if total > 0 else 1

    @staticmethod
    def get_order_by_id(
        db: Session, business_id: uuid.UUID, order_id: uuid.UUID
    ) -> Order | None:
        return db.execute(
            select(Order)
            .options(
                joinedload(Order.retailer),
                selectinload(Order.items),
                selectinload(Order.approvals).joinedload(OrderApproval.performed_by),
            )
            .where(Order.id == order_id, Order.business_id == business_id)
        ).scalar_one_or_none()

    @staticmethod
    def get_active_products_by_ids(
        db: Session, business_id: uuid.UUID, product_ids: list[uuid.UUID]
    ) -> dict[uuid.UUID, Product]:
        if not product_ids:
            return {}
        rows = db.execute(
            select(Product).where(
                Product.business_id == business_id,
                Product.is_active.is_(True),
                Product.id.in_(product_ids),
            )
        ).scalars().all()
        return {product.id: product for product in rows}

    @staticmethod
    def generate_order_number(db: Session, business_id: uuid.UUID) -> str:
        """Generate a unique per-business order reference like ORD-20261209-0001."""
        date_prefix = datetime.now(UTC).strftime("%Y%m%d")
        count = db.execute(
            select(func.count()).select_from(Order).where(Order.business_id == business_id)
        ).scalar_one()
        seq = int(count) + 1
        candidate = f"ORD-{date_prefix}-{seq:04d}"
        exists = db.execute(
            select(Order.id).where(
                Order.business_id == business_id, Order.order_number == candidate
            )
        ).scalar_one_or_none()
        if exists is None:
            return candidate
        return f"ORD-{date_prefix}-{uuid.uuid4().hex[:6].upper()}"
