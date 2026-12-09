"""Repository layer for tenant-scoped Payment queries and balance locking."""

from datetime import date
from decimal import Decimal
import math
import uuid

from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.order import Order
from app.models.payment import Payment
from app.models.retailer import Retailer
from app.repositories.retailer_repository import CONFIRMED_ORDER_STATUSES
from app.schemas.payment import PaymentMethod, PaymentSortField, SortOrder

SORT_COLUMN_MAP = {
    "payment_date": Payment.payment_date,
    "amount": Payment.amount,
    "created_at": Payment.created_at,
}


class PaymentRepository:
    """Encapsulates SQLAlchemy queries for payments and locked balance checks."""

    @staticmethod
    def list_payments(
        db: Session,
        business_id: uuid.UUID,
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
    ) -> tuple[list[Payment], int, tuple[Decimal, Decimal, Decimal, int]]:
        today = date.today()
        total_collected_val = db.execute(
            select(func.coalesce(func.sum(Payment.amount), Decimal("0.00"))).where(
                Payment.business_id == business_id
            )
        ).scalar_one()
        collected_today_val = db.execute(
            select(func.coalesce(func.sum(Payment.amount), Decimal("0.00"))).where(
                Payment.business_id == business_id,
                Payment.payment_date == today,
            )
        ).scalar_one()
        payment_count_val = db.execute(
            select(func.count(Payment.id)).where(Payment.business_id == business_id)
        ).scalar_one()
        confirmed_orders_total = db.execute(
            select(func.coalesce(func.sum(Order.total_amount), Decimal("0.00"))).where(
                Order.business_id == business_id,
                Order.status.in_(CONFIRMED_ORDER_STATUSES),
            )
        ).scalar_one()

        total_collected = Decimal(str(total_collected_val or "0.00")).quantize(Decimal("0.01"))
        collected_today = Decimal(str(collected_today_val or "0.00")).quantize(Decimal("0.01"))
        total_confirmed = Decimal(str(confirmed_orders_total or "0.00")).quantize(Decimal("0.01"))
        total_outstanding = max(Decimal("0.00"), total_confirmed - total_collected).quantize(
            Decimal("0.01")
        )

        filters = [Payment.business_id == business_id]
        needs_joins = False
        if search:
            needs_joins = True
            pattern = f"%{search.strip()}%"
            filters.append(
                or_(
                    Retailer.shop_name.ilike(pattern),
                    Order.order_number.ilike(pattern),
                    Payment.reference_id.ilike(pattern),
                )
            )
        if payment_method:
            filters.append(Payment.payment_method == payment_method)
        if retailer_id:
            filters.append(Payment.retailer_id == retailer_id)
        if date_from:
            filters.append(Payment.payment_date >= date_from)
        if date_to:
            filters.append(Payment.payment_date <= date_to)

        count_stmt = select(func.count(Payment.id)).select_from(Payment)
        if needs_joins:
            count_stmt = count_stmt.join(Retailer, Payment.retailer_id == Retailer.id).outerjoin(
                Order, Payment.order_id == Order.id
            )
        total = db.execute(count_stmt.where(*filters)).scalar_one()

        sort_col = SORT_COLUMN_MAP[sort_by]
        order_expr = asc(sort_col) if sort_order == "asc" else desc(sort_col)
        offset = (page - 1) * page_size

        stmt = select(Payment).options(
            joinedload(Payment.retailer),
            joinedload(Payment.order),
        )
        if needs_joins:
            stmt = stmt.join(Retailer, Payment.retailer_id == Retailer.id).outerjoin(
                Order, Payment.order_id == Order.id
            )

        items = list(
            db.execute(
                stmt.where(*filters)
                .order_by(order_expr, desc(Payment.created_at))
                .offset(offset)
                .limit(page_size)
            )
            .scalars()
            .unique()
            .all()
        )

        return (
            items,
            int(total),
            (total_collected, total_outstanding, collected_today, int(payment_count_val or 0)),
        )

    @staticmethod
    def compute_total_pages(total: int, page_size: int) -> int:
        return max(1, math.ceil(total / page_size)) if total > 0 else 1

    @staticmethod
    def get_retailer_locked(
        db: Session, business_id: uuid.UUID, retailer_id: uuid.UUID
    ) -> Retailer | None:
        return db.execute(
            select(Retailer)
            .where(
                Retailer.id == retailer_id,
                Retailer.business_id == business_id,
                Retailer.is_active.is_(True),
            )
            .with_for_update()
        ).scalar_one_or_none()

    @staticmethod
    def get_order_locked(
        db: Session, business_id: uuid.UUID, order_id: uuid.UUID
    ) -> Order | None:
        return db.execute(
            select(Order)
            .where(Order.id == order_id, Order.business_id == business_id)
            .with_for_update()
        ).scalar_one_or_none()

    @staticmethod
    def get_order_paid_total(
        db: Session, business_id: uuid.UUID, order_id: uuid.UUID
    ) -> Decimal:
        val = db.execute(
            select(func.coalesce(func.sum(Payment.amount), Decimal("0.00"))).where(
                Payment.business_id == business_id,
                Payment.order_id == order_id,
            )
        ).scalar_one()
        return Decimal(str(val or "0.00")).quantize(Decimal("0.01"))

    @staticmethod
    def get_retailer_confirmed_total(
        db: Session, business_id: uuid.UUID, retailer_id: uuid.UUID
    ) -> Decimal:
        val = db.execute(
            select(func.coalesce(func.sum(Order.total_amount), Decimal("0.00"))).where(
                Order.business_id == business_id,
                Order.retailer_id == retailer_id,
                Order.status.in_(CONFIRMED_ORDER_STATUSES),
            )
        ).scalar_one()
        return Decimal(str(val or "0.00")).quantize(Decimal("0.01"))

    @staticmethod
    def get_retailer_paid_total(
        db: Session, business_id: uuid.UUID, retailer_id: uuid.UUID
    ) -> Decimal:
        val = db.execute(
            select(func.coalesce(func.sum(Payment.amount), Decimal("0.00"))).where(
                Payment.business_id == business_id,
                Payment.retailer_id == retailer_id,
            )
        ).scalar_one()
        return Decimal(str(val or "0.00")).quantize(Decimal("0.01"))

    @staticmethod
    def get_by_reference_id(
        db: Session, business_id: uuid.UUID, reference_id: str
    ) -> Payment | None:
        return db.execute(
            select(Payment).where(
                Payment.business_id == business_id,
                Payment.reference_id == reference_id,
            )
        ).scalar_one_or_none()
