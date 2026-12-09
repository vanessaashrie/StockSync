"""Integration tests for Orders lifecycle, stock validation, and tenant isolation."""

import asyncio
from datetime import date, timedelta
from decimal import Decimal
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.main import app
from app.models import InventoryMovement, Order, Product, Retailer
from tests.test_health import create_sqlite_test_session_factory
from tests.test_inventory import (
    _make_token,
    _request,
    _seed_two_businesses,
    _with_test_overrides,
)


def _seed_catalog_and_retailers(
    session_factory: sessionmaker[Session],
    business_a_id: uuid.UUID,
    business_b_id: uuid.UUID,
) -> dict[str, uuid.UUID]:
    with session_factory() as db:
        ret_a1 = Retailer(
            business_id=business_a_id,
            shop_name="Kaveri Kirana",
            owner_name="Kaveri",
            phone_number="+919822001100",
        )
        ret_a2 = Retailer(
            business_id=business_a_id,
            shop_name="Narmada Mart",
            owner_name="Narmada",
            phone_number="+919822001101",
        )
        ret_b = Retailer(
            business_id=business_b_id,
            shop_name="Beta Retail",
            owner_name="Beta",
            phone_number="+919822002200",
        )
        prod_a1 = Product(
            business_id=business_a_id,
            sku="RICE-25",
            name="Basmati Rice 25kg",
            category="Grains",
            unit="bag",
            purchase_price=Decimal("1600.00"),
            selling_price=Decimal("1850.25"),
            stock_quantity=20,
            minimum_stock_level=5,
        )
        prod_a2 = Product(
            business_id=business_a_id,
            sku="OIL-15",
            name="Sunflower Oil 15L",
            category="Oils",
            unit="tin",
            purchase_price=Decimal("1900.00"),
            selling_price=Decimal("2150.50"),
            stock_quantity=10,
            minimum_stock_level=3,
        )
        prod_b = Product(
            business_id=business_b_id,
            sku="BETA-1",
            name="Beta Item",
            unit="unit",
            purchase_price=Decimal("100.00"),
            selling_price=Decimal("120.00"),
            stock_quantity=15,
            minimum_stock_level=2,
        )
        db.add_all([ret_a1, ret_a2, ret_b, prod_a1, prod_a2, prod_b])
        db.commit()
        return {
            "ret_a1": ret_a1.id,
            "ret_a2": ret_a2.id,
            "ret_b": ret_b.id,
            "prod_a1": prod_a1.id,
            "prod_a2": prod_a2.id,
            "prod_b": prod_b.id,
        }


def test_order_creation_totals_consolidation_and_no_stock_deduction() -> None:
    """Creating an order consolidates lines, computes totals, and leaves stock & movements untouched."""
    session_factory = create_sqlite_test_session_factory()
    user_a, user_b = _seed_two_businesses(session_factory)
    ids = _seed_catalog_and_retailers(
        session_factory, user_a.business_id, user_b.business_id
    )
    token_a = _make_token(user_a.auth_user_id)
    _with_test_overrides(session_factory)

    try:
        delivery_date = (date.today() + timedelta(days=2)).isoformat()
        res = asyncio.run(
            _request(
                "POST",
                "/api/v1/orders",
                token=token_a,
                json={
                    "retailer_id": str(ids["ret_a1"]),
                    "items": [
                        {"product_id": str(ids["prod_a1"]), "quantity": 2},
                        {"product_id": str(ids["prod_a1"]), "quantity": 1},
                        {"product_id": str(ids["prod_a2"]), "quantity": 2},
                    ],
                    "notes": "Morning dispatch preferred",
                    "requested_delivery_date": delivery_date,
                },
            )
        )
        assert res.status_code == 201
        body = res.json()
        assert body["status"] == "pending_approval"
        assert body["source"] == "dashboard"
        assert body["requested_delivery_date"] == delivery_date
        assert body["scheduled_delivery_date"] is None
        assert len(body["items"]) == 2
        # 3 * 1850.25 = 5550.75; 2 * 2150.50 = 4301.00 => 9851.75
        assert body["subtotal_amount"] == "9851.75"
        assert body["total_amount"] == "9851.75"
        assert body["can_edit"] is True
        assert body["can_cancel"] is True

        # Verify NO stock deduction and NO inventory movement created
        with session_factory() as db:
            p1 = db.get(Product, ids["prod_a1"])
            p2 = db.get(Product, ids["prod_a2"])
            assert p1 is not None and p1.stock_quantity == 20
            assert p2 is not None and p2.stock_quantity == 10
            movement_count = db.execute(
                select(func.count()).select_from(InventoryMovement)
            ).scalar_one()
            assert movement_count == 0
    finally:
        app.dependency_overrides.clear()


def test_order_validation_stock_and_cross_tenant_isolation() -> None:
    """Rejects bad quantities, insufficient stock, and cross-business references/access."""
    session_factory = create_sqlite_test_session_factory()
    user_a, user_b = _seed_two_businesses(session_factory)
    ids = _seed_catalog_and_retailers(
        session_factory, user_a.business_id, user_b.business_id
    )
    token_a = _make_token(user_a.auth_user_id)
    token_b = _make_token(user_b.auth_user_id)
    _with_test_overrides(session_factory)

    try:
        # Invalid quantity <= 0
        bad_qty = asyncio.run(
            _request(
                "POST",
                "/api/v1/orders",
                token=token_a,
                json={
                    "retailer_id": str(ids["ret_a1"]),
                    "items": [{"product_id": str(ids["prod_a1"]), "quantity": 0}],
                },
            )
        )
        assert bad_qty.status_code == 422

        # Insufficient stock (requested 11, available 10)
        low_stock = asyncio.run(
            _request(
                "POST",
                "/api/v1/orders",
                token=token_a,
                json={
                    "retailer_id": str(ids["ret_a1"]),
                    "items": [{"product_id": str(ids["prod_a2"]), "quantity": 11}],
                },
            )
        )
        assert low_stock.status_code == 422

        # Invalid / cross-business retailer_id -> 422
        cross_ret = asyncio.run(
            _request(
                "POST",
                "/api/v1/orders",
                token=token_a,
                json={
                    "retailer_id": str(ids["ret_b"]),
                    "items": [{"product_id": str(ids["prod_a1"]), "quantity": 1}],
                },
            )
        )
        assert cross_ret.status_code == 422

        # Invalid / cross-business product_id -> 422
        cross_prod = asyncio.run(
            _request(
                "POST",
                "/api/v1/orders",
                token=token_a,
                json={
                    "retailer_id": str(ids["ret_a1"]),
                    "items": [{"product_id": str(ids["prod_b"]), "quantity": 1}],
                },
            )
        )
        assert cross_prod.status_code == 422

        # Create valid order for Business A, verify Business B gets 404
        created = asyncio.run(
            _request(
                "POST",
                "/api/v1/orders",
                token=token_a,
                json={
                    "retailer_id": str(ids["ret_a1"]),
                    "items": [{"product_id": str(ids["prod_a1"]), "quantity": 2}],
                },
            )
        )
        assert created.status_code == 201
        order_id = created.json()["id"]

        assert (
            asyncio.run(_request("GET", f"/api/v1/orders/{order_id}", token=token_b)).status_code
            == 404
        )
        assert (
            asyncio.run(
                _request(
                    "PATCH",
                    f"/api/v1/orders/{order_id}",
                    token=token_b,
                    json={"notes": "Hijack"},
                )
            ).status_code
            == 404
        )
        assert (
            asyncio.run(
                _request("POST", f"/api/v1/orders/{order_id}/cancel", token=token_b)
            ).status_code
            == 404
        )
    finally:
        app.dependency_overrides.clear()


def test_order_edit_cancel_and_list_filters() -> None:
    """Supports editing/cancelling pending orders, blocks terminal edits, and filters/paginates."""
    session_factory = create_sqlite_test_session_factory()
    user_a, user_b = _seed_two_businesses(session_factory)
    ids = _seed_catalog_and_retailers(
        session_factory, user_a.business_id, user_b.business_id
    )
    token_a = _make_token(user_a.auth_user_id)
    _with_test_overrides(session_factory)

    try:
        o1 = asyncio.run(
            _request(
                "POST",
                "/api/v1/orders",
                token=token_a,
                json={
                    "retailer_id": str(ids["ret_a1"]),
                    "items": [{"product_id": str(ids["prod_a1"]), "quantity": 2}],
                },
            )
        )
        assert o1.status_code == 201
        o1_id = o1.json()["id"]

        o2 = asyncio.run(
            _request(
                "POST",
                "/api/v1/orders",
                token=token_a,
                json={
                    "retailer_id": str(ids["ret_a2"]),
                    "items": [{"product_id": str(ids["prod_a2"]), "quantity": 1}],
                },
            )
        )
        assert o2.status_code == 201

        # Edit pending order o1
        edited = asyncio.run(
            _request(
                "PATCH",
                f"/api/v1/orders/{o1_id}",
                token=token_a,
                json={
                    "items": [{"product_id": str(ids["prod_a2"]), "quantity": 3}],
                    "notes": "Switched to oil tins",
                },
            )
        )
        assert edited.status_code == 200
        assert edited.json()["total_amount"] == "6451.50"
        assert len(edited.json()["items"]) == 1

        # Cancel o1
        cancelled = asyncio.run(
            _request(
                "POST",
                f"/api/v1/orders/{o1_id}/cancel",
                token=token_a,
                json={"reason": "Customer changed mind"},
            )
        )
        assert cancelled.status_code == 200
        assert cancelled.json()["status"] == "cancelled"
        assert cancelled.json()["can_edit"] is False
        assert cancelled.json()["can_cancel"] is False

        # Editing or cancelling a cancelled order fails with 409
        re_edit = asyncio.run(
            _request(
                "PATCH",
                f"/api/v1/orders/{o1_id}",
                token=token_a,
                json={"notes": "Should fail"},
            )
        )
        assert re_edit.status_code == 409

        re_cancel = asyncio.run(
            _request("POST", f"/api/v1/orders/{o1_id}/cancel", token=token_a)
        )
        assert re_cancel.status_code == 409

        # Search, status filter, retailer filter, and pagination
        filtered = asyncio.run(
            _request(
                "GET",
                f"/api/v1/orders?status=pending_approval&retailer_id={ids['ret_a2']}",
                token=token_a,
            )
        )
        assert filtered.status_code == 200
        assert filtered.json()["total"] == 1
        assert filtered.json()["items"][0]["retailer_shop_name"] == "Narmada Mart"

        today_str = date.today().isoformat()
        paged = asyncio.run(
            _request(
                "GET",
                f"/api/v1/orders?date_from={today_str}&date_to={today_str}&page=1&page_size=1",
                token=token_a,
            )
        )
        assert paged.status_code == 200
        assert paged.json()["total"] == 2
        assert paged.json()["total_pages"] == 2
        assert len(paged.json()["items"]) == 1

        # Verify confirmed order cannot be edited either
        with session_factory() as db:
            order_obj = db.get(Order, uuid.UUID(o2.json()["id"]))
            assert order_obj is not None
            order_obj.status = "confirmed"
            db.commit()

        edit_confirmed = asyncio.run(
            _request(
                "PATCH",
                f"/api/v1/orders/{o2.json()['id']}",
                token=token_a,
                json={"notes": "Bypass attempt"},
            )
        )
        assert edit_confirmed.status_code == 409
    finally:
        app.dependency_overrides.clear()
