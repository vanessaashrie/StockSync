"""Integration tests for Payments recording, partial settlements, dues, and isolation."""

import asyncio
from datetime import date
from decimal import Decimal
import uuid

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.main import app
from app.models import Order, Payment
from app.schemas.payment import PaymentCreate
from app.services.payment_service import PaymentService
from tests.test_health import create_sqlite_test_session_factory
from tests.test_inventory import _make_token, _request, _seed_two_businesses, _with_test_overrides
from tests.test_orders import _seed_catalog_and_retailers


def test_partial_and_multiple_payments_and_retailer_dues() -> None:
    """Supports partial & multiple payments on an order and updates retailer dues accurately."""
    session_factory = create_sqlite_test_session_factory()
    user_a, user_b = _seed_two_businesses(session_factory)
    ids = _seed_catalog_and_retailers(
        session_factory, user_a.business_id, user_b.business_id
    )
    token_a = _make_token(user_a.auth_user_id)
    _with_test_overrides(session_factory)

    try:
        # Create and approve an order for 2 * 1850.25 = 3700.50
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
            asyncio.run(
                _request("POST", f"/api/v1/approvals/orders/{order_id}/approve", token=token_a)
            ).status_code
            == 200
        )

        # Also add a rejected and a cancelled order for the same retailer (must be excluded from dues)
        with session_factory() as db:
            db.add_all(
                [
                    Order(
                        business_id=user_a.business_id,
                        retailer_id=ids["ret_a1"],
                        order_number="ORD-REJ-1",
                        status="rejected",
                        source="dashboard",
                        subtotal_amount=Decimal("5000.00"),
                        total_amount=Decimal("5000.00"),
                    ),
                    Order(
                        business_id=user_a.business_id,
                        retailer_id=ids["ret_a1"],
                        order_number="ORD-CAN-1",
                        status="cancelled",
                        source="dashboard",
                        subtotal_amount=Decimal("2000.00"),
                        total_amount=Decimal("2000.00"),
                    ),
                ]
            )
            db.commit()

        today_str = date.today().isoformat()

        # Partial payment #1: 2000.00 via UPI
        p1 = asyncio.run(
            _request(
                "POST",
                "/api/v1/payments",
                token=token_a,
                json={
                    "retailer_id": str(ids["ret_a1"]),
                    "order_id": order_id,
                    "amount": "2000.00",
                    "payment_method": "upi",
                    "payment_date": today_str,
                    "reference_id": "UTR-1001",
                },
            )
        )
        assert p1.status_code == 201
        assert p1.json()["amount"] == "2000.00"

        # Retailer profile reflects 3700.50 purchases, 2000.00 paid, 1700.50 due, 1 unpaid order
        prof1 = asyncio.run(
            _request("GET", f"/api/v1/retailers/{ids['ret_a1']}", token=token_a)
        )
        assert prof1.status_code == 200
        assert prof1.json()["retailer"]["total_purchases"] == "3700.50"
        assert prof1.json()["retailer"]["total_payments_received"] == "2000.00"
        assert prof1.json()["retailer"]["outstanding_balance"] == "1700.50"
        assert len(prof1.json()["unpaid_orders"]) == 1
        assert prof1.json()["unpaid_orders"][0]["remaining_due"] == "1700.50"
        assert len(prof1.json()["payment_history"]) == 1

        # Overpayment attempt (1700.51 > 1700.50 remaining) -> 422
        overpay = asyncio.run(
            _request(
                "POST",
                "/api/v1/payments",
                token=token_a,
                json={
                    "retailer_id": str(ids["ret_a1"]),
                    "order_id": order_id,
                    "amount": "1700.51",
                    "payment_method": "cash",
                    "payment_date": today_str,
                },
            )
        )
        assert overpay.status_code == 422

        # Duplicate reference_id -> 409
        dup_ref = asyncio.run(
            _request(
                "POST",
                "/api/v1/payments",
                token=token_a,
                json={
                    "retailer_id": str(ids["ret_a1"]),
                    "order_id": order_id,
                    "amount": "100.00",
                    "payment_method": "upi",
                    "payment_date": today_str,
                    "reference_id": "UTR-1001",
                },
            )
        )
        assert dup_ref.status_code == 409

        # Partial payment #2 (completes settlement): 1700.50 via cash
        p2 = asyncio.run(
            _request(
                "POST",
                "/api/v1/payments",
                token=token_a,
                json={
                    "retailer_id": str(ids["ret_a1"]),
                    "order_id": order_id,
                    "amount": "1700.50",
                    "payment_method": "cash",
                    "payment_date": today_str,
                    "notes": "Final cash settlement",
                },
            )
        )
        assert p2.status_code == 201

        # Check retailer profile now settled
        prof2 = asyncio.run(
            _request("GET", f"/api/v1/retailers/{ids['ret_a1']}", token=token_a)
        )
        assert prof2.status_code == 200
        assert prof2.json()["retailer"]["outstanding_balance"] == "0.00"
        assert prof2.json()["unpaid_orders"] == []
        assert len(prof2.json()["payment_history"]) == 2

        # Check payments list summary & filters
        listing = asyncio.run(
            _request("GET", "/api/v1/payments?payment_method=upi", token=token_a)
        )
        assert listing.status_code == 200
        assert listing.json()["total"] == 1
        assert listing.json()["summary"]["total_collected"] == "3700.50"
        assert listing.json()["summary"]["total_outstanding"] == "0.00"
        assert listing.json()["summary"]["collected_today"] == "3700.50"
    finally:
        app.dependency_overrides.clear()


def test_invalid_amounts_excluded_orders_and_business_isolation() -> None:
    """Rejects <= 0 amounts, unconfirmed/rejected orders, and cross-business access."""
    session_factory = create_sqlite_test_session_factory()
    user_a, user_b = _seed_two_businesses(session_factory)
    ids = _seed_catalog_and_retailers(
        session_factory, user_a.business_id, user_b.business_id
    )
    token_a = _make_token(user_a.auth_user_id)
    token_b = _make_token(user_b.auth_user_id)
    _with_test_overrides(session_factory)

    try:
        # Pending order (not yet confirmed)
        pending = asyncio.run(
            _request(
                "POST",
                "/api/v1/orders",
                token=token_a,
                json={
                    "retailer_id": str(ids["ret_a1"]),
                    "items": [{"product_id": str(ids["prod_a1"]), "quantity": 1}],
                },
            )
        )
        assert pending.status_code == 201
        pending_id = pending.json()["id"]
        today_str = date.today().isoformat()

        # Invalid amount <= 0 -> 422
        bad_amt = asyncio.run(
            _request(
                "POST",
                "/api/v1/payments",
                token=token_a,
                json={
                    "retailer_id": str(ids["ret_a1"]),
                    "amount": "0.00",
                    "payment_method": "cash",
                    "payment_date": today_str,
                },
            )
        )
        assert bad_amt.status_code == 422

        # Payment against pending_approval order -> 422
        pay_pending = asyncio.run(
            _request(
                "POST",
                "/api/v1/payments",
                token=token_a,
                json={
                    "retailer_id": str(ids["ret_a1"]),
                    "order_id": pending_id,
                    "amount": "100.00",
                    "payment_method": "cash",
                    "payment_date": today_str,
                },
            )
        )
        assert pay_pending.status_code == 422

        # Business B cannot record payment for Business A's retailer -> 404
        cross = asyncio.run(
            _request(
                "POST",
                "/api/v1/payments",
                token=token_b,
                json={
                    "retailer_id": str(ids["ret_a1"]),
                    "amount": "100.00",
                    "payment_method": "cash",
                    "payment_date": today_str,
                },
            )
        )
        assert cross.status_code == 404
    finally:
        app.dependency_overrides.clear()


def test_payment_transaction_rollback_on_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    """If commit fails during payment creation, transaction rolls back cleanly."""
    session_factory = create_sqlite_test_session_factory()
    user_a, user_b = _seed_two_businesses(session_factory)
    ids = _seed_catalog_and_retailers(
        session_factory, user_a.business_id, user_b.business_id
    )

    with session_factory() as db:
        db.add(
            Order(
                business_id=user_a.business_id,
                retailer_id=ids["ret_a1"],
                order_number="ORD-CONF-1",
                status="confirmed",
                source="dashboard",
                subtotal_amount=Decimal("1000.00"),
                total_amount=Decimal("1000.00"),
            )
        )
        db.commit()

        def failing_commit() -> None:
            raise RuntimeError("Simulated database failure")

        monkeypatch.setattr(db, "commit", failing_commit)

        with pytest.raises(RuntimeError, match="Simulated database failure"):
            PaymentService.record_payment(
                db,
                user_a,
                PaymentCreate(
                    retailer_id=ids["ret_a1"],
                    amount=Decimal("500.00"),
                    payment_method="bank_transfer",
                    payment_date=date.today(),
                ),
            )

    with session_factory() as verify_db:
        count = verify_db.execute(select(func.count()).select_from(Payment)).scalar_one()
        assert count == 0
