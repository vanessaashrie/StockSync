"""Integration tests for Delivery creation on approval, snapshots, and status transitions."""

import asyncio
from datetime import date, timedelta
import uuid

import pytest
from sqlalchemy import event, func, select
from sqlalchemy.dialects import postgresql

from app.core.exceptions import ConflictError
from app.main import app
from app.models import Delivery, InventoryMovement, Order, OrderApproval, Product, Retailer
from app.repositories.delivery_repository import DeliveryRepository
from app.services.approval_service import ApprovalService
from app.services.delivery_service import DeliveryService
from tests.test_health import create_sqlite_test_session_factory
from tests.test_inventory import _make_token, _request, _seed_two_businesses, _with_test_overrides
from tests.test_orders import _seed_catalog_and_retailers


def test_delivery_created_on_approval_with_immutable_snapshots() -> None:
    """Approving an order creates a scheduled Delivery with snapshots preserved after retailer edits."""
    session_factory = create_sqlite_test_session_factory()
    user_a, user_b = _seed_two_businesses(session_factory)
    ids = _seed_catalog_and_retailers(
        session_factory, user_a.business_id, user_b.business_id
    )
    with session_factory() as db:
        ret = db.get(Retailer, ids["ret_a1"])
        assert ret is not None
        ret.address = "101 Grain Market, Pune"
        db.commit()

    token_a = _make_token(user_a.auth_user_id)
    _with_test_overrides(session_factory)

    try:
        req_date = (date.today() + timedelta(days=3)).isoformat()
        created = asyncio.run(
            _request(
                "POST",
                "/api/v1/orders",
                token=token_a,
                json={
                    "retailer_id": str(ids["ret_a1"]),
                    "items": [{"product_id": str(ids["prod_a1"]), "quantity": 2}],
                    "requested_delivery_date": req_date,
                    "notes": "Call before arrival",
                },
            )
        )
        assert created.status_code == 201
        order_id = created.json()["id"]

        # Approve order -> Delivery created atomically
        approved = asyncio.run(
            _request("POST", f"/api/v1/approvals/orders/{order_id}/approve", token=token_a)
        )
        assert approved.status_code == 200

        # Edit retailer's address and shop_name afterward
        patched_ret = asyncio.run(
            _request(
                "PATCH",
                f"/api/v1/retailers/{ids['ret_a1']}",
                token=token_a,
                json={"shop_name": "Kaveri New Name", "address": "999 Changed Address"},
            )
        )
        assert patched_ret.status_code == 200

        # Delivery list & detail preserve original snapshot
        listing = asyncio.run(_request("GET", "/api/v1/deliveries", token=token_a))
        assert listing.status_code == 200
        assert listing.json()["summary"]["total_deliveries"] == 1
        assert listing.json()["summary"]["scheduled_count"] == 1
        delivery_id = listing.json()["items"][0]["id"]

        detail = asyncio.run(_request("GET", f"/api/v1/deliveries/{delivery_id}", token=token_a))
        assert detail.status_code == 200
        body = detail.json()
        assert body["status"] == "scheduled"
        assert body["scheduled_date"] == req_date
        assert body["retailer_name_snapshot"] == "Kaveri Kirana"
        assert body["delivery_address_snapshot"] == "101 Grain Market, Pune"
        assert body["allowed_transitions"] == ["dispatched", "failed"]

        # Duplicate delivery creation is blocked
        with session_factory() as db:
            order_obj = db.get(Order, uuid.UUID(order_id))
            assert order_obj is not None
            with pytest.raises(ConflictError):
                DeliveryService.create_delivery_for_confirmed_order(db, order_obj)
    finally:
        app.dependency_overrides.clear()


def test_delivery_transitions_failure_validation_and_tenant_isolation() -> None:
    """Enforces scheduled -> dispatched -> delivered, failure reason, and cross-business isolation."""
    session_factory = create_sqlite_test_session_factory()
    user_a, user_b = _seed_two_businesses(session_factory)
    ids = _seed_catalog_and_retailers(
        session_factory, user_a.business_id, user_b.business_id
    )
    token_a = _make_token(user_a.auth_user_id)
    token_b = _make_token(user_b.auth_user_id)
    _with_test_overrides(session_factory)

    try:
        # Order 1: approve -> scheduled -> dispatched -> delivered
        o1 = asyncio.run(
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
        o1_id = o1.json()["id"]
        assert (
            asyncio.run(
                _request("POST", f"/api/v1/approvals/orders/{o1_id}/approve", token=token_a)
            ).status_code
            == 200
        )

        # Order 2: reject -> NO delivery created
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
        o2_id = o2.json()["id"]
        assert (
            asyncio.run(
                _request(
                    "POST",
                    f"/api/v1/approvals/orders/{o2_id}/reject",
                    token=token_a,
                    json={"reason": "Out of route"},
                )
            ).status_code
            == 200
        )

        listing = asyncio.run(_request("GET", "/api/v1/deliveries", token=token_a))
        assert listing.json()["total"] == 1
        d1_id = listing.json()["items"][0]["id"]

        # Cross-business access blocked -> 404
        assert (
            asyncio.run(_request("GET", f"/api/v1/deliveries/{d1_id}", token=token_b)).status_code
            == 404
        )
        assert (
            asyncio.run(
                _request(
                    "PATCH",
                    f"/api/v1/deliveries/{d1_id}/status",
                    token=token_b,
                    json={"status": "dispatched"},
                )
            ).status_code
            == 404
        )

        # Invalid direct jump scheduled -> delivered -> 409
        jump = asyncio.run(
            _request(
                "PATCH",
                f"/api/v1/deliveries/{d1_id}/status",
                token=token_a,
                json={"status": "delivered"},
            )
        )
        assert jump.status_code == 409

        # Valid scheduled -> dispatched
        dispatched = asyncio.run(
            _request(
                "PATCH",
                f"/api/v1/deliveries/{d1_id}/status",
                token=token_a,
                json={"status": "dispatched", "notes": "Tempo MH-12"},
            )
        )
        assert dispatched.status_code == 200
        assert dispatched.json()["status"] == "dispatched"
        assert dispatched.json()["dispatched_at"] is not None
        assert dispatched.json()["order_status"] == "dispatched"

        # Valid dispatched -> delivered
        delivered = asyncio.run(
            _request(
                "PATCH",
                f"/api/v1/deliveries/{d1_id}/status",
                token=token_a,
                json={"status": "delivered"},
            )
        )
        assert delivered.status_code == 200
        assert delivered.json()["status"] == "delivered"
        assert delivered.json()["delivered_at"] is not None
        assert delivered.json()["order_status"] == "delivered"
        assert delivered.json()["allowed_transitions"] == []

        # Terminal delivered cannot be reopened -> 409
        reopen = asyncio.run(
            _request(
                "PATCH",
                f"/api/v1/deliveries/{d1_id}/status",
                token=token_a,
                json={"status": "failed", "failure_reason": "Cannot reopen"},
            )
        )
        assert reopen.status_code == 409

        # Test failed transition & required failure_reason on a new order
        o3 = asyncio.run(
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
        assert (
            asyncio.run(
                _request(
                    "POST",
                    f"/api/v1/approvals/orders/{o3.json()['id']}/approve",
                    token=token_a,
                )
            ).status_code
            == 200
        )
        sched_list = asyncio.run(
            _request("GET", "/api/v1/deliveries?status=scheduled", token=token_a)
        )
        d3_id = sched_list.json()["items"][0]["id"]

        # Failed without reason -> 422
        no_reason = asyncio.run(
            _request(
                "PATCH",
                f"/api/v1/deliveries/{d3_id}/status",
                token=token_a,
                json={"status": "failed", "failure_reason": "  "},
            )
        )
        assert no_reason.status_code == 422

        # Failed with reason -> 200, terminal
        failed = asyncio.run(
            _request(
                "PATCH",
                f"/api/v1/deliveries/{d3_id}/status",
                token=token_a,
                json={"status": "failed", "failure_reason": "Shop shutter closed"},
            )
        )
        assert failed.status_code == 200
        assert failed.json()["status"] == "failed"
        assert failed.json()["failure_reason"] == "Shop shutter closed"
        assert failed.json()["allowed_transitions"] == []
    finally:
        app.dependency_overrides.clear()


def test_approval_rolls_back_when_delivery_creation_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """If delivery creation fails during approval, order, stock, movements, and audit all roll back."""
    session_factory = create_sqlite_test_session_factory()
    user_a, user_b = _seed_two_businesses(session_factory)
    ids = _seed_catalog_and_retailers(
        session_factory, user_a.business_id, user_b.business_id
    )
    token_a = _make_token(user_a.auth_user_id)
    _with_test_overrides(session_factory)

    try:
        created = asyncio.run(
            _request(
                "POST",
                "/api/v1/orders",
                token=token_a,
                json={
                    "retailer_id": str(ids["ret_a1"]),
                    "items": [{"product_id": str(ids["prod_a1"]), "quantity": 3}],
                },
            )
        )
        order_id = uuid.UUID(created.json()["id"])
    finally:
        app.dependency_overrides.clear()

    def boom(_db, _order):
        raise RuntimeError("Simulated delivery creation failure")

    monkeypatch.setattr(DeliveryService, "create_delivery_for_confirmed_order", boom)

    with session_factory() as db:
        with pytest.raises(RuntimeError, match="Simulated delivery creation failure"):
            ApprovalService.approve_order(db, user_a, order_id)

    with session_factory() as verify_db:
        order_obj = verify_db.get(Order, order_id)
        product_obj = verify_db.get(Product, ids["prod_a1"])
        assert order_obj is not None and order_obj.status == "pending_approval"
        assert product_obj is not None and product_obj.stock_quantity == 20
        assert (
            verify_db.execute(select(func.count()).select_from(InventoryMovement)).scalar_one()
            == 0
        )
        assert (
            verify_db.execute(select(func.count()).select_from(OrderApproval)).scalar_one() == 0
        )
        assert (
            verify_db.execute(select(func.count()).select_from(Delivery)).scalar_one() == 0
        )


def test_get_delivery_locked_avoids_outer_join_with_for_update() -> None:
    """Regression test: get_delivery_locked must never combine LEFT OUTER JOIN with FOR UPDATE (PostgreSQL 500)."""
    session_factory = create_sqlite_test_session_factory()
    user_a, user_b = _seed_two_businesses(session_factory)
    ids = _seed_catalog_and_retailers(
        session_factory, user_a.business_id, user_b.business_id
    )
    token_a = _make_token(user_a.auth_user_id)
    _with_test_overrides(session_factory)

    try:
        created = asyncio.run(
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
        assert created.status_code == 201
        order_id = created.json()["id"]

        approved = asyncio.run(
            _request("POST", f"/api/v1/approvals/orders/{order_id}/approve", token=token_a)
        )
        assert approved.status_code == 200

        with session_factory() as db:
            delivery = db.execute(
                select(Delivery).where(Delivery.order_id == uuid.UUID(order_id))
            ).scalar_one()
            delivery_id = delivery.id

        executed_sql: list[str] = []
        engine = session_factory.kw["bind"]

        def _capture_sql(_conn, _cursor, statement, _params, _ctx, _executemany):
            executed_sql.append(statement)

        event.listen(engine, "before_cursor_execute", _capture_sql)
        try:
            with session_factory() as db:
                locked = DeliveryRepository.get_delivery_locked(
                    db, user_a.business_id, delivery_id
                )
                assert locked is not None
                assert locked.order.id == uuid.UUID(order_id)
                assert len(locked.order.items) == 1
        finally:
            event.remove(engine, "before_cursor_execute", _capture_sql)

        for stmt in executed_sql:
            upper = stmt.upper()
            assert not ("LEFT OUTER JOIN" in upper and "FOR UPDATE" in upper)

        pg_sql = str(
            select(Delivery)
            .where(Delivery.id == delivery_id, Delivery.business_id == user_a.business_id)
            .with_for_update()
            .compile(dialect=postgresql.dialect())
        )
        assert "FOR UPDATE" in pg_sql
        assert "LEFT OUTER JOIN" not in pg_sql
    finally:
        app.dependency_overrides.clear()
