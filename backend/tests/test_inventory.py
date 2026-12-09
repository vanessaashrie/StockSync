"""Integration tests for the StockSync Inventory API, stock ledger, and tenant isolation."""

import asyncio
import uuid
from decimal import Decimal

import httpx
import jwt
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.main import app
from app.models import Business, BusinessUser, Order, OrderItem, Product, Retailer
from tests.test_health import create_sqlite_test_session_factory

TEST_JWT_SECRET = "test-supabase-jwt-secret-for-unit-tests-only"


def _seed_two_businesses(
    session_factory: sessionmaker[Session],
) -> tuple[BusinessUser, BusinessUser]:
    with session_factory() as db:
        biz_a = Business(name="Alpha Traders", slug=f"alpha-{uuid.uuid4().hex[:6]}")
        biz_b = Business(name="Beta Distributors", slug=f"beta-{uuid.uuid4().hex[:6]}")
        db.add_all([biz_a, biz_b])
        db.flush()

        user_a = BusinessUser(
            business_id=biz_a.id,
            auth_user_id=uuid.uuid4(),
            email="owner@alpha.in",
            full_name="Alpha Owner",
            role="owner",
        )
        user_b = BusinessUser(
            business_id=biz_b.id,
            auth_user_id=uuid.uuid4(),
            email="owner@beta.in",
            full_name="Beta Owner",
            role="owner",
        )
        db.add_all([user_a, user_b])
        db.commit()
        db.refresh(user_a)
        db.refresh(user_b)
        return user_a, user_b


def _make_token(auth_user_id: uuid.UUID) -> str:
    return jwt.encode({"sub": str(auth_user_id)}, TEST_JWT_SECRET, algorithm="HS256")


async def _request(
    method: str,
    path: str,
    *,
    token: str | None = None,
    json: dict | None = None,
) -> httpx.Response:
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.request(method, path, headers=headers, json=json)


def _with_test_overrides(session_factory: sessionmaker[Session]):
    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    def override_get_settings() -> Settings:
        return Settings(supabase_jwt_secret=TEST_JWT_SECRET)

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = override_get_settings


def test_inventory_requires_authentication() -> None:
    """Requests without a Bearer token are rejected with 401."""
    session_factory = create_sqlite_test_session_factory()
    _with_test_overrides(session_factory)
    try:
        res = asyncio.run(_request("GET", "/api/v1/inventory/products"))
        assert res.status_code == 401
    finally:
        app.dependency_overrides.clear()


def test_product_crud_filtering_sorting_and_pagination() -> None:
    """Create, list, filter, sort, paginate, and update products cleanly."""
    session_factory = create_sqlite_test_session_factory()
    user_a, _ = _seed_two_businesses(session_factory)
    token_a = _make_token(user_a.auth_user_id)
    _with_test_overrides(session_factory)

    try:
        # Empty state
        empty_res = asyncio.run(_request("GET", "/api/v1/inventory/products", token=token_a))
        assert empty_res.status_code == 200
        assert empty_res.json()["items"] == []
        assert empty_res.json()["total"] == 0

        # Create 3 products across statuses
        p1 = asyncio.run(
            _request(
                "POST",
                "/api/v1/inventory/products",
                token=token_a,
                json={
                    "name": "Basmati Rice 25kg",
                    "sku": "rice-25kg",
                    "category": "Grains",
                    "unit": "bag",
                    "purchase_price": "1650.00",
                    "selling_price": "1850.50",
                    "stock_quantity": 25,
                    "minimum_stock_level": 10,
                },
            )
        )
        assert p1.status_code == 201
        assert p1.json()["sku"] == "RICE-25KG"
        assert p1.json()["stock_status"] == "in_stock"

        p2 = asyncio.run(
            _request(
                "POST",
                "/api/v1/inventory/products",
                token=token_a,
                json={
                    "name": "Mustard Oil 15L",
                    "sku": "OIL-15L",
                    "category": "Oils",
                    "unit": "tin",
                    "purchase_price": "2100.00",
                    "selling_price": "2390.00",
                    "stock_quantity": 4,
                    "minimum_stock_level": 5,
                },
            )
        )
        assert p2.status_code == 201
        assert p2.json()["stock_status"] == "low_stock"

        p3 = asyncio.run(
            _request(
                "POST",
                "/api/v1/inventory/products",
                token=token_a,
                json={
                    "name": "Toor Dal 50kg",
                    "sku": "DAL-50KG",
                    "category": "Grains",
                    "unit": "bag",
                    "purchase_price": "5200.00",
                    "selling_price": "5700.00",
                    "stock_quantity": 0,
                    "minimum_stock_level": 5,
                },
            )
        )
        assert p3.status_code == 201
        assert p3.json()["stock_status"] == "out_of_stock"

        # Filter by category & status
        filtered = asyncio.run(
            _request(
                "GET",
                "/api/v1/inventory/products?category=Grains&stock_status=in_stock",
                token=token_a,
            )
        )
        assert filtered.status_code == 200
        assert filtered.json()["total"] == 1
        assert filtered.json()["items"][0]["sku"] == "RICE-25KG"
        assert filtered.json()["summary"]["low_stock_count"] == 1
        assert filtered.json()["summary"]["out_of_stock_count"] == 1

        # Pagination + sorting
        paged = asyncio.run(
            _request(
                "GET",
                "/api/v1/inventory/products?sort_by=selling_price&sort_order=asc&page=2&page_size=2",
                token=token_a,
            )
        )
        assert paged.status_code == 200
        assert paged.json()["total"] == 3
        assert paged.json()["total_pages"] == 2
        assert len(paged.json()["items"]) == 1
        assert paged.json()["items"][0]["sku"] == "DAL-50KG"

        # Edit product metadata
        product_id = p1.json()["id"]
        patched = asyncio.run(
            _request(
                "PATCH",
                f"/api/v1/inventory/products/{product_id}",
                token=token_a,
                json={"selling_price": "1925.00", "minimum_stock_level": 12},
            )
        )
        assert patched.status_code == 200
        assert patched.json()["selling_price"] == "1925.00"
        assert patched.json()["minimum_stock_level"] == 12
    finally:
        app.dependency_overrides.clear()


def test_duplicate_sku_and_multi_tenant_isolation() -> None:
    """Duplicate SKU fails within one business, succeeds across businesses, and isolates data."""
    session_factory = create_sqlite_test_session_factory()
    user_a, user_b = _seed_two_businesses(session_factory)
    token_a = _make_token(user_a.auth_user_id)
    token_b = _make_token(user_b.auth_user_id)
    _with_test_overrides(session_factory)

    try:
        payload = {
            "name": "Sugar 50kg",
            "sku": "SUGAR-50",
            "category": "Staples",
            "unit": "bag",
            "purchase_price": "1800.00",
            "selling_price": "1980.00",
            "stock_quantity": 10,
            "minimum_stock_level": 2,
        }
        res_a = asyncio.run(_request("POST", "/api/v1/inventory/products", token=token_a, json=payload))
        assert res_a.status_code == 201
        product_a_id = res_a.json()["id"]

        # Duplicate SKU in same business -> 409
        dup = asyncio.run(_request("POST", "/api/v1/inventory/products", token=token_a, json=payload))
        assert dup.status_code == 409

        # Same SKU in business B -> 201
        res_b = asyncio.run(_request("POST", "/api/v1/inventory/products", token=token_b, json=payload))
        assert res_b.status_code == 201

        # Business B cannot read, update, adjust, or delete Business A's product
        assert (
            asyncio.run(
                _request("GET", f"/api/v1/inventory/products/{product_a_id}", token=token_b)
            ).status_code
            == 404
        )
        assert (
            asyncio.run(
                _request(
                    "PATCH",
                    f"/api/v1/inventory/products/{product_a_id}",
                    token=token_b,
                    json={"name": "Hijacked"},
                )
            ).status_code
            == 404
        )
        assert (
            asyncio.run(
                _request(
                    "POST",
                    f"/api/v1/inventory/products/{product_a_id}/adjust-stock",
                    token=token_b,
                    json={"movement_type": "stock_out", "quantity": 1, "reason": "Unauthorized"},
                )
            ).status_code
            == 404
        )
        assert (
            asyncio.run(
                _request("DELETE", f"/api/v1/inventory/products/{product_a_id}", token=token_b)
            ).status_code
            == 404
        )
    finally:
        app.dependency_overrides.clear()


def test_stock_adjustments_negative_prevention_and_delete_safeguards() -> None:
    """Stock adjustments record history, block negative stock, and guard deletion."""
    session_factory = create_sqlite_test_session_factory()
    user_a, _ = _seed_two_businesses(session_factory)
    token_a = _make_token(user_a.auth_user_id)
    _with_test_overrides(session_factory)

    try:
        created = asyncio.run(
            _request(
                "POST",
                "/api/v1/inventory/products",
                token=token_a,
                json={
                    "name": "Tea Pack 1kg",
                    "sku": "TEA-1KG",
                    "category": "Beverages",
                    "unit": "pack",
                    "purchase_price": "320.00",
                    "selling_price": "390.00",
                    "stock_quantity": 5,
                    "minimum_stock_level": 3,
                },
            )
        )
        assert created.status_code == 201
        product_id = created.json()["id"]

        # Stock-in (+10 -> 15)
        stock_in = asyncio.run(
            _request(
                "POST",
                f"/api/v1/inventory/products/{product_id}/adjust-stock",
                token=token_a,
                json={"movement_type": "stock_in", "quantity": 10, "reason": "Supplier invoice #101"},
            )
        )
        assert stock_in.status_code == 200
        assert stock_in.json()["product"]["stock_quantity"] == 15
        assert stock_in.json()["movement"]["previous_stock"] == 5
        assert stock_in.json()["movement"]["new_stock"] == 15

        # Negative stock attempt (-20 -> rejected 422)
        bad_out = asyncio.run(
            _request(
                "POST",
                f"/api/v1/inventory/products/{product_id}/adjust-stock",
                token=token_a,
                json={"movement_type": "stock_out", "quantity": 20, "reason": "Excess deduction"},
            )
        )
        assert bad_out.status_code == 422

        # Delete blocked while stock > 0 -> 409
        del_with_stock = asyncio.run(
            _request("DELETE", f"/api/v1/inventory/products/{product_id}", token=token_a)
        )
        assert del_with_stock.status_code == 409

        # Stock-out to 0 -> out_of_stock
        stock_out = asyncio.run(
            _request(
                "POST",
                f"/api/v1/inventory/products/{product_id}/adjust-stock",
                token=token_a,
                json={"movement_type": "stock_out", "quantity": 15, "reason": "Damaged batch write-off"},
            )
        )
        assert stock_out.status_code == 200
        assert stock_out.json()["product"]["stock_quantity"] == 0
        assert stock_out.json()["product"]["stock_status"] == "out_of_stock"

        # Movement history should have 3 entries (initial_stock, stock_in, stock_out)
        history = asyncio.run(
            _request("GET", f"/api/v1/inventory/products/{product_id}/movements", token=token_a)
        )
        assert history.status_code == 200
        assert history.json()["total"] == 3

        # Delete succeeds when stock == 0 and no order references exist
        deleted = asyncio.run(
            _request("DELETE", f"/api/v1/inventory/products/{product_id}", token=token_a)
        )
        assert deleted.status_code == 204
    finally:
        app.dependency_overrides.clear()


def test_delete_blocked_when_product_referenced_by_order() -> None:
    """Deleting a zero-stock product referenced by an order is blocked with 409."""
    session_factory = create_sqlite_test_session_factory()
    user_a, _ = _seed_two_businesses(session_factory)
    token_a = _make_token(user_a.auth_user_id)

    with session_factory() as db:
        product = Product(
            business_id=user_a.business_id,
            sku="ATT-10KG",
            name="Wheat Atta 10kg",
            unit="bag",
            purchase_price=Decimal("340.00"),
            selling_price=Decimal("395.00"),
            stock_quantity=0,
            minimum_stock_level=2,
        )
        retailer = Retailer(
            business_id=user_a.business_id,
            shop_name="Gopal Store",
            owner_name="Gopal Verma",
            phone_number="+919900112233",
        )
        db.add_all([product, retailer])
        db.flush()

        order = Order(
            business_id=user_a.business_id,
            retailer_id=retailer.id,
            order_number="ORD-9001",
            subtotal_amount=Decimal("395.00"),
            total_amount=Decimal("395.00"),
        )
        db.add(order)
        db.flush()

        db.add(
            OrderItem(
                business_id=user_a.business_id,
                order_id=order.id,
                product_id=product.id,
                product_name_snapshot=product.name,
                sku_snapshot=product.sku,
                quantity=1,
                unit_price=product.selling_price,
                line_total=Decimal("395.00"),
            )
        )
        db.commit()
        product_id = product.id

    _with_test_overrides(session_factory)
    try:
        res = asyncio.run(
            _request("DELETE", f"/api/v1/inventory/products/{product_id}", token=token_a)
        )
        assert res.status_code == 409
    finally:
        app.dependency_overrides.clear()
