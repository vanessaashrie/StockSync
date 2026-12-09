"""Integration tests for Retailer directory, profile, phone normalization, and financials."""

import asyncio
import uuid
from decimal import Decimal

from app.main import app
from app.models import Order, Retailer
from tests.test_health import create_sqlite_test_session_factory
from tests.test_inventory import (
    _make_token,
    _request,
    _seed_two_businesses,
    _with_test_overrides,
)


def test_retailer_crud_phone_normalization_and_pagination() -> None:
    """Create, search, filter, sort, paginate, edit, and delete retailers."""
    session_factory = create_sqlite_test_session_factory()
    user_a, _ = _seed_two_businesses(session_factory)
    token_a = _make_token(user_a.auth_user_id)
    _with_test_overrides(session_factory)

    try:
        # Empty directory
        empty = asyncio.run(_request("GET", "/api/v1/retailers", token=token_a))
        assert empty.status_code == 200
        assert empty.json()["items"] == []
        assert empty.json()["total"] == 0

        # Invalid shop_name -> 422
        invalid = asyncio.run(
            _request(
                "POST",
                "/api/v1/retailers",
                token=token_a,
                json={"shop_name": "   ", "phone_number": "9876543210"},
            )
        )
        assert invalid.status_code == 422

        # Create 3 retailers with varying phone formats
        r1 = asyncio.run(
            _request(
                "POST",
                "/api/v1/retailers",
                token=token_a,
                json={
                    "shop_name": "Anand Kirana",
                    "owner_name": "Anand Mehta",
                    "phone_number": "98765 43210",
                    "email": "Anand@Kirana.IN",
                    "address": "12 Market Yard, Pune",
                },
            )
        )
        assert r1.status_code == 201
        assert r1.json()["phone_number"] == "+919876543210"
        assert r1.json()["email"] == "anand@kirana.in"

        r2 = asyncio.run(
            _request(
                "POST",
                "/api/v1/retailers",
                token=token_a,
                json={
                    "shop_name": "Bharat Supermart",
                    "owner_name": "Bharat Shah",
                    "phone_number": "09123456789",
                    "address": "44 Station Road, Nashik",
                },
            )
        )
        assert r2.status_code == 201
        assert r2.json()["phone_number"] == "+919123456789"

        r3 = asyncio.run(
            _request(
                "POST",
                "/api/v1/retailers",
                token=token_a,
                json={
                    "shop_name": "Chandan Provision",
                    "owner_name": "Chandan Rao",
                    "phone_number": "+91-9988776655",
                },
            )
        )
        assert r3.status_code == 201

        # Search by owner/phone
        searched = asyncio.run(
            _request("GET", "/api/v1/retailers?search=Nashik", token=token_a)
        )
        assert searched.status_code == 200
        assert searched.json()["total"] == 1
        assert searched.json()["items"][0]["shop_name"] == "Bharat Supermart"

        # Pagination
        paged = asyncio.run(
            _request(
                "GET",
                "/api/v1/retailers?sort_by=shop_name&sort_order=asc&page=2&page_size=2",
                token=token_a,
            )
        )
        assert paged.status_code == 200
        assert paged.json()["total"] == 3
        assert paged.json()["total_pages"] == 2
        assert len(paged.json()["items"]) == 1
        assert paged.json()["items"][0]["shop_name"] == "Chandan Provision"

        # Edit retailer
        retailer_id = r1.json()["id"]
        patched = asyncio.run(
            _request(
                "PATCH",
                f"/api/v1/retailers/{retailer_id}",
                token=token_a,
                json={"owner_name": "Anand K. Mehta", "address": "18 Market Yard, Pune"},
            )
        )
        assert patched.status_code == 200
        assert patched.json()["owner_name"] == "Anand K. Mehta"

        # Delete unreferenced retailer -> 204
        deleted = asyncio.run(
            _request("DELETE", f"/api/v1/retailers/{retailer_id}", token=token_a)
        )
        assert deleted.status_code == 204
    finally:
        app.dependency_overrides.clear()


def test_duplicate_phone_and_tenant_isolation() -> None:
    """Normalized duplicate phones fail within one business and are isolated across businesses."""
    session_factory = create_sqlite_test_session_factory()
    user_a, user_b = _seed_two_businesses(session_factory)
    token_a = _make_token(user_a.auth_user_id)
    token_b = _make_token(user_b.auth_user_id)
    _with_test_overrides(session_factory)

    try:
        res_a = asyncio.run(
            _request(
                "POST",
                "/api/v1/retailers",
                token=token_a,
                json={"shop_name": "Ganesh Store", "phone_number": "9876543210"},
            )
        )
        assert res_a.status_code == 201
        retailer_a_id = res_a.json()["id"]

        # Same number formatted differently collides within business A
        dup = asyncio.run(
            _request(
                "POST",
                "/api/v1/retailers",
                token=token_a,
                json={"shop_name": "Duplicate Shop", "phone_number": "+91 98765-43210"},
            )
        )
        assert dup.status_code == 409

        # Same number in business B succeeds
        res_b = asyncio.run(
            _request(
                "POST",
                "/api/v1/retailers",
                token=token_b,
                json={"shop_name": "Ganesh Mart B", "phone_number": "+919876543210"},
            )
        )
        assert res_b.status_code == 201

        # Business B cannot view, edit, or delete Business A's retailer
        assert (
            asyncio.run(
                _request("GET", f"/api/v1/retailers/{retailer_a_id}", token=token_b)
            ).status_code
            == 404
        )
        assert (
            asyncio.run(
                _request(
                    "PATCH",
                    f"/api/v1/retailers/{retailer_a_id}",
                    token=token_b,
                    json={"shop_name": "Hijacked"},
                )
            ).status_code
            == 404
        )
        assert (
            asyncio.run(
                _request("DELETE", f"/api/v1/retailers/{retailer_a_id}", token=token_b)
            ).status_code
            == 404
        )
    finally:
        app.dependency_overrides.clear()


def test_retailer_profile_financials_and_delete_safeguard() -> None:
    """Profile calculates totals from confirmed orders only and blocks deleting retailers with orders."""
    session_factory = create_sqlite_test_session_factory()
    user_a, _ = _seed_two_businesses(session_factory)
    token_a = _make_token(user_a.auth_user_id)

    with session_factory() as db:
        retailer = Retailer(
            business_id=user_a.business_id,
            shop_name="Laxmi Traders",
            owner_name="Suresh Nair",
            phone_number="+919811223344",
        )
        db.add(retailer)
        db.flush()

        # Confirmed orders (included in total_purchases & outstanding_balance)
        db.add_all(
            [
                Order(
                    business_id=user_a.business_id,
                    retailer_id=retailer.id,
                    order_number="ORD-101",
                    status="approved",
                    source="whatsapp",
                    subtotal_amount=Decimal("1500.00"),
                    total_amount=Decimal("1500.00"),
                ),
                Order(
                    business_id=user_a.business_id,
                    retailer_id=retailer.id,
                    order_number="ORD-102",
                    status="delivered",
                    source="dashboard",
                    subtotal_amount=Decimal("2500.50"),
                    total_amount=Decimal("2500.50"),
                ),
                # Excluded statuses: pending_approval, rejected, cancelled
                Order(
                    business_id=user_a.business_id,
                    retailer_id=retailer.id,
                    order_number="ORD-103",
                    status="pending_approval",
                    source="whatsapp",
                    subtotal_amount=Decimal("900.00"),
                    total_amount=Decimal("900.00"),
                ),
                Order(
                    business_id=user_a.business_id,
                    retailer_id=retailer.id,
                    order_number="ORD-104",
                    status="rejected",
                    source="whatsapp",
                    subtotal_amount=Decimal("800.00"),
                    total_amount=Decimal("800.00"),
                ),
                Order(
                    business_id=user_a.business_id,
                    retailer_id=retailer.id,
                    order_number="ORD-105",
                    status="cancelled",
                    source="dashboard",
                    subtotal_amount=Decimal("700.00"),
                    total_amount=Decimal("700.00"),
                ),
            ]
        )
        db.commit()
        retailer_id = retailer.id

    _with_test_overrides(session_factory)
    try:
        profile = asyncio.run(
            _request("GET", f"/api/v1/retailers/{retailer_id}", token=token_a)
        )
        assert profile.status_code == 200
        body = profile.json()
        assert body["retailer"]["total_purchases"] == "4000.50"
        assert body["retailer"]["total_payments_received"] == "0.00"
        assert body["retailer"]["outstanding_balance"] == "4000.50"
        assert body["order_count"] == 2
        assert len(body["order_history"]) == 5
        assert body["payment_history"] == []
        assert len(body["recent_activity"]) >= 2

        # Filter with_balance in directory
        with_bal = asyncio.run(
            _request("GET", "/api/v1/retailers?balance_status=with_balance", token=token_a)
        )
        assert with_bal.status_code == 200
        assert with_bal.json()["total"] == 1

        # Delete blocked because retailer has orders -> 409
        del_res = asyncio.run(
            _request("DELETE", f"/api/v1/retailers/{retailer_id}", token=token_a)
        )
        assert del_res.status_code == 409
    finally:
        app.dependency_overrides.clear()
