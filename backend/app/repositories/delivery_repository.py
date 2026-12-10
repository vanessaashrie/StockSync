"""Repository layer for tenant-scoped Delivery queries and row locks."""

from datetime import date
import math
import uuid

from sqlalchemy import asc, case, desc, func, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.delivery import Delivery
from app.models.order import Order
from app.schemas.delivery import DeliverySortField, DeliveryStatus, SortOrder

SORT_COLUMN_MAP = {
    "scheduled_date": Delivery.scheduled_date,
    "created_at": Delivery.created_at,
    "delivery_reference": Delivery.delivery_reference,
    "status": Delivery.status,
}


class DeliveryRepository:
    """Encapsulates SQLAlchemy queries for deliveries with eager loading."""

    @staticmethod
    def list_deliveries(
        db: Session,
        business_id: uuid.UUID,
        *,
        search: str | None = None,
        status: DeliveryStatus | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        sort_by: DeliverySortField = "scheduled_date",
        sort_order: SortOrder = "desc",
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Delivery], int, tuple[int, int, int, int, int]]:
        summary_row = db.execute(
            select(
                func.count(Delivery.id).label("total_deliveries"),
                func.coalesce(
                    func.sum(case((Delivery.status == "scheduled", 1), else_=0)), 0
                ).label("scheduled_count"),
                func.coalesce(
                    func.sum(case((Delivery.status == "dispatched", 1), else_=0)), 0
                ).label("dispatched_count"),
                func.coalesce(
                    func.sum(case((Delivery.status == "delivered", 1), else_=0)), 0
                ).label("delivered_count"),
                func.coalesce(
                    func.sum(case((Delivery.status == "failed", 1), else_=0)), 0
                ).label("failed_count"),
            ).where(Delivery.business_id == business_id)
        ).one()

        filters = [Delivery.business_id == business_id]
        needs_order_join = False
        if search:
            needs_order_join = True
            pattern = f"%{search.strip()}%"
            filters.append(
                or_(
                    Delivery.delivery_reference.ilike(pattern),
                    Delivery.retailer_name_snapshot.ilike(pattern),
                    Delivery.retailer_phone_snapshot.ilike(pattern),
                    Order.order_number.ilike(pattern),
                )
            )
        if status:
            filters.append(Delivery.status == status)
        if date_from:
            filters.append(Delivery.scheduled_date >= date_from)
        if date_to:
            filters.append(Delivery.scheduled_date <= date_to)

        count_stmt = select(func.count(Delivery.id)).select_from(Delivery)
        if needs_order_join:
            count_stmt = count_stmt.join(Order, Delivery.order_id == Order.id)
        total = db.execute(count_stmt.where(*filters)).scalar_one()

        sort_col = SORT_COLUMN_MAP[sort_by]
        order_expr = asc(sort_col) if sort_order == "asc" else desc(sort_col)
        offset = (page - 1) * page_size

        stmt = select(Delivery).options(joinedload(Delivery.order))
        if needs_order_join:
            stmt = stmt.join(Order, Delivery.order_id == Order.id)

        items = list(
            db.execute(
                stmt.where(*filters)
                .order_by(order_expr, desc(Delivery.created_at))
                .offset(offset)
                .limit(page_size)
            )
            .scalars()
            .unique()
            .all()
        )

        summary_tuple = (
            int(summary_row.total_deliveries or 0),
            int(summary_row.scheduled_count or 0),
            int(summary_row.dispatched_count or 0),
            int(summary_row.delivered_count or 0),
            int(summary_row.failed_count or 0),
        )
        return items, int(total), summary_tuple

    @staticmethod
    def compute_total_pages(total: int, page_size: int) -> int:
        return max(1, math.ceil(total / page_size)) if total > 0 else 1

    @staticmethod
    def get_delivery_detail(
        db: Session, business_id: uuid.UUID, delivery_id: uuid.UUID
    ) -> Delivery | None:
        return db.execute(
            select(Delivery)
            .options(joinedload(Delivery.order).selectinload(Order.items))
            .where(Delivery.id == delivery_id, Delivery.business_id == business_id)
        ).scalar_one_or_none()

    @staticmethod
    def get_delivery_locked(
        db: Session, business_id: uuid.UUID, delivery_id: uuid.UUID
    ) -> Delivery | None:
        return db.execute(
            select(Delivery)
            .options(selectinload(Delivery.order).selectinload(Order.items))
            .where(Delivery.id == delivery_id, Delivery.business_id == business_id)
            .with_for_update()
        ).scalar_one_or_none()

    @staticmethod
    def get_by_order_id(
        db: Session, business_id: uuid.UUID, order_id: uuid.UUID
    ) -> Delivery | None:
        return db.execute(
            select(Delivery).where(
                Delivery.business_id == business_id,
                Delivery.order_id == order_id,
            )
        ).scalar_one_or_none()

    @staticmethod
    def generate_delivery_reference(
        db: Session, business_id: uuid.UUID, order_number: str
    ) -> str:
        candidate = f"DEL-{order_number}"
        exists = db.execute(
            select(Delivery.id).where(
                Delivery.business_id == business_id,
                Delivery.delivery_reference == candidate,
            )
        ).scalar_one_or_none()
        if exists is None:
            return candidate
        return f"DEL-{order_number}-{uuid.uuid4().hex[:4].upper()}"
