"""Service layer for date-range resolution and tenant-scoped business analytics."""

from collections import OrderedDict
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.exceptions import BusinessValidationError
from app.models.business_user import BusinessUser
from app.repositories.analytics_repository import AnalyticsRepository
from app.schemas.analytics import (
    AnalyticsOverviewResponse,
    DatePreset,
    DeliveryAnalyticsResponse,
    DeliveryStatusBreakdown,
    PaymentAnalyticsResponse,
    PaymentMethodBreakdown,
    PaymentTrendPoint,
    ProductAnalyticsResponse,
    ProductSalesItem,
    RetailerAnalyticsItem,
    RetailerAnalyticsResponse,
    SalesAnalyticsResponse,
    SalesGranularity,
    SalesSeriesPoint,
)


def resolve_date_range(
    preset: DatePreset,
    date_from: date | None,
    date_to: date | None,
) -> tuple[date, date]:
    """Resolve preset or custom date bounds with validation."""
    today = datetime.now(UTC).date()
    if preset == "today":
        return today, today
    if preset == "7d":
        return today - timedelta(days=6), today
    if preset == "30d":
        return today - timedelta(days=29), today
    if preset == "this_month":
        return today.replace(day=1), today

    # Custom range
    resolved_to = date_to or today
    resolved_from = date_from or (resolved_to - timedelta(days=29))
    if resolved_from > resolved_to:
        raise BusinessValidationError("Start date cannot be after end date.")
    return resolved_from, resolved_to


def _previous_period_bounds(date_from: date, date_to: date) -> tuple[date, date]:
    span_days = (date_to - date_from).days + 1
    prev_to = date_from - timedelta(days=1)
    prev_from = prev_to - timedelta(days=span_days - 1)
    return prev_from, prev_to


def _pct_change(current: Decimal | int, previous: Decimal | int) -> float | None:
    prev_num = float(previous)
    if prev_num == 0:
        return None
    curr_num = float(current)
    return round(((curr_num - prev_num) / prev_num) * 100.0, 1)


def _bucket_sales(
    daily_rows: list[tuple[date, Decimal, int]],
    granularity: SalesGranularity,
) -> list[SalesSeriesPoint]:
    buckets: OrderedDict[str, tuple[str, Decimal, int]] = OrderedDict()

    for day, revenue, count in daily_rows:
        if granularity == "daily":
            key = day.isoformat()
            label = day.strftime("%d %b")
        elif granularity == "weekly":
            week_start = day - timedelta(days=day.weekday())
            key = week_start.isoformat()
            label = f"Wk {week_start.strftime('%d %b')}"
        else:
            key = day.strftime("%Y-%m")
            label = day.strftime("%b %Y")

        if key in buckets:
            lbl, prev_rev, prev_cnt = buckets[key]
            buckets[key] = (lbl, (prev_rev + revenue).quantize(Decimal("0.01")), prev_cnt + count)
        else:
            buckets[key] = (label, revenue, count)

    return [
        SalesSeriesPoint(period=k, label=lbl, revenue=rev, order_count=cnt)
        for k, (lbl, rev, cnt) in buckets.items()
    ]


class AnalyticsService:
    """Computes real-time business analytics strictly from transactional database tables."""

    @staticmethod
    def get_overview(
        db: Session,
        actor: BusinessUser,
        *,
        preset: DatePreset = "30d",
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> AnalyticsOverviewResponse:
        start, end = resolve_date_range(preset, date_from, date_to)
        prev_start, prev_end = _previous_period_bounds(start, end)

        revenue, orders_count = AnalyticsRepository.get_confirmed_sales_totals(
            db, actor.business_id, start, end
        )
        prev_revenue, prev_orders = AnalyticsRepository.get_confirmed_sales_totals(
            db, actor.business_id, prev_start, prev_end
        )

        aov = (
            (revenue / orders_count).quantize(Decimal("0.01"))
            if orders_count > 0
            else Decimal("0.00")
        )
        payments_collected, _, _, _ = AnalyticsRepository.get_payment_analytics(
            db, actor.business_id, start, end
        )
        outstanding_dues = AnalyticsRepository.get_all_time_outstanding_dues(
            db, actor.business_id
        )

        return AnalyticsOverviewResponse(
            date_from=start,
            date_to=end,
            total_sales_revenue=revenue,
            confirmed_orders_count=orders_count,
            average_order_value=aov,
            payments_collected=payments_collected,
            outstanding_dues=outstanding_dues,
            previous_period_revenue=prev_revenue,
            previous_period_orders=prev_orders,
            revenue_change_pct=_pct_change(revenue, prev_revenue),
            orders_change_pct=_pct_change(orders_count, prev_orders),
            date_basis_notes={
                "sales": "Confirmed orders (confirmed/approved/scheduled/dispatched/delivered) by order created date.",
                "payments": "Recorded payments by payment_date.",
                "dues": "All-time confirmed order value minus all-time recorded payments.",
                "deliveries": "Deliveries by scheduled_date (or created date if unscheduled).",
            },
        )

    @staticmethod
    def get_sales(
        db: Session,
        actor: BusinessUser,
        *,
        preset: DatePreset = "30d",
        date_from: date | None = None,
        date_to: date | None = None,
        granularity: SalesGranularity = "daily",
    ) -> SalesAnalyticsResponse:
        start, end = resolve_date_range(preset, date_from, date_to)
        prev_start, prev_end = _previous_period_bounds(start, end)

        daily_rows = AnalyticsRepository.get_daily_sales_buckets(
            db, actor.business_id, start, end
        )
        series = _bucket_sales(daily_rows, granularity)
        total_revenue = sum((p.revenue for p in series), Decimal("0.00")).quantize(
            Decimal("0.01")
        )
        total_orders = sum(p.order_count for p in series)
        prev_revenue, prev_orders = AnalyticsRepository.get_confirmed_sales_totals(
            db, actor.business_id, prev_start, prev_end
        )

        return SalesAnalyticsResponse(
            date_from=start,
            date_to=end,
            granularity=granularity,
            total_revenue=total_revenue,
            total_orders=total_orders,
            previous_period_revenue=prev_revenue,
            previous_period_orders=prev_orders,
            revenue_change_pct=_pct_change(total_revenue, prev_revenue),
            series=series,
        )

    @staticmethod
    def get_products(
        db: Session,
        actor: BusinessUser,
        *,
        preset: DatePreset = "30d",
        date_from: date | None = None,
        date_to: date | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> ProductAnalyticsResponse:
        start, end = resolve_date_range(preset, date_from, date_to)
        active_cnt, low_cnt, out_cnt = AnalyticsRepository.get_product_stock_health(
            db, actor.business_id
        )
        paged, total, top_qty, top_rev = AnalyticsRepository.get_product_sales_breakdown(
            db, actor.business_id, start, end, page=page, page_size=page_size
        )

        def _to_items(rows) -> list[ProductSalesItem]:
            return [
                ProductSalesItem(
                    product_id=pid,
                    product_name=name,
                    sku=sku,
                    quantity_sold=qty,
                    sales_revenue=rev,
                    order_count=cnt,
                )
                for pid, name, sku, qty, rev, cnt in rows
            ]

        return ProductAnalyticsResponse(
            date_from=start,
            date_to=end,
            active_products_count=active_cnt,
            low_stock_count=low_cnt,
            out_of_stock_count=out_cnt,
            top_by_quantity=_to_items(top_qty),
            top_by_revenue=_to_items(top_rev),
            items=_to_items(paged),
            total=total,
            page=page,
            page_size=page_size,
            total_pages=AnalyticsRepository.compute_total_pages(total, page_size),
        )

    @staticmethod
    def get_retailers(
        db: Session,
        actor: BusinessUser,
        *,
        preset: DatePreset = "30d",
        date_from: date | None = None,
        date_to: date | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> RetailerAnalyticsResponse:
        start, end = resolve_date_range(preset, date_from, date_to)
        paged, total, top_rows = AnalyticsRepository.get_retailer_analytics(
            db, actor.business_id, start, end, page=page, page_size=page_size
        )

        def _to_items(rows) -> list[RetailerAnalyticsItem]:
            return [
                RetailerAnalyticsItem(
                    retailer_id=rid,
                    shop_name=shop_name,
                    owner_name=owner_name,
                    period_purchases=period_purch,
                    period_order_count=period_cnt,
                    all_time_purchases=all_purch,
                    all_time_payments=all_pay,
                    outstanding_dues=max(Decimal("0.00"), all_purch - all_pay).quantize(
                        Decimal("0.01")
                    ),
                    last_order_date=last_order,
                )
                for rid, shop_name, owner_name, period_purch, period_cnt, all_purch, all_pay, last_order in rows
            ]

        return RetailerAnalyticsResponse(
            date_from=start,
            date_to=end,
            top_by_purchases=_to_items(top_rows),
            items=_to_items(paged),
            total=total,
            page=page,
            page_size=page_size,
            total_pages=AnalyticsRepository.compute_total_pages(total, page_size),
        )

    @staticmethod
    def get_payments(
        db: Session,
        actor: BusinessUser,
        *,
        preset: DatePreset = "30d",
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> PaymentAnalyticsResponse:
        start, end = resolve_date_range(preset, date_from, date_to)
        total_collected, count, by_method_map, trend_rows = (
            AnalyticsRepository.get_payment_analytics(db, actor.business_id, start, end)
        )

        method_labels = [
            ("cash", "Cash"),
            ("upi", "UPI"),
            ("bank_transfer", "Bank Transfer"),
        ]
        by_method = [
            PaymentMethodBreakdown(
                method=m,  # type: ignore[arg-type]
                label=label,
                amount=by_method_map.get(m, (Decimal("0.00"), 0))[0],
                count=by_method_map.get(m, (Decimal("0.00"), 0))[1],
            )
            for m, label in method_labels
        ]
        trend = [
            PaymentTrendPoint(
                period=day.isoformat(),
                label=day.strftime("%d %b"),
                amount=amount,
                count=cnt,
            )
            for day, amount, cnt in trend_rows
        ]

        return PaymentAnalyticsResponse(
            date_from=start,
            date_to=end,
            total_collected=total_collected,
            collection_count=count,
            by_method=by_method,
            trend=trend,
        )

    @staticmethod
    def get_deliveries(
        db: Session,
        actor: BusinessUser,
        *,
        preset: DatePreset = "30d",
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> DeliveryAnalyticsResponse:
        start, end = resolve_date_range(preset, date_from, date_to)
        counts = AnalyticsRepository.get_delivery_analytics(
            db, actor.business_id, start, end
        )

        scheduled = counts.get("scheduled", 0)
        dispatched = counts.get("dispatched", 0)
        delivered = counts.get("delivered", 0)
        failed = counts.get("failed", 0)
        total = scheduled + dispatched + delivered + failed

        completed_attempts = delivered + failed
        success_rate = (
            round((delivered / completed_attempts) * 100.0, 1)
            if completed_attempts > 0
            else 0.0
        )

        return DeliveryAnalyticsResponse(
            date_from=start,
            date_to=end,
            total_deliveries=total,
            scheduled_count=scheduled,
            dispatched_count=dispatched,
            delivered_count=delivered,
            failed_count=failed,
            success_rate=success_rate,
            status_breakdown=[
                DeliveryStatusBreakdown(status="scheduled", label="Scheduled", count=scheduled),
                DeliveryStatusBreakdown(status="dispatched", label="Dispatched", count=dispatched),
                DeliveryStatusBreakdown(status="delivered", label="Delivered", count=delivered),
                DeliveryStatusBreakdown(status="failed", label="Failed", count=failed),
            ],
        )
