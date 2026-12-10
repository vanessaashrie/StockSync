"""Integration tests for WhatsApp Cloud API webhook, Groq extraction, and simulation."""

import asyncio
from decimal import Decimal
import hashlib
import hmac
import json
from types import SimpleNamespace
import uuid

import httpx
import pytest

from app.core.config import Settings, get_settings
from app.integrations.groq_whatsapp_extractor import (
    GroqWhatsAppExtractor,
    get_groq_whatsapp_extractor,
)
from app.main import app
from app.models import Business, Delivery, InventoryMovement, Order, Product, Retailer, WhatsAppMessage
from tests.test_health import create_sqlite_test_session_factory
from tests.test_inventory import (
    TEST_JWT_SECRET,
    _make_token,
    _request,
    _seed_two_businesses,
    _with_test_overrides,
)
from tests.test_orders import _seed_catalog_and_retailers

TEST_APP_SECRET = "test-meta-app-secret-12345"
TEST_VERIFY_TOKEN = "test-meta-verify-token"


def _sign_payload(raw_body: bytes, secret: str = TEST_APP_SECRET) -> str:
    digest = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def _make_mock_groq_extractor(responses: list[str]):
    """Mock groq.Groq so chat.completions.create returns scripted JSON strings."""
    queue = list(responses)
    captured_models: list[str] = []

    class FakeCompletions:
        def create(self, **kwargs):
            captured_models.append(kwargs["model"])
            content = queue.pop(0)
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
            )

    class FakeChat:
        def __init__(self):
            self.completions = FakeCompletions()

    class FakeGroq:
        def __init__(self, *, api_key, timeout=None):
            self.chat = FakeChat()

    return FakeGroq, captured_models


def _webhook_payload(
    *,
    phone_number_id: str,
    wa_message_id: str,
    sender_phone: str,
    body_text: str,
) -> dict:
    return {
        "object": "whatsapp_business_account",
        "entry": [
            {
                "id": "waba-1",
                "changes": [
                    {
                        "field": "messages",
                        "value": {
                            "messaging_product": "whatsapp",
                            "metadata": {"phone_number_id": phone_number_id},
                            "messages": [
                                {
                                    "from": sender_phone,
                                    "id": wa_message_id,
                                    "timestamp": "1733770000",
                                    "type": "text",
                                    "text": {"body": body_text},
                                }
                            ],
                        },
                    }
                ],
            }
        ],
    }


def test_webhook_verification_and_signature_security() -> None:
    """GET challenge validates verify token; POST requires valid X-Hub-Signature-256."""
    session_factory = create_sqlite_test_session_factory()
    _with_test_overrides(session_factory)
    app.dependency_overrides[get_settings] = lambda: Settings(
        whatsapp_verify_token=TEST_VERIFY_TOKEN,
        whatsapp_app_secret=TEST_APP_SECRET,
    )

    try:
        # 1. Valid GET challenge
        ok = asyncio.run(
            _request(
                "GET",
                f"/api/v1/whatsapp/webhook?hub.mode=subscribe&hub.verify_token={TEST_VERIFY_TOKEN}&hub.challenge=98765",
            )
        )
        assert ok.status_code == 200
        assert ok.text == "98765"

        # 2. Invalid GET token -> 401
        bad_token = asyncio.run(
            _request(
                "GET",
                "/api/v1/whatsapp/webhook?hub.mode=subscribe&hub.verify_token=wrong&hub.challenge=98765",
            )
        )
        assert bad_token.status_code == 401

        # 3. Missing or invalid X-Hub-Signature-256 on POST -> 401
        raw = json.dumps({"entry": []}).encode("utf-8")
        missing_sig = asyncio.run(
            _post_raw("/api/v1/whatsapp/webhook", raw, headers={})
        )
        assert missing_sig.status_code == 401

        bad_sig = asyncio.run(
            _post_raw(
                "/api/v1/whatsapp/webhook",
                raw,
                headers={"X-Hub-Signature-256": "sha256=deadbeef"},
            )
        )
        assert bad_sig.status_code == 401

        # 4. Missing WHATSAPP_APP_SECRET -> 503 (never silently accepts unsigned payloads)
        app.dependency_overrides[get_settings] = lambda: Settings(
            whatsapp_verify_token=TEST_VERIFY_TOKEN,
            whatsapp_app_secret=None,
        )
        unconfigured = asyncio.run(
            _post_raw(
                "/api/v1/whatsapp/webhook",
                raw,
                headers={"X-Hub-Signature-256": _sign_payload(raw)},
            )
        )
        assert unconfigured.status_code == 503
    finally:
        app.dependency_overrides.clear()


async def _post_raw(path: str, content: bytes, *, headers: dict[str, str]) -> httpx.Response:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.post(path, content=content, headers=headers)


def test_whatsapp_webhook_order_draft_idempotency_and_status_callbacks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Valid signed webhook creates pending_approval order without deducting stock, deduplicates retries, and separates statuses."""
    session_factory = create_sqlite_test_session_factory()
    user_a, user_b = _seed_two_businesses(session_factory)
    ids = _seed_catalog_and_retailers(
        session_factory, user_a.business_id, user_b.business_id
    )

    with session_factory() as db:
        biz_a = db.get(Business, user_a.business_id)
        assert biz_a is not None
        biz_a.whatsapp_phone_number_id = "wa-phone-alpha"
        db.commit()

        ret_a1 = db.get(Retailer, ids["ret_a1"])
        prod_a1 = db.get(Product, ids["prod_a1"])
        assert ret_a1 is not None and prod_a1 is not None
        ret_a1_phone = ret_a1.phone_number  # +919876543210
        initial_stock = prod_a1.stock_quantity

    FakeGroq, captured_models = _make_mock_groq_extractor(
        [
            json.dumps(
                {
                    "items": [{"product_query": "RICE-25", "quantity": 2}],
                    "requested_delivery_date": None,
                    "notes": "Deliver before evening",
                    "needs_clarification": False,
                    "clarification_reason": None,
                }
            )
        ]
    )
    monkeypatch.setattr("app.integrations.groq_whatsapp_extractor.Groq", FakeGroq)

    custom_settings = Settings(
        whatsapp_app_secret=TEST_APP_SECRET,
        groq_api_key="gsk_FakeKeyForUnitTestOnly123456789012345",
        groq_model="llama-3.3-70b-versatile",
    )
    _with_test_overrides(session_factory)
    app.dependency_overrides[get_settings] = lambda: custom_settings
    app.dependency_overrides[get_groq_whatsapp_extractor] = lambda: GroqWhatsAppExtractor(
        custom_settings
    )

    try:
        # 1. Status callback only -> counted, zero orders created
        status_raw = json.dumps(
            {
                "entry": [
                    {
                        "changes": [
                            {
                                "value": {
                                    "metadata": {"phone_number_id": "wa-phone-alpha"},
                                    "statuses": [{"id": "wamid.status1", "status": "delivered"}],
                                }
                            }
                        ]
                    }
                ]
            }
        ).encode("utf-8")
        status_res = asyncio.run(
            _post_raw(
                "/api/v1/whatsapp/webhook",
                status_raw,
                headers={"X-Hub-Signature-256": _sign_payload(status_raw)},
            )
        )
        assert status_res.status_code == 200
        assert status_res.json()["status_callbacks_count"] == 1
        assert status_res.json()["processed_messages"] == []

        # 2. Valid incoming WhatsApp order message (using 91... format to verify normalization)
        sender_no_plus = ret_a1_phone.lstrip("+")
        msg_raw = json.dumps(
            _webhook_payload(
                phone_number_id="wa-phone-alpha",
                wa_message_id="wamid.order.1",
                sender_phone=sender_no_plus,
                body_text="Bhaiya 2 bag RICE-25KG bhej dena sham tak",
            )
        ).encode("utf-8")
        res = asyncio.run(
            _post_raw(
                "/api/v1/whatsapp/webhook",
                msg_raw,
                headers={"X-Hub-Signature-256": _sign_payload(msg_raw)},
            )
        )
        assert res.status_code == 200
        body = res.json()
        assert len(body["processed_messages"]) == 1
        proc = body["processed_messages"][0]
        assert proc["processing_status"] == "order_created"
        assert proc["is_simulated"] is False
        assert proc["duplicate"] is False
        assert proc["order_id"] is not None
        assert captured_models == ["llama-3.3-70b-versatile"]

        # Verify DB state: pending_approval, source=whatsapp, zero stock deduction
        with session_factory() as db:
            order = db.get(Order, uuid.UUID(proc["order_id"]))
            prod_after = db.get(Product, ids["prod_a1"])
            movements = db.query(InventoryMovement).all()
            assert order is not None
            assert order.status == "pending_approval"
            assert order.source == "whatsapp"
            assert order.source_message_id == "wamid.order.1"
            assert prod_after is not None and prod_after.stock_quantity == initial_stock
            assert movements == []

        # 3. Duplicate webhook delivery -> idempotent, no second order created
        dup_res = asyncio.run(
            _post_raw(
                "/api/v1/whatsapp/webhook",
                msg_raw,
                headers={"X-Hub-Signature-256": _sign_payload(msg_raw)},
            )
        )
        assert dup_res.status_code == 200
        dup_proc = dup_res.json()["processed_messages"][0]
        assert dup_proc["duplicate"] is True
        assert dup_proc["order_id"] == proc["order_id"]

        with session_factory() as db:
            assert db.query(Order).count() == 1
            assert db.query(WhatsAppMessage).count() == 1
    finally:
        app.dependency_overrides.clear()


def test_whatsapp_edge_cases_isolation_and_simulation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Tests unknown retailer, ambiguous product, insufficient stock, tenant isolation, and simulation."""
    session_factory = create_sqlite_test_session_factory()
    user_a, user_b = _seed_two_businesses(session_factory)
    ids = _seed_catalog_and_retailers(
        session_factory, user_a.business_id, user_b.business_id
    )
    token_a = _make_token(user_a.auth_user_id)
    token_b = _make_token(user_b.auth_user_id)

    with session_factory() as db:
        # Add a second Rice product so searching "Rice" is ambiguous
        db.add(
            Product(
                business_id=user_a.business_id,
                name="Basmati Rice 10kg",
                sku="RICE-10KG",
                category="Grains",
                unit="bag",
                purchase_price=900,
                selling_price=1100,
                stock_quantity=15,
                minimum_stock_level=3,
            )
        )
        db.commit()
        ret_a1 = db.get(Retailer, ids["ret_a1"])
        assert ret_a1 is not None
        ret_a1_phone = ret_a1.phone_number

    FakeGroq, _ = _make_mock_groq_extractor(
        [
            # 1. Ambiguous "Rice"
            json.dumps(
                {
                    "items": [{"product_query": "Rice", "quantity": 1}],
                    "needs_clarification": False,
                }
            ),
            # 2. Insufficient stock (999 units of RICE-25)
            json.dumps(
                {
                    "items": [{"product_query": "RICE-25", "quantity": 999}],
                    "needs_clarification": False,
                }
            ),
        ]
    )
    monkeypatch.setattr("app.integrations.groq_whatsapp_extractor.Groq", FakeGroq)

    dev_settings = Settings(
        app_env="development",
        supabase_jwt_secret=TEST_JWT_SECRET,
        groq_api_key="gsk_FakeKeyForUnitTestOnly123456789012345",
        groq_model="llama-3.3-70b-versatile",
    )
    _with_test_overrides(session_factory)
    app.dependency_overrides[get_settings] = lambda: dev_settings
    app.dependency_overrides[get_groq_whatsapp_extractor] = lambda: GroqWhatsAppExtractor(
        dev_settings
    )

    try:
        # 1. Simulation requires authentication -> 401
        unauth = asyncio.run(
            _request(
                "POST",
                "/api/v1/whatsapp/simulate",
                json={"sender_phone": ret_a1_phone, "message_text": "2 bags rice"},
            )
        )
        assert unauth.status_code == 401

        # 2. Unknown retailer -> unknown_retailer
        unknown = asyncio.run(
            _request(
                "POST",
                "/api/v1/whatsapp/simulate",
                token=token_a,
                json={"sender_phone": "+919000000000", "message_text": "2 bags rice"},
            )
        )
        assert unknown.status_code == 200
        assert unknown.json()["processing_status"] == "unknown_retailer"
        assert unknown.json()["is_simulated"] is True
        assert unknown.json()["wa_message_id"].startswith("sim-")

        # 3. Cross-business isolation: Business B cannot match Business A's retailer
        cross_biz = asyncio.run(
            _request(
                "POST",
                "/api/v1/whatsapp/simulate",
                token=token_b,
                json={"sender_phone": ret_a1_phone, "message_text": "2 bags rice"},
            )
        )
        assert cross_biz.status_code == 200
        assert cross_biz.json()["processing_status"] == "unknown_retailer"

        # 4. Ambiguous product match -> needs_clarification (no order created)
        ambig = asyncio.run(
            _request(
                "POST",
                "/api/v1/whatsapp/simulate",
                token=token_a,
                json={"sender_phone": ret_a1_phone, "message_text": "Send 1 Rice"},
            )
        )
        assert ambig.status_code == 200
        assert ambig.json()["processing_status"] == "needs_clarification"
        assert "Ambiguous product" in (ambig.json()["clarification_reason"] or "")

        # 5. Insufficient stock -> insufficient_stock (no order created)
        low = asyncio.run(
            _request(
                "POST",
                "/api/v1/whatsapp/simulate",
                token=token_a,
                json={"sender_phone": ret_a1_phone, "message_text": "Send 999 RICE-25KG"},
            )
        )
        assert low.status_code == 200
        assert low.json()["processing_status"] == "insufficient_stock"

        with session_factory() as db:
            assert db.query(Order).count() == 0

        # 6. Production mode disables /simulate -> 403
        app.dependency_overrides[get_settings] = lambda: Settings(
            app_env="production",
            supabase_jwt_secret=TEST_JWT_SECRET,
        )
        prod_blocked = asyncio.run(
            _request(
                "POST",
                "/api/v1/whatsapp/simulate",
                token=token_a,
                json={"sender_phone": ret_a1_phone, "message_text": "1 RICE-25KG"},
            )
        )
        assert prod_blocked.status_code == 403
    finally:
        app.dependency_overrides.clear()


def test_whatsapp_order_approval_integration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """WhatsApp draft enters pending_approval and only deducts stock / creates delivery on approval."""
    session_factory = create_sqlite_test_session_factory()
    user_a, user_b = _seed_two_businesses(session_factory)
    ids = _seed_catalog_and_retailers(
        session_factory, user_a.business_id, user_b.business_id
    )
    token_a = _make_token(user_a.auth_user_id)

    with session_factory() as db:
        ret_a1 = db.get(Retailer, ids["ret_a1"])
        prod_a1 = db.get(Product, ids["prod_a1"])
        assert ret_a1 is not None and prod_a1 is not None
        ret_a1_phone = ret_a1.phone_number
        initial_stock = prod_a1.stock_quantity

    FakeGroq, _ = _make_mock_groq_extractor(
        [
            json.dumps(
                {
                    "items": [{"product_query": "RICE-25", "quantity": 3}],
                    "requested_delivery_date": "2026-12-15",
                    "notes": "Morning delivery",
                    "needs_clarification": False,
                }
            )
        ]
    )
    monkeypatch.setattr("app.integrations.groq_whatsapp_extractor.Groq", FakeGroq)

    dev_settings = Settings(
        app_env="development",
        supabase_jwt_secret=TEST_JWT_SECRET,
        groq_api_key="gsk_FakeKeyForUnitTestOnly123456789012345",
        groq_model="llama-3.3-70b-versatile",
    )
    _with_test_overrides(session_factory)
    app.dependency_overrides[get_settings] = lambda: dev_settings
    app.dependency_overrides[get_groq_whatsapp_extractor] = lambda: GroqWhatsAppExtractor(
        dev_settings
    )

    try:
        sim = asyncio.run(
            _request(
                "POST",
                "/api/v1/whatsapp/simulate",
                token=token_a,
                json={"sender_phone": ret_a1_phone, "message_text": "3 RICE-25"},
            )
        )
        assert sim.status_code == 200
        order_id = sim.json()["order_id"]
        assert order_id is not None

        with session_factory() as db:
            order = db.get(Order, uuid.UUID(order_id))
            prod = db.get(Product, ids["prod_a1"])
            assert order is not None and prod is not None
            assert order.total_amount == Decimal("5550.75")  # 3 * 1850.25 backend price
            assert str(order.requested_delivery_date) == "2026-12-15"
            assert prod.stock_quantity == initial_stock

        approve = asyncio.run(
            _request("POST", f"/api/v1/approvals/orders/{order_id}/approve", token=token_a)
        )
        assert approve.status_code == 200
        assert approve.json()["status"] == "confirmed"

        with session_factory() as db:
            prod_after = db.get(Product, ids["prod_a1"])
            assert prod_after is not None
            assert prod_after.stock_quantity == initial_stock - 3
            assert db.query(InventoryMovement).count() == 1
            assert db.query(Delivery).count() == 1
    finally:
        app.dependency_overrides.clear()


def test_whatsapp_ai_rejects_untrusted_fields_and_allows_retry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """AI returning extra business_id/unit_price is rejected (502) and rolled back for safe retry."""
    session_factory = create_sqlite_test_session_factory()
    user_a, user_b = _seed_two_businesses(session_factory)
    ids = _seed_catalog_and_retailers(
        session_factory, user_a.business_id, user_b.business_id
    )

    with session_factory() as db:
        biz_a = db.get(Business, user_a.business_id)
        assert biz_a is not None
        biz_a.whatsapp_phone_number_id = "wa-phone-retry"
        db.commit()
        ret_a1 = db.get(Retailer, ids["ret_a1"])
        assert ret_a1 is not None
        ret_a1_phone = ret_a1.phone_number

    FakeGroq, _ = _make_mock_groq_extractor(
        [
            # 1. AI attempts to inject business_id and unit_price
            json.dumps(
                {
                    "business_id": str(user_b.business_id),
                    "unit_price": 1.00,
                    "items": [{"product_query": "RICE-25", "quantity": 1}],
                }
            ),
            # 2. Retry returns clean schema
            json.dumps(
                {
                    "items": [{"product_query": "RICE-25", "quantity": 1}],
                    "needs_clarification": False,
                }
            ),
        ]
    )
    monkeypatch.setattr("app.integrations.groq_whatsapp_extractor.Groq", FakeGroq)

    settings = Settings(
        whatsapp_app_secret=TEST_APP_SECRET,
        groq_api_key="gsk_FakeKeyForUnitTestOnly123456789012345",
        groq_model="llama-3.3-70b-versatile",
    )
    _with_test_overrides(session_factory)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_groq_whatsapp_extractor] = lambda: GroqWhatsAppExtractor(
        settings
    )

    try:
        raw = json.dumps(
            _webhook_payload(
                phone_number_id="wa-phone-retry",
                wa_message_id="wamid.retry.1",
                sender_phone=ret_a1_phone,
                body_text="1 RICE-25",
            )
        ).encode("utf-8")

        first = asyncio.run(
            _post_raw(
                "/api/v1/whatsapp/webhook",
                raw,
                headers={"X-Hub-Signature-256": _sign_payload(raw)},
            )
        )
        assert first.status_code == 502

        retry = asyncio.run(
            _post_raw(
                "/api/v1/whatsapp/webhook",
                raw,
                headers={"X-Hub-Signature-256": _sign_payload(raw)},
            )
        )
        assert retry.status_code == 200
        assert retry.json()["processed_messages"][0]["processing_status"] == "order_created"
    finally:
        app.dependency_overrides.clear()


def test_whatsapp_concurrent_duplicate_webhook_deliveries(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Concurrent duplicate webhook deliveries create at most one Order and one WhatsAppMessage."""
    session_factory = create_sqlite_test_session_factory()
    user_a, user_b = _seed_two_businesses(session_factory)
    ids = _seed_catalog_and_retailers(
        session_factory, user_a.business_id, user_b.business_id
    )

    with session_factory() as db:
        biz_a = db.get(Business, user_a.business_id)
        assert biz_a is not None
        biz_a.whatsapp_phone_number_id = "wa-phone-conc"
        db.commit()
        ret_a1 = db.get(Retailer, ids["ret_a1"])
        assert ret_a1 is not None
        ret_a1_phone = ret_a1.phone_number

    FakeGroq, _ = _make_mock_groq_extractor(
        [
            json.dumps(
                {
                    "items": [{"product_query": "RICE-25", "quantity": 1}],
                    "needs_clarification": False,
                }
            ),
            json.dumps(
                {
                    "items": [{"product_query": "RICE-25", "quantity": 1}],
                    "needs_clarification": False,
                }
            ),
        ]
    )
    monkeypatch.setattr("app.integrations.groq_whatsapp_extractor.Groq", FakeGroq)

    settings = Settings(
        whatsapp_app_secret=TEST_APP_SECRET,
        groq_api_key="gsk_FakeKeyForUnitTestOnly123456789012345",
        groq_model="llama-3.3-70b-versatile",
    )
    _with_test_overrides(session_factory)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_groq_whatsapp_extractor] = lambda: GroqWhatsAppExtractor(
        settings
    )

    async def _send_two_concurrent(raw_body: bytes, sig: str):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            return await asyncio.gather(
                client.post(
                    "/api/v1/whatsapp/webhook",
                    content=raw_body,
                    headers={"X-Hub-Signature-256": sig},
                ),
                client.post(
                    "/api/v1/whatsapp/webhook",
                    content=raw_body,
                    headers={"X-Hub-Signature-256": sig},
                ),
            )

    try:
        raw = json.dumps(
            _webhook_payload(
                phone_number_id="wa-phone-conc",
                wa_message_id="wamid.concurrent.1",
                sender_phone=ret_a1_phone,
                body_text="1 RICE-25",
            )
        ).encode("utf-8")
        r1, r2 = asyncio.run(_send_two_concurrent(raw, _sign_payload(raw)))
        assert r1.status_code == 200 and r2.status_code == 200
        dups = [
            r1.json()["processed_messages"][0]["duplicate"],
            r2.json()["processed_messages"][0]["duplicate"],
        ]
        assert sorted(dups) == [False, True]
        with session_factory() as db:
            assert db.query(Order).count() == 1
            assert db.query(WhatsAppMessage).count() == 1
    finally:
        app.dependency_overrides.clear()


def test_whatsapp_cross_tenant_webhook_and_ignored_events(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Live webhook isolates tenants by phone_number_id and safely ignores non-text/unknown phone_number_id."""
    session_factory = create_sqlite_test_session_factory()
    user_a, user_b = _seed_two_businesses(session_factory)
    ids = _seed_catalog_and_retailers(
        session_factory, user_a.business_id, user_b.business_id
    )

    with session_factory() as db:
        biz_b = db.get(Business, user_b.business_id)
        assert biz_b is not None
        biz_b.whatsapp_phone_number_id = "wa-phone-beta"
        db.commit()
        ret_a1 = db.get(Retailer, ids["ret_a1"])
        assert ret_a1 is not None
        ret_a1_phone = ret_a1.phone_number

    settings = Settings(
        whatsapp_app_secret=TEST_APP_SECRET,
        groq_api_key="gsk_FakeKeyForUnitTestOnly123456789012345",
        groq_model="llama-3.3-70b-versatile",
    )
    _with_test_overrides(session_factory)
    app.dependency_overrides[get_settings] = lambda: settings

    try:
        # 1. Business B's phone_number_id receives Business A's retailer phone -> unknown_retailer
        raw_cross = json.dumps(
            _webhook_payload(
                phone_number_id="wa-phone-beta",
                wa_message_id="wamid.cross.1",
                sender_phone=ret_a1_phone,
                body_text="2 RICE-25",
            )
        ).encode("utf-8")
        cross = asyncio.run(
            _post_raw(
                "/api/v1/whatsapp/webhook",
                raw_cross,
                headers={"X-Hub-Signature-256": _sign_payload(raw_cross)},
            )
        )
        assert cross.status_code == 200
        assert cross.json()["processed_messages"][0]["processing_status"] == "unknown_retailer"

        # 2. Non-text image message + unregistered phone_number_id -> safely ignored
        raw_ignored = json.dumps(
            {
                "entry": [
                    {
                        "changes": [
                            {
                                "value": {
                                    "metadata": {"phone_number_id": "wa-phone-beta"},
                                    "messages": [
                                        {"id": "wamid.img.1", "from": ret_a1_phone, "type": "image"}
                                    ],
                                }
                            },
                            {
                                "value": {
                                    "metadata": {"phone_number_id": "wa-phone-unknown"},
                                    "messages": [
                                        {
                                            "id": "wamid.unk.1",
                                            "from": ret_a1_phone,
                                            "type": "text",
                                            "text": {"body": "hello"},
                                        }
                                    ],
                                }
                            },
                        ]
                    }
                ]
            }
        ).encode("utf-8")
        ignored = asyncio.run(
            _post_raw(
                "/api/v1/whatsapp/webhook",
                raw_ignored,
                headers={"X-Hub-Signature-256": _sign_payload(raw_ignored)},
            )
        )
        assert ignored.status_code == 200
        assert ignored.json()["processed_messages"] == []
        with session_factory() as db:
            assert db.query(Order).count() == 0
    finally:
        app.dependency_overrides.clear()
