"""SQL-aggregated analytics queries scoped strictly by business_id."""

from datetime import UTC, date, datetime, time
from decimal import Decimal
import math
import uuid

from sqlalchemy import case, desc, func, select
from sqlalchemy.orm import Session

from app.models.delivery import Delivery
from app.models.order import Order, OrderItem
from app.models.payment import Payment
from app.models.product import Product
from app.models.retailer import Retailer
from app.repositories.retailer_repository import CONFIRMED_ORDER_STATUSES


def _dt_bounds(date_from: date, date_to: date) -> tuple[datetime, datetime]:
    return (
        datetime.combine(date_from, time.min, tzinfo=UTC),
        datetime.combine(date_to, time.max, tzinfo=UTC),
    )


def _parse_date_bucket(raw_bucket: object) -> date:
    if isinstance(raw_bucket, date) and not isinstance(raw_bucket, datetime):
        return raw_bucket
    if isinstance(raw_bucket, datetime):
        return raw_bucket.date()
    return date.fromisoformat(str(raw_bucket)[:10])


class AnalyticsRepository:
    """Performs SQL-level aggregations across orders, products, retailers, payments, and deliveries."""

    @staticmethod
    def get_confirmed_sales_totals(
        db: Session, business_id: uuid.UUID, date_from: date, date_to: date
    ) -> tuple[Decimal, int]:
        start_dt, end_dt = _dt_bounds(date_from, date_to)
        row = db.execute(
            select(
                func.coalesce(func.sum(Order.total_amount), Decimal("0.00")).label("revenue"),
                func.count(Order.id).label("order_count"),
            ).where(
                Order.business_id == business_id,
                Order.status.in_(CONFIRMED_ORDER_STATUSES),
                Order.created_at >= start_dt,
                Order.created_at <= end_dt,
            )
        ).one()
        return (
            Decimal(str(row.revenue or "0.00")).quantize(Decimal("0.01")),
            int(row.order_count or 0),
        )

    @staticmethod
    def get_all_time_outstanding_dues(db: Session, business_id: uuid.UUID) -> Decimal:
        confirmed = db.execute(
            select(func.coalesce(func.sum(Order.total_amount), Decimal("0.00"))).where(
                Order.business_id == business_id,
                Order.status.in_(CONFIRMED_ORDER_STATUSES),
            )
        ).scalar_one()
        paid = db.execute(
            select(func.coalesce(func.sum(Payment.amount), Decimal("0.00"))).where(
                Payment.business_id == business_id
            )
        ).scalar_one()
        total_confirmed = Decimal(str(confirmed or "0.00")).quantize(Decimal("0.01"))
        total_paid = Decimal(str(paid or "0.00")).quantize(Decimal("0.01"))
        return max(Decimal("0.00"), total_confirmed - total_paid).quantize(Decimal("0.01"))

    @staticmethod
    def get_daily_sales_buckets(
        db: Session, business_id: uuid.UUID, date_from: date, date_to: date
    ) -> list[tuple[date, Decimal, int]]:
        start_dt, end_dt = _dt_bounds(date_from, date_to)
        day_expr = func.date(Order.created_at)
        rows = db.execute(
            select(
                day_expr.label("day"),
                func.coalesce(func.sum(Order.total_amount), Decimal("0.00")).label("revenue"),
                func.count(Order.id).label("order_count"),
            )
            .where(
                Order.business_id == business_id,
                Order.status.in_(CONFIRMED_ORDER_STATUSES),
                Order.created_at >= start_dt,
                Order.created_at <= end_dt,
            )
            .group_by(day_expr)
            .order_by(day_expr)
        ).all()
        return [
            (
                _parse_date_bucket(r.day),
                Decimal(str(r.revenue or "0.00")).quantize(Decimal("0.01")),
                int(r.order_count or 0),
            )
            for r in rows
        ]

    @staticmethod
    def get_product_stock_health(
        db: Session, business_id: uuid.UUID
    ) -> tuple[int, int, int]:
        row = db.execute(
            select(
                func.count(Product.id).label("active_count"),
                func.coalesce(
                    func.sum(
                        case(
                            (
                                (Product.stock_quantity > 0)
                                & (Product.stock_quantity <= Product.minimum_stock_level),
                                1,
                            ),
                            else_=0,
                        )
                    ),
                    0,
                ).label("low_stock"),
                func.coalesce(
                    func.sum(case((Product.stock_quantity <= 0, 1), else_=0)), 0
                ).label("out_of_stock"),
            ).where(Product.business_id == business_id, Product.is_active.is_(True))
        ).one()
        return (
            int(row.active_count or 0),
            int(row.low_stock or 0),
            int(row.out_of_stock or 0),
        )

    @staticmethod
    def get_product_sales_breakdown(
        db: Session,
        business_id: uuid.UUID,
        date_from: date,
        date_to: date,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[
        list[tuple[uuid.UUID, str, str, int, Decimal, int]],
        int,
        list[tuple[uuid.UUID, str, str, int, Decimal, int]],
        list[tuple[uuid.UUID, str, str, int, Decimal, int]],
    ]:
        start_dt, end_dt = _dt_bounds(date_from, date_to)
        base_stmt = (
            select(
                OrderItem.product_id.label("product_id"),
                func.max(OrderItem.product_name_snapshot).label("product_name"),
                func.max(OrderItem.sku_snapshot).label("sku"),
                func.coalesce(func.sum(OrderItem.quantity), 0).label("quantity_sold"),
                func.coalesce(func.sum(OrderItem.line_total), Decimal("0.00")).label(
                    "sales_revenue"
                ),
                func.count(func.distinct(OrderItem.order_id)).label("order_count"),
            )
            .join(Order, OrderItem.order_id == Order.id)
            .where(
                OrderItem.business_id == business_id,
                Order.business_id == business_id,
                Order.status.in_(CONFIRMED_ORDER_STATUSES),
                Order.created_at >= start_dt,
                Order.created_at <= end_dt,
            )
            .group_by(OrderItem.product_id)
        )

        subq = base_stmt.subquery()
        total = int(db.execute(select(func.count()).select_from(subq)).scalar_one() or 0)

        top_qty = db.execute(
            select(subq).order_by(desc(subq.c.quantity_sold), desc(subq.c.sales_revenue)).limit(5)
        ).all()
        top_rev = db.execute(
            select(subq).order_by(desc(subq.c.sales_revenue), desc(subq.c.quantity_sold)).limit(5)
        ).all()

        offset = (page - 1) * page_size
        paged = db.execute(
            select(subq)
            .order_by(desc(subq.c.sales_revenue), desc(subq.c.quantity_sold))
            .offset(offset)
            .limit(page_size)
        ).all()

        def _map(rows):
            return [
                (
                    r.product_id,
                    str(r.product_name),
                    str(r.sku),
                    int(r.quantity_sold or 0),
                    Decimal(str(r.sales_revenue or "0.00")).quantize(Decimal("0.01")),
                    int(r.order_count or 0),
                )
                for r in rows
            ]

        return _map(paged), total, _map(top_qty), _map(top_rev)

    @staticmethod
    def get_retailer_analytics(
        db: Session,
        business_id: uuid.UUID,
        date_from: date,
        date_to: date,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[
        list[tuple[uuid.UUID, str, str | None, Decimal, int, Decimal, Decimal, datetime | None]],
        int,
        list[tuple[uuid.UUID, str, str | None, Decimal, int, Decimal, Decimal, datetime | None]],
    ]:
        start_dt, end_dt = _dt_bounds(date_from, date_to)

        period_orders = (
            select(
                Order.retailer_id.label("retailer_id"),
                func.coalesce(func.sum(Order.total_amount), Decimal("0.00")).label(
                    "period_purchases"
                ),
                func.count(Order.id).label("period_orders"),
            )
            .where(
                Order.business_id == business_id,
                Order.status.in_(CONFIRMED_ORDER_STATUSES),
                Order.created_at >= start_dt,
                Order.created_at <= end_dt,
            )
            .group_by(Order.retailer_id)
            .subquery()
        )

        all_orders = (
            select(
                Order.retailer_id.label("retailer_id"),
                func.coalesce(func.sum(Order.total_amount), Decimal("0.00")).label(
                    "all_purchases"
                ),
                func.max(Order.created_at).label("last_order_date"),
            )
            .where(
                Order.business_id == business_id,
                Order.status.in_(CONFIRMED_ORDER_STATUSES),
            )
            .group_by(Order.retailer_id)
            .subquery()
        )

        all_payments = (
            select(
                Payment.retailer_id.label("retailer_id"),
                func.coalesce(func.sum(Payment.amount), Decimal("0.00")).label("all_payments"),
            )
            .where(Payment.business_id == business_id)
            .group_by(Payment.retailer_id)
            .subquery()
        )

        total = int(
            db.execute(
                select(func.count(Retailer.id)).where(
                    Retailer.business_id == business_id, Retailer.is_active.is_(True)
                )
            ).scalar_one()
            or 0
        )

        period_purch_col = func.coalesce(period_orders.c.period_purchases, Decimal("0.00"))
        period_cnt_col = func.coalesce(period_orders.c.period_orders, 0)
        all_purch_col = func.coalesce(all_orders.c.all_purchases, Decimal("0.00"))
        all_pay_col = func.coalesce(all_payments.c.all_payments, Decimal("0.00"))

        base_query = (
            select(
                Retailer.id.label("retailer_id"),
                Retailer.shop_name.label("shop_name"),
                Retailer.owner_name.label("owner_name"),
                period_purch_col.label("period_purchases"),
                period_cnt_col.label("period_orders"),
                all_purch_col.label("all_purchases"),
                all_pay_col.label("all_payments"),
                all_orders.c.last_order_date.label("last_order_date"),
            )
            .outerjoin(period_orders, Retailer.id == period_orders.c.retailer_id)
            .outerjoin(all_orders, Retailer.id == all_orders.c.retailer_id)
            .outerjoin(all_payments, Retailer.id == all_payments.c.retailer_id)
            .where(Retailer.business_id == business_id, Retailer.is_active.is_(True))
        )

        top_rows = db.execute(
            base_query.order_by(desc(period_purch_col), desc(all_purch_col)).limit(5)
        ).all()

        offset = (page - 1) * page_size
        paged_rows = db.execute(
            base_query.order_by(desc(period_purch_col), desc(all_purch_col))
            .offset(offset)
            .limit(page_size)
        ).all()

        def _map(rows):
            return [
                (
                    r.retailer_id,
                    str(r.shop_name),
                    r.owner_name,
                    Decimal(str(r.period_purchases or "0.00")).quantize(Decimal("0.01")),
                    int(r.period_orders or 0),
                    Decimal(str(r.all_purchases or "0.00")).quantize(Decimal("0.01")),
                    Decimal(str(r.all_payments or "0.00")).quantize(Decimal("0.01")),
                    r.last_order_date,
                )
                for r in rows
            ]

        return _map(paged_rows), total, _map(top_rows)

    @staticmethod
    def get_payment_analytics(
        db: Session, business_id: uuid.UUID, date_from: date, date_to: date
    ) -> tuple[
        Decimal,
        int,
        dict[str, tuple[Decimal, int]],
        list[tuple[date, Decimal, int]],
    ]:
        totals_row = db.execute(
            select(
                func.coalesce(func.sum(Payment.amount), Decimal("0.00")).label("total"),
                func.count(Payment.id).label("cnt"),
            ).where(
                Payment.business_id == business_id,
                Payment.payment_date >= date_from,
                Payment.payment_date <= date_to,
            )
        ).one()

        method_rows = db.execute(
            select(
                Payment.payment_method.label("method"),
                func.coalesce(func.sum(Payment.amount), Decimal("0.00")).label("amount"),
                func.count(Payment.id).label("cnt"),
            )
            .where(
                Payment.business_id == business_id,
                Payment.payment_date >= date_from,
                Payment.payment_date <= date_to,
            )
            .group_by(Payment.payment_method)
        ).all()

        trend_rows = db.execute(
            select(
                Payment.payment_date.label("day"),
                func.coalesce(func.sum(Payment.amount), Decimal("0.00")).label("amount"),
                func.count(Payment.id).label("cnt"),
            )
            .where(
                Payment.business_id == business_id,
                Payment.payment_date >= date_from,
                Payment.payment_date <= date_to,
            )
            .group_by(Payment.payment_date)
            .order_by(Payment.payment_date)
        ).all()

        by_method = {
            str(r.method): (
                Decimal(str(r.amount or "0.00")).quantize(Decimal("0.01")),
                int(r.cnt or 0),
            )
            for r in method_rows
        }
        trend = [
            (
                _parse_date_bucket(r.day),
                Decimal(str(r.amount or "0.00")).quantize(Decimal("0.01")),
                int(r.cnt or 0),
            )
            for r in trend_rows
        ]
        return (
            Decimal(str(totals_row.total or "0.00")).quantize(Decimal("0.01")),
            int(totals_row.cnt or 0),
            by_method,
            trend,
        )

    @staticmethod
    def get_delivery_analytics(
        db: Session, business_id: uuid.UUID, date_from: date, date_to: date
    ) -> dict[str, int]:
        effective_date = func.coalesce(Delivery.scheduled_date, func.date(Delivery.created_at))
        rows = db.execute(
            select(
                Delivery.status.label("status"),
                func.count(Delivery.id).label("cnt"),
            )
            .where(
                Delivery.business_id == business_id,
                effective_date >= date_from,
                effective_date <= date_to,
            )
            .group_by(Delivery.status)
        ).all()
        return {str(r.status): int(r.cnt or 0) for r in rows}

    @staticmethod
    def compute_total_pages(total: int, page_size: int) -> int:
        return max(1, math.ceil(total / page_size)) if total > 0 else 1
