"""Repository layer for tenant-scoped Retailer queries and financial aggregations."""

import math
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.order import Order
from app.models.payment import Payment
from app.models.retailer import Retailer
from app.schemas.retailer import BalanceStatusFilter, RetailerSortField, SortOrder

# Confirmed order statuses included in total_purchases and outstanding_balance
CONFIRMED_ORDER_STATUSES = ("confirmed", "approved", "scheduled", "dispatched", "delivered")


def _confirmed_orders_subquery(business_id: uuid.UUID):
    """Aggregate confirmed order totals and last order timestamp per retailer."""
    return (
        select(
            Order.retailer_id.label("retailer_id"),
            func.coalesce(func.sum(Order.total_amount), Decimal("0.00")).label("total_purchases"),
            func.count(Order.id).label("order_count"),
            func.max(Order.created_at).label("last_order_date"),
        )
        .where(
            Order.business_id == business_id,
            Order.status.in_(CONFIRMED_ORDER_STATUSES),
        )
        .group_by(Order.retailer_id)
        .subquery()
    )


def _payments_subquery(business_id: uuid.UUID):
    """Aggregate total payments received per retailer."""
    return (
        select(
            Payment.retailer_id.label("retailer_id"),
            func.coalesce(func.sum(Payment.amount), Decimal("0.00")).label("total_payments"),
        )
        .where(Payment.business_id == business_id)
        .group_by(Payment.retailer_id)
        .subquery()
    )


class RetailerRepository:
    """Encapsulates all SQLAlchemy queries for retailers and their order financials."""

    @staticmethod
    def list_retailers(
        db: Session,
        business_id: uuid.UUID,
        *,
        search: str | None = None,
        balance_status: BalanceStatusFilter = "all",
        sort_by: RetailerSortField = "shop_name",
        sort_order: SortOrder = "asc",
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[tuple[Retailer, Decimal, Decimal, Decimal, datetime | None]], int, tuple[int, int, Decimal, Decimal]]:
        orders_agg = _confirmed_orders_subquery(business_id)
        payments_agg = _payments_subquery(business_id)
        total_purchases_expr = func.coalesce(orders_agg.c.total_purchases, Decimal("0.00"))
        total_payments_expr = func.coalesce(payments_agg.c.total_payments, Decimal("0.00"))
        outstanding_expr = total_purchases_expr - total_payments_expr
        last_order_expr = orders_agg.c.last_order_date

        base_filters = [Retailer.business_id == business_id, Retailer.is_active.is_(True)]

        # Business-wide summary (unfiltered by search/pagination)
        summary_row = db.execute(
            select(
                func.count(Retailer.id).label("total_retailers"),
                func.count(
                    func.nullif(outstanding_expr > Decimal("0.00"), False)
                ).label("retailers_with_balance"),
                func.coalesce(func.sum(total_purchases_expr), Decimal("0.00")).label(
                    "total_purchases"
                ),
                func.coalesce(func.sum(outstanding_expr), Decimal("0.00")).label(
                    "total_outstanding"
                ),
            )
            .select_from(Retailer)
            .outerjoin(orders_agg, Retailer.id == orders_agg.c.retailer_id)
            .outerjoin(payments_agg, Retailer.id == payments_agg.c.retailer_id)
            .where(*base_filters)
        ).one()

        filters = list(base_filters)
        if search:
            pattern = f"%{search.strip()}%"
            filters.append(
                or_(
                    Retailer.shop_name.ilike(pattern),
                    Retailer.owner_name.ilike(pattern),
                    Retailer.phone_number.ilike(pattern),
                    Retailer.address.ilike(pattern),
                )
            )

        if balance_status == "with_balance":
            filters.append(outstanding_expr > Decimal("0.00"))
        elif balance_status == "settled":
            filters.append(outstanding_expr <= Decimal("0.00"))

        total = db.execute(
            select(func.count())
            .select_from(Retailer)
            .outerjoin(orders_agg, Retailer.id == orders_agg.c.retailer_id)
            .outerjoin(payments_agg, Retailer.id == payments_agg.c.retailer_id)
            .where(*filters)
        ).scalar_one()

        sort_map = {
            "shop_name": Retailer.shop_name,
            "owner_name": Retailer.owner_name,
            "total_purchases": total_purchases_expr,
            "outstanding_balance": outstanding_expr,
            "last_order_date": last_order_expr,
            "created_at": Retailer.created_at,
        }
        sort_col = sort_map[sort_by]
        order_expr = asc(sort_col) if sort_order == "asc" else desc(sort_col)

        offset = (page - 1) * page_size
        rows = db.execute(
            select(
                Retailer,
                total_purchases_expr.label("total_purchases"),
                total_payments_expr.label("total_payments"),
                outstanding_expr.label("outstanding_balance"),
                last_order_expr.label("last_order_date"),
            )
            .outerjoin(orders_agg, Retailer.id == orders_agg.c.retailer_id)
            .outerjoin(payments_agg, Retailer.id == payments_agg.c.retailer_id)
            .where(*filters)
            .order_by(order_expr, asc(Retailer.shop_name))
            .offset(offset)
            .limit(page_size)
        ).all()

        results: list[tuple[Retailer, Decimal, Decimal, Decimal, datetime | None]] = [
            (
                row[0],
                Decimal(str(row[1] or "0.00")).quantize(Decimal("0.01")),
                Decimal(str(row[2] or "0.00")).quantize(Decimal("0.01")),
                max(Decimal("0.00"), Decimal(str(row[3] or "0.00"))).quantize(Decimal("0.01")),
                row[4],
            )
            for row in rows
        ]

        summary_tuple = (
            int(summary_row.total_retailers or 0),
            int(summary_row.retailers_with_balance or 0),
            Decimal(str(summary_row.total_purchases or "0.00")).quantize(Decimal("0.01")),
            Decimal(str(summary_row.total_outstanding or "0.00")).quantize(Decimal("0.01")),
        )
        return results, int(total), summary_tuple

    @staticmethod
    def compute_total_pages(total: int, page_size: int) -> int:
        return max(1, math.ceil(total / page_size)) if total > 0 else 1

    @staticmethod
    def get_retailer_by_id(
        db: Session, business_id: uuid.UUID, retailer_id: uuid.UUID
    ) -> Retailer | None:
        return db.execute(
            select(Retailer).where(
                Retailer.id == retailer_id,
                Retailer.business_id == business_id,
                Retailer.is_active.is_(True),
            )
        ).scalar_one_or_none()

    @staticmethod
    def get_retailer_by_phone(
        db: Session,
        business_id: uuid.UUID,
        phone_number: str,
        *,
        exclude_retailer_id: uuid.UUID | None = None,
    ) -> Retailer | None:
        stmt = select(Retailer).where(
            Retailer.business_id == business_id,
            Retailer.phone_number == phone_number,
        )
        if exclude_retailer_id is not None:
            stmt = stmt.where(Retailer.id != exclude_retailer_id)
        return db.execute(stmt).scalar_one_or_none()

    @staticmethod
    def get_retailer_financials(
        db: Session, business_id: uuid.UUID, retailer_id: uuid.UUID
    ) -> tuple[Decimal, Decimal, Decimal, int, datetime | None]:
        """Compute confirmed total_purchases, payments_received, outstanding_balance, order_count, last_order_date."""
        row = db.execute(
            select(
                func.coalesce(func.sum(Order.total_amount), Decimal("0.00")).label("total_purchases"),
                func.count(Order.id).label("order_count"),
                func.max(Order.created_at).label("last_order_date"),
            ).where(
                Order.business_id == business_id,
                Order.retailer_id == retailer_id,
                Order.status.in_(CONFIRMED_ORDER_STATUSES),
            )
        ).one()

        paid_row = db.execute(
            select(
                func.coalesce(func.sum(Payment.amount), Decimal("0.00")).label("total_payments")
            ).where(
                Payment.business_id == business_id,
                Payment.retailer_id == retailer_id,
            )
        ).one()

        total_purchases = Decimal(str(row.total_purchases or "0.00")).quantize(Decimal("0.01"))
        payments_received = Decimal(str(paid_row.total_payments or "0.00")).quantize(
            Decimal("0.01")
        )
        outstanding = max(Decimal("0.00"), total_purchases - payments_received).quantize(
            Decimal("0.01")
        )
        return total_purchases, payments_received, outstanding, int(row.order_count or 0), row.last_order_date

    @staticmethod
    def has_payments(db: Session, business_id: uuid.UUID, retailer_id: uuid.UUID) -> bool:
        count = db.execute(
            select(func.count())
            .select_from(Payment)
            .where(Payment.business_id == business_id, Payment.retailer_id == retailer_id)
        ).scalar_one()
        return int(count) > 0

    @staticmethod
    def list_retailer_payments(
        db: Session, business_id: uuid.UUID, retailer_id: uuid.UUID, limit: int = 50
    ) -> list[Payment]:
        return list(
            db.execute(
                select(Payment)
                .options(joinedload(Payment.order))
                .where(Payment.business_id == business_id, Payment.retailer_id == retailer_id)
                .order_by(desc(Payment.payment_date), desc(Payment.created_at))
                .limit(limit)
            )
            .scalars()
            .unique()
            .all()
        )

    @staticmethod
    def list_unpaid_confirmed_orders(
        db: Session, business_id: uuid.UUID, retailer_id: uuid.UUID
    ) -> list[tuple[Order, Decimal, Decimal]]:
        """Return confirmed orders with remaining unpaid balance > 0."""
        paid_subq = (
            select(
                Payment.order_id.label("order_id"),
                func.coalesce(func.sum(Payment.amount), Decimal("0.00")).label("paid_amount"),
            )
            .where(
                Payment.business_id == business_id,
                Payment.retailer_id == retailer_id,
                Payment.order_id.is_not(None),
            )
            .group_by(Payment.order_id)
            .subquery()
        )
        paid_expr = func.coalesce(paid_subq.c.paid_amount, Decimal("0.00"))
        rows = db.execute(
            select(Order, paid_expr.label("paid_amount"))
            .outerjoin(paid_subq, Order.id == paid_subq.c.order_id)
            .where(
                Order.business_id == business_id,
                Order.retailer_id == retailer_id,
                Order.status.in_(CONFIRMED_ORDER_STATUSES),
                (Order.total_amount - paid_expr) > Decimal("0.00"),
            )
            .order_by(asc(Order.created_at))
        ).all()

        results: list[tuple[Order, Decimal, Decimal]] = []
        for order, paid_raw in rows:
            total = Decimal(str(order.total_amount)).quantize(Decimal("0.01"))
            paid = Decimal(str(paid_raw or "0.00")).quantize(Decimal("0.01"))
            remaining = max(Decimal("0.00"), total - paid).quantize(Decimal("0.01"))
            results.append((order, paid, remaining))
        return results

    @staticmethod
    def has_orders(db: Session, business_id: uuid.UUID, retailer_id: uuid.UUID) -> bool:
        count = db.execute(
            select(func.count())
            .select_from(Order)
            .where(Order.business_id == business_id, Order.retailer_id == retailer_id)
        ).scalar_one()
        return int(count) > 0

    @staticmethod
    def list_retailer_orders(
        db: Session, business_id: uuid.UUID, retailer_id: uuid.UUID, limit: int = 50
    ) -> list[Order]:
        return list(
            db.execute(
                select(Order)
                .where(Order.business_id == business_id, Order.retailer_id == retailer_id)
                .order_by(desc(Order.created_at))
                .limit(limit)
            )
            .scalars()
            .all()
        )
