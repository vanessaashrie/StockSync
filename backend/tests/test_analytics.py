"""Integration tests for tenant-scoped Analytics & Reports endpoints."""

import asyncio
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from app.main import app
from app.models import Delivery, Order, OrderItem, Payment, Product
from tests.test_health import create_sqlite_test_session_factory
from tests.test_inventory import _make_token, _request, _seed_two_businesses, _with_test_overrides
from tests.test_orders import _seed_catalog_and_retailers


def test_analytics_empty_dataset_and_zero_denominators() -> None:
    """Empty datasets return zeroed totals, 0.00 AOV, and 0.0 delivery success rate."""
    session_factory = create_sqlite_test_session_factory()
    user_a, _ = _seed_two_businesses(session_factory)
    token_a = _make_token(user_a.auth_user_id)
    _with_test_overrides(session_factory)

    try:
        ov = asyncio.run(_request("GET", "/api/v1/analytics/overview?preset=30d", token=token_a))
        assert ov.status_code == 200
        assert ov.json()["total_sales_revenue"] == "0.00"
        assert ov.json()["confirmed_orders_count"] == 0
        assert ov.json()["average_order_value"] == "0.00"
        assert ov.json()["payments_collected"] == "0.00"
        assert ov.json()["outstanding_dues"] == "0.00"
        assert ov.json()["revenue_change_pct"] is None

        dl = asyncio.run(_request("GET", "/api/v1/analytics/deliveries?preset=30d", token=token_a))
        assert dl.status_code == 200
        assert dl.json()["total_deliveries"] == 0
        assert dl.json()["success_rate"] == 0.0

        # Invalid custom range -> 422
        bad_range = asyncio.run(
            _request(
                "GET",
                "/api/v1/analytics/overview?preset=custom&date_from=2026-12-10&date_to=2026-12-01",
                token=token_a,
            )
        )
        assert bad_range.status_code == 422
    finally:
        app.dependency_overrides.clear()


def test_analytics_calculations_date_filters_and_isolation() -> None:
    """Verifies confirmed-only revenue, payments vs sales, rankings, delivery rate, and isolation."""
    session_factory = create_sqlite_test_session_factory()
    user_a, user_b = _seed_two_businesses(session_factory)
    ids = _seed_catalog_and_retailers(
        session_factory, user_a.business_id, user_b.business_id
    )
    token_a = _make_token(user_a.auth_user_id)
    token_b = _make_token(user_b.auth_user_id)

    today = date.today()
    yesterday = today - timedelta(days=1)
    old_day = today - timedelta(days=45)

    with session_factory() as db:
        # Low stock & out of stock setup for Business A
        p2 = db.get(Product, ids["prod_a2"])
        assert p2 is not None
        p2.stock_quantity = 2  # <= minimum_stock_level (3) -> low_stock

        # Confirmed Order 1 (today): 2 * 1850.25 = 3700.50
        o1 = Order(
            business_id=user_a.business_id,
            retailer_id=ids["ret_a1"],
            order_number="ORD-AN-1",
            status="confirmed",
            source="dashboard",
            subtotal_amount=Decimal("3700.50"),
            total_amount=Decimal("3700.50"),
            created_at=datetime.combine(today, datetime.min.time(), tzinfo=UTC),
        )
        # Confirmed Order 2 (yesterday): 1 * 2150.50 = 2150.50
        o2 = Order(
            business_id=user_a.business_id,
            retailer_id=ids["ret_a2"],
            order_number="ORD-AN-2",
            status="delivered",
            source="whatsapp",
            subtotal_amount=Decimal("2150.50"),
            total_amount=Decimal("2150.50"),
            created_at=datetime.combine(yesterday, datetime.min.time(), tzinfo=UTC),
        )
        # Excluded pending_approval, rejected, cancelled + out-of-range old confirmed order
        o_pending = Order(
            business_id=user_a.business_id,
            retailer_id=ids["ret_a1"],
            order_number="ORD-AN-PEND",
            status="pending_approval",
            source="dashboard",
            subtotal_amount=Decimal("9000.00"),
            total_amount=Decimal("9000.00"),
        )
        o_rejected = Order(
            business_id=user_a.business_id,
            retailer_id=ids["ret_a1"],
            order_number="ORD-AN-REJ",
            status="rejected",
            source="dashboard",
            subtotal_amount=Decimal("8000.00"),
            total_amount=Decimal("8000.00"),
        )
        o_old = Order(
            business_id=user_a.business_id,
            retailer_id=ids["ret_a1"],
            order_number="ORD-AN-OLD",
            status="confirmed",
            source="dashboard",
            subtotal_amount=Decimal("1000.00"),
            total_amount=Decimal("1000.00"),
            created_at=datetime.combine(old_day, datetime.min.time(), tzinfo=UTC),
        )
        db.add_all([o1, o2, o_pending, o_rejected, o_old])
        db.flush()

        db.add_all(
            [
                OrderItem(
                    business_id=user_a.business_id,
                    order_id=o1.id,
                    product_id=ids["prod_a1"],
                    product_name_snapshot="Basmati Rice 25kg",
                    sku_snapshot="RICE-25",
                    quantity=2,
                    unit_price=Decimal("1850.25"),
                    line_total=Decimal("3700.50"),
                ),
                OrderItem(
                    business_id=user_a.business_id,
                    order_id=o2.id,
                    product_id=ids["prod_a2"],
                    product_name_snapshot="Sunflower Oil 15L",
                    sku_snapshot="OIL-15",
                    quantity=1,
                    unit_price=Decimal("2150.50"),
                    line_total=Decimal("2150.50"),
                ),
                # Payment for 2000.00 today (distinct from 5851.00 period sales revenue)
                Payment(
                    business_id=user_a.business_id,
                    retailer_id=ids["ret_a1"],
                    order_id=o1.id,
                    amount=Decimal("2000.00"),
                    payment_method="upi",
                    payment_date=today,
                    reference_id="UTR-AN-1",
                ),
                # Deliveries: 1 delivered, 1 failed -> 50.0% success rate
                Delivery(
                    business_id=user_a.business_id,
                    order_id=o1.id,
                    delivery_reference="DEL-AN-1",
                    status="delivered",
                    retailer_name_snapshot="Kaveri Kirana",
                    retailer_phone_snapshot="+919822001100",
                    scheduled_date=today,
                ),
                Delivery(
                    business_id=user_a.business_id,
                    order_id=o2.id,
                    delivery_reference="DEL-AN-2",
                    status="failed",
                    failure_reason="Closed",
                    retailer_name_snapshot="Narmada Mart",
                    retailer_phone_snapshot="+919822001101",
                    scheduled_date=yesterday,
                ),
            ]
        )
        db.commit()

    _with_test_overrides(session_factory)
    try:
        # 7d overview: revenue = 3700.50 + 2150.50 = 5851.00; orders = 2; AOV = 2925.50
        # payments_collected = 2000.00; all-time outstanding = (5851.00 + 1000.00) - 2000.00 = 4851.00
        ov = asyncio.run(_request("GET", "/api/v1/analytics/overview?preset=7d", token=token_a))
        assert ov.status_code == 200
        ov_body = ov.json()
        assert ov_body["total_sales_revenue"] == "5851.00"
        assert ov_body["confirmed_orders_count"] == 2
        assert ov_body["average_order_value"] == "2925.50"
        assert ov_body["payments_collected"] == "2000.00"
        assert ov_body["outstanding_dues"] == "4851.00"

        # Sales series (daily)
        sales = asyncio.run(
            _request("GET", "/api/v1/analytics/sales?preset=7d&granularity=daily", token=token_a)
        )
        assert sales.status_code == 200
        assert sales.json()["total_revenue"] == "5851.00"
        assert len(sales.json()["series"]) == 2

        # Product analytics
        prods = asyncio.run(_request("GET", "/api/v1/analytics/products?preset=7d", token=token_a))
        assert prods.status_code == 200
        assert prods.json()["low_stock_count"] == 1
        assert prods.json()["top_by_revenue"][0]["sku"] == "RICE-25"
        assert prods.json()["top_by_quantity"][0]["quantity_sold"] == 2

        # Retailer analytics
        rets = asyncio.run(_request("GET", "/api/v1/analytics/retailers?preset=7d", token=token_a))
        assert rets.status_code == 200
        kaveri = next(r for r in rets.json()["items"] if r["shop_name"] == "Kaveri Kirana")
        assert kaveri["period_purchases"] == "3700.50"
        # Kaveri all-time: 3700.50 + 1000.00 - 2000.00 = 2700.50
        assert kaveri["outstanding_dues"] == "2700.50"

        # Payment analytics
        pays = asyncio.run(_request("GET", "/api/v1/analytics/payments?preset=7d", token=token_a))
        assert pays.status_code == 200
        assert pays.json()["total_collected"] == "2000.00"
        upi = next(m for m in pays.json()["by_method"] if m["method"] == "upi")
        assert upi["amount"] == "2000.00"

        # Delivery analytics: 1 delivered, 1 failed => 50.0%
        dels = asyncio.run(_request("GET", "/api/v1/analytics/deliveries?preset=7d", token=token_a))
        assert dels.status_code == 200
        assert dels.json()["total_deliveries"] == 2
        assert dels.json()["delivered_count"] == 1
        assert dels.json()["failed_count"] == 1
        assert dels.json()["success_rate"] == 50.0

        # Business B isolation: sees 0.00 across all analytics
        ov_b = asyncio.run(_request("GET", "/api/v1/analytics/overview?preset=30d", token=token_b))
        assert ov_b.status_code == 200
        assert ov_b.json()["total_sales_revenue"] == "0.00"
        assert ov_b.json()["outstanding_dues"] == "0.00"
    finally:
        app.dependency_overrides.clear()
