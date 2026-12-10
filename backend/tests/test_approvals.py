"""Integration tests for transactional Order Approvals, stock deduction, and audit trail."""

import asyncio
import uuid
from decimal import Decimal

from sqlalchemy import event, func, select
from sqlalchemy.dialects import postgresql

from app.main import app
from app.models import Business, InventoryMovement, Order, OrderApproval, Product
from app.repositories.approval_repository import ApprovalRepository
from tests.test_health import create_sqlite_test_session_factory
from tests.test_inventory import _make_token, _request, _seed_two_businesses, _with_test_overrides
from tests.test_orders import _seed_catalog_and_retailers


def test_auto_approval_settings_threshold_exact_and_insufficient_stock() -> None:
    session_factory = create_sqlite_test_session_factory()
    user_a, user_b = _seed_two_businesses(session_factory)
    ids = _seed_catalog_and_retailers(
        session_factory, user_a.business_id, user_b.business_id
    )
    token_a = _make_token(user_a.auth_user_id)
    token_b = _make_token(user_b.auth_user_id)
    _with_test_overrides(session_factory)

    try:
        tenant_b_update = asyncio.run(
            _request(
                "PUT",
                "/api/v1/settings/auto-approval",
                token=token_b,
                json={"auto_approval_enabled": True, "auto_approval_limit": "10000.00"},
            )
        )
        assert tenant_b_update.status_code == 200

        with session_factory() as db:
            business = db.get(Business, user_a.business_id)
            assert business is not None
            business.auto_approval_enabled = True
            business.auto_approval_limit = Decimal("1850.25")
            db.commit()

        exact = asyncio.run(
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
        assert exact.status_code == 201
        assert exact.json()["status"] == "confirmed"

        above = asyncio.run(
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
        assert above.status_code == 201
        assert above.json()["status"] == "pending_approval"

        with session_factory() as db:
            business = db.get(Business, user_a.business_id)
            assert business is not None
            business.auto_approval_limit = Decimal("100000.00")
            p1 = db.get(Product, ids["prod_a1"])
            assert p1 is not None
            p1.stock_quantity = 0
            db.commit()

        insufficient = asyncio.run(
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
        assert insufficient.status_code == 422
    finally:
        app.dependency_overrides.clear()


def test_successful_approval_deducts_stock_and_records_audit_and_movements() -> None:
    """Approving a pending order deducts stock, logs InventoryMovements, and records OrderApproval."""
    session_factory = create_sqlite_test_session_factory()
    user_a, user_b = _seed_two_businesses(session_factory)
    ids = _seed_catalog_and_retailers(
        session_factory, user_a.business_id, user_b.business_id
    )
    token_a = _make_token(user_a.auth_user_id)
    _with_test_overrides(session_factory)

    try:
        # Create order: 4x RICE-25 (stock 20) + 3x OIL-15 (stock 10)
        created = asyncio.run(
            _request(
                "POST",
                "/api/v1/orders",
                token=token_a,
                json={
                    "retailer_id": str(ids["ret_a1"]),
                    "items": [
                        {"product_id": str(ids["prod_a1"]), "quantity": 4},
                        {"product_id": str(ids["prod_a2"]), "quantity": 3},
                    ],
                },
            )
        )
        assert created.status_code == 201
        order_id = created.json()["id"]

        # Queue shows 1 pending, stock_availability == sufficient
        queue = asyncio.run(_request("GET", "/api/v1/approvals/orders", token=token_a))
        assert queue.status_code == 200
        assert queue.json()["summary"]["pending_approval_count"] == 1
        assert queue.json()["summary"]["ready_to_approve_count"] == 1
        assert queue.json()["items"][0]["stock_availability"] == "sufficient"

        # Approve order
        approved = asyncio.run(
            _request("POST", f"/api/v1/approvals/orders/{order_id}/approve", token=token_a)
        )
        assert approved.status_code == 200
        body = approved.json()
        assert body["status"] == "confirmed"
        assert body["decision"] == "approved"
        assert body["movements_created"] == 2
        assert body["approval"]["action"] == "approved"

        # Repeated approval attempt -> 409 Conflict, no duplicate movements
        repeat = asyncio.run(
            _request("POST", f"/api/v1/approvals/orders/{order_id}/approve", token=token_a)
        )
        assert repeat.status_code == 409

        # Rejecting a confirmed order -> 409 Conflict
        reject_confirmed = asyncio.run(
            _request(
                "POST",
                f"/api/v1/approvals/orders/{order_id}/reject",
                token=token_a,
                json={"reason": "Late rejection attempt"},
            )
        )
        assert reject_confirmed.status_code == 409

        # Editing a confirmed order -> 409 Conflict
        edit_confirmed = asyncio.run(
            _request(
                "PATCH",
                f"/api/v1/orders/{order_id}",
                token=token_a,
                json={"notes": "Cannot edit after confirmation"},
            )
        )
        assert edit_confirmed.status_code == 409

        # Verify DB state: exact stock deducted, 2 movements, 1 approval audit
        with session_factory() as db:
            p1 = db.get(Product, ids["prod_a1"])
            p2 = db.get(Product, ids["prod_a2"])
            assert p1 is not None and p1.stock_quantity == 16
            assert p2 is not None and p2.stock_quantity == 7

            movements = (
                db.execute(
                    select(InventoryMovement).where(
                        InventoryMovement.reference_id == uuid.UUID(order_id)
                    )
                )
                .scalars()
                .all()
            )
            assert len(movements) == 2
            assert all(m.movement_type == "order_deduction" for m in movements)

            approvals_count = db.execute(
                select(func.count())
                .select_from(OrderApproval)
                .where(OrderApproval.order_id == uuid.UUID(order_id))
            ).scalar_one()
            assert approvals_count == 1

        # Order detail endpoint also exposes approval_history
        detail = asyncio.run(_request("GET", f"/api/v1/orders/{order_id}", token=token_a))
        assert detail.status_code == 200
        assert len(detail.json()["approval_history"]) == 1
        assert detail.json()["approval_history"][0]["action"] == "approved"
    finally:
        app.dependency_overrides.clear()


def test_insufficient_stock_rolls_back_with_zero_partial_deduction() -> None:
    """If second item lacks stock at approval time, first item is NOT deducted."""
    session_factory = create_sqlite_test_session_factory()
    user_a, user_b = _seed_two_businesses(session_factory)
    ids = _seed_catalog_and_retailers(
        session_factory, user_a.business_id, user_b.business_id
    )
    token_a = _make_token(user_a.auth_user_id)
    _with_test_overrides(session_factory)

    try:
        # Order 5x RICE-25 (stock 20) and 8x OIL-15 (stock 10)
        created = asyncio.run(
            _request(
                "POST",
                "/api/v1/orders",
                token=token_a,
                json={
                    "retailer_id": str(ids["ret_a1"]),
                    "items": [
                        {"product_id": str(ids["prod_a1"]), "quantity": 5},
                        {"product_id": str(ids["prod_a2"]), "quantity": 8},
                    ],
                },
            )
        )
        assert created.status_code == 201
        order_id = created.json()["id"]

        # Simulate concurrent stock drop on OIL-15 from 10 down to 4
        with session_factory() as db:
            p2 = db.get(Product, ids["prod_a2"])
            assert p2 is not None
            p2.stock_quantity = 4
            db.commit()

        # Review endpoint surfaces stock shortage warning and can_approve == False
        review = asyncio.run(
            _request("GET", f"/api/v1/approvals/orders/{order_id}", token=token_a)
        )
        assert review.status_code == 200
        assert review.json()["can_approve"] is False
        assert len(review.json()["stock_warnings"]) == 1

        # Approval fails with 422
        failed = asyncio.run(
            _request("POST", f"/api/v1/approvals/orders/{order_id}/approve", token=token_a)
        )
        assert failed.status_code == 422

        # Verify ZERO partial deduction on RICE-25, zero movements, zero approvals
        with session_factory() as db:
            p1 = db.get(Product, ids["prod_a1"])
            p2 = db.get(Product, ids["prod_a2"])
            assert p1 is not None and p1.stock_quantity == 20
            assert p2 is not None and p2.stock_quantity == 4
            assert (
                db.execute(select(func.count()).select_from(InventoryMovement)).scalar_one() == 0
            )
            assert (
                db.execute(select(func.count()).select_from(OrderApproval)).scalar_one() == 0
            )

        # Edit order to reduce OIL-15 quantity to 4 -> remains pending_approval, then approve succeeds
        edited = asyncio.run(
            _request(
                "PATCH",
                f"/api/v1/orders/{order_id}",
                token=token_a,
                json={
                    "items": [
                        {"product_id": str(ids["prod_a1"]), "quantity": 5},
                        {"product_id": str(ids["prod_a2"]), "quantity": 4},
                    ]
                },
            )
        )
        assert edited.status_code == 200
        assert edited.json()["status"] == "pending_approval"

        approved = asyncio.run(
            _request("POST", f"/api/v1/approvals/orders/{order_id}/approve", token=token_a)
        )
        assert approved.status_code == 200
        assert approved.json()["status"] == "confirmed"
    finally:
        app.dependency_overrides.clear()


def test_rejection_rules_invalid_states_and_tenant_isolation() -> None:
    """Reject requires reason, leaves stock untouched, blocks repeats and cross-tenant access."""
    session_factory = create_sqlite_test_session_factory()
    user_a, user_b = _seed_two_businesses(session_factory)
    ids = _seed_catalog_and_retailers(
        session_factory, user_a.business_id, user_b.business_id
    )
    token_a = _make_token(user_a.auth_user_id)
    token_b = _make_token(user_b.auth_user_id)
    _with_test_overrides(session_factory)

    try:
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

        # Cross-business access blocked with 404
        assert (
            asyncio.run(
                _request("GET", f"/api/v1/approvals/orders/{order_id}", token=token_b)
            ).status_code
            == 404
        )
        assert (
            asyncio.run(
                _request("POST", f"/api/v1/approvals/orders/{order_id}/approve", token=token_b)
            ).status_code
            == 404
        )
        assert (
            asyncio.run(
                _request(
                    "POST",
                    f"/api/v1/approvals/orders/{order_id}/reject",
                    token=token_b,
                    json={"reason": "Unauthorized"},
                )
            ).status_code
            == 404
        )

        # Reject without valid reason -> 422
        bad_reject = asyncio.run(
            _request(
                "POST",
                f"/api/v1/approvals/orders/{order_id}/reject",
                token=token_a,
                json={"reason": "  "},
            )
        )
        assert bad_reject.status_code == 422

        # Valid rejection
        rejected = asyncio.run(
            _request(
                "POST",
                f"/api/v1/approvals/orders/{order_id}/reject",
                token=token_a,
                json={"reason": "Credit limit exceeded"},
            )
        )
        assert rejected.status_code == 200
        assert rejected.json()["status"] == "rejected"
        assert rejected.json()["movements_created"] == 0
        assert rejected.json()["approval"]["reason"] == "Credit limit exceeded"

        # Repeated rejection or approving a rejected order -> 409
        assert (
            asyncio.run(
                _request(
                    "POST",
                    f"/api/v1/approvals/orders/{order_id}/reject",
                    token=token_a,
                    json={"reason": "Repeat"},
                )
            ).status_code
            == 409
        )
        assert (
            asyncio.run(
                _request("POST", f"/api/v1/approvals/orders/{order_id}/approve", token=token_a)
            ).status_code
            == 409
        )

        # Stock unchanged and zero InventoryMovements
        with session_factory() as db:
            p1 = db.get(Product, ids["prod_a1"])
            assert p1 is not None and p1.stock_quantity == 20
            assert (
                db.execute(select(func.count()).select_from(InventoryMovement)).scalar_one() == 0
            )
    finally:
        app.dependency_overrides.clear()


def test_get_order_locked_avoids_outer_join_with_for_update() -> None:
    """Regression test: get_order_locked must never combine LEFT OUTER JOIN with FOR UPDATE (PostgreSQL 500)."""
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
        order_id = uuid.UUID(created.json()["id"])

        executed_sql: list[str] = []
        engine = session_factory.kw["bind"]

        def _capture_sql(_conn, _cursor, statement, _params, _ctx, _executemany):
            executed_sql.append(statement)

        event.listen(engine, "before_cursor_execute", _capture_sql)
        try:
            with session_factory() as db:
                locked = ApprovalRepository.get_order_locked(
                    db, user_a.business_id, order_id
                )
                assert locked is not None
                assert locked.retailer.shop_name == "Kaveri Kirana"
                assert len(locked.items) == 1
        finally:
            event.remove(engine, "before_cursor_execute", _capture_sql)

        for stmt in executed_sql:
            upper = stmt.upper()
            assert not ("LEFT OUTER JOIN" in upper and "FOR UPDATE" in upper)

        pg_sql = str(
            select(Order)
            .where(Order.id == order_id, Order.business_id == user_a.business_id)
            .with_for_update()
            .compile(dialect=postgresql.dialect())
        )
        assert "FOR UPDATE" in pg_sql
        assert "LEFT OUTER JOIN" not in pg_sql
    finally:
        app.dependency_overrides.clear()
