"""Tests for health endpoint and initial ORM model constraints."""

import asyncio
import uuid
from decimal import Decimal

import httpx
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.models import Business, Order, OrderItem, Product, Retailer


def create_sqlite_test_session_factory() -> sessionmaker[Session]:
    """Build an in-memory SQLite engine with foreign key enforcement enabled."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    return sessionmaker(autocommit=False, autoflush=False, bind=engine, class_=Session)


def test_health_endpoint_with_connected_db() -> None:
    """Health endpoint returns ok and connected when database responds."""
    session_factory = create_sqlite_test_session_factory()

    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    async def call_health() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.get("/api/v1/health")

    app.dependency_overrides[get_db] = override_get_db
    try:
        response = asyncio.run(call_health())
        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] == "ok"
        assert payload["database"] == "connected"
        assert payload["service"] == "StockSync API"
    finally:
        app.dependency_overrides.clear()


def test_product_prevents_negative_stock() -> None:
    """Database check constraint rejects negative stock quantities."""
    session_factory = create_sqlite_test_session_factory()
    with session_factory() as db:
        business = Business(name="Shree Wholesale", slug="shree-wholesale")
        db.add(business)
        db.flush()

        bad_product = Product(
            business_id=business.id,
            sku="RICE-25KG",
            name="Basmati Rice 25kg",
            unit="bag",
            purchase_price=Decimal("1650.00"),
            selling_price=Decimal("1850.00"),
            stock_quantity=-5,
        )
        db.add(bad_product)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()


def test_order_and_items_persist_with_business_isolation() -> None:
    """Orders and order items enforce tenant FKs and default to pending_approval."""
    session_factory = create_sqlite_test_session_factory()
    with session_factory() as db:
        business = Business(name="Patel Traders", slug=f"patel-{uuid.uuid4().hex[:6]}")
        db.add(business)
        db.flush()

        product = Product(
            business_id=business.id,
            sku="OIL-15L",
            name="Groundnut Oil 15L Tin",
            unit="tin",
            purchase_price=Decimal("2200.00"),
            selling_price=Decimal("2450.00"),
            stock_quantity=40,
            minimum_stock_level=10,
        )
        retailer = Retailer(
            business_id=business.id,
            shop_name="Ramesh Kirana",
            owner_name="Ramesh Patel",
            phone_number="+919876543210",
        )
        db.add_all([product, retailer])
        db.flush()

        order = Order(
            business_id=business.id,
            retailer_id=retailer.id,
            order_number="ORD-0001",
            subtotal_amount=Decimal("4900.00"),
            total_amount=Decimal("4900.00"),
        )
        db.add(order)
        db.flush()

        item = OrderItem(
            business_id=business.id,
            order_id=order.id,
            product_id=product.id,
            product_name_snapshot=product.name,
            sku_snapshot=product.sku,
            quantity=2,
            unit_price=product.selling_price,
            line_total=Decimal("4900.00"),
        )
        db.add(item)
        db.commit()

        saved_order = db.get(Order, order.id)
        assert saved_order is not None
        assert saved_order.status == "pending_approval"
        assert len(saved_order.items) == 1
        assert saved_order.items[0].line_total == Decimal("4900.00")
