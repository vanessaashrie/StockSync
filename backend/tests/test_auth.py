"""Integration tests for Supabase JWT authentication and secure business onboarding."""

import asyncio
from datetime import datetime, timedelta, timezone
import logging
from types import SimpleNamespace
import uuid

from cryptography.hazmat.primitives.asymmetric import ec
import jwt
from jwt import PyJWKClientConnectionError, PyJWKClientError
import pytest

from app.core.config import Settings, get_settings
from app.main import app
from tests.test_health import create_sqlite_test_session_factory
from tests.test_inventory import (
    TEST_JWT_SECRET,
    _request,
    _seed_two_businesses,
    _with_test_overrides,
)


def _make_full_token(
    auth_user_id: uuid.UUID,
    *,
    email: str = "newowner@wholesaler.in",
    full_name: str = "New Owner",
) -> str:
    return jwt.encode(
        {
            "sub": str(auth_user_id),
            "email": email,
            "user_metadata": {"full_name": full_name},
        },
        TEST_JWT_SECRET,
        algorithm="HS256",
    )


def test_auth_me_and_secure_onboarding_workflow() -> None:
    """New Supabase user can onboard a new business as owner and cannot hijack existing tenants."""
    session_factory = create_sqlite_test_session_factory()
    user_a, _ = _seed_two_businesses(session_factory)
    _with_test_overrides(session_factory)

    new_auth_id = uuid.uuid4()
    new_token = _make_full_token(new_auth_id)

    try:
        # 1. Missing and invalid tokens -> 401
        missing = asyncio.run(_request("GET", "/api/v1/auth/me"))
        assert missing.status_code == 401

        invalid = asyncio.run(
            _request("GET", "/api/v1/auth/me", token="not.a.valid.jwt")
        )
        assert invalid.status_code == 401

        # 2. Valid token before onboarding -> has_membership is False; business endpoints -> 403
        me_before = asyncio.run(_request("GET", "/api/v1/auth/me", token=new_token))
        assert me_before.status_code == 200
        assert me_before.json()["has_membership"] is False
        assert me_before.json()["business_user"] is None

        inv_before = asyncio.run(
            _request("GET", "/api/v1/inventory/products", token=new_token)
        )
        assert inv_before.status_code == 403

        # 3. Reject extra fields (cannot pass business_id or role to join/escalate) -> 422
        escalate = asyncio.run(
            _request(
                "POST",
                "/api/v1/auth/onboarding",
                token=new_token,
                json={
                    "business_name": "Evil Corp",
                    "business_id": str(user_a.business_id),
                    "role": "owner",
                },
            )
        )
        assert escalate.status_code == 422

        # 4. Valid onboarding creates isolated business + owner membership
        onboarded = asyncio.run(
            _request(
                "POST",
                "/api/v1/auth/onboarding",
                token=new_token,
                json={"business_name": "Sharma Agro Wholesale"},
            )
        )
        assert onboarded.status_code == 201
        body = onboarded.json()
        assert body["has_membership"] is True
        assert body["business_user"]["business_name"] == "Sharma Agro Wholesale"
        assert body["business_user"]["role"] == "owner"
        assert body["business_user"]["email"] == "newowner@wholesaler.in"
        assert body["business_user"]["business_id"] != str(user_a.business_id)

        # 5. Duplicate onboarding is rejected -> 409
        duplicate = asyncio.run(
            _request(
                "POST",
                "/api/v1/auth/onboarding",
                token=new_token,
                json={"business_name": "Second Business"},
            )
        )
        assert duplicate.status_code == 409

        # 6. Newly onboarded user can access business endpoints with isolated empty catalog
        inv_after = asyncio.run(
            _request("GET", "/api/v1/inventory/products", token=new_token)
        )
        assert inv_after.status_code == 200
        assert inv_after.json()["total"] == 0
    finally:
        app.dependency_overrides.clear()


def test_es256_jwks_verification_and_jwt_error_cases(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Verifies ES256 via mocked JWKS, legacy HS256, and safe rejection/logging of bad JWTs."""
    session_factory = create_sqlite_test_session_factory()
    user_a, _ = _seed_two_businesses(session_factory)

    private_key = ec.generate_private_key(ec.SECP256R1())
    public_key = private_key.public_key()
    other_private_key = ec.generate_private_key(ec.SECP256R1())
    valid_kid = "test-es256-kid-1"

    class FakeJWKClient:
        def get_signing_key_from_jwt(self, token: str):
            hdr = jwt.get_unverified_header(token)
            if hdr.get("kid") != valid_kid:
                raise PyJWKClientError("Unable to find a signing key that matches")
            return SimpleNamespace(key=public_key)

    monkeypatch.setattr("app.core.security._get_jwk_client", lambda _url: FakeJWKClient())

    _with_test_overrides(session_factory)
    app.dependency_overrides[get_settings] = lambda: Settings(
        supabase_url="https://example.supabase.co",
        supabase_jwt_secret=TEST_JWT_SECRET,
    )

    now = datetime.now(timezone.utc)
    es256_valid = jwt.encode(
        {"sub": str(user_a.auth_user_id), "email": user_a.email, "exp": now + timedelta(minutes=10)},
        private_key,
        algorithm="ES256",
        headers={"kid": valid_kid},
    )
    es256_wrong_sig = jwt.encode(
        {"sub": str(user_a.auth_user_id), "exp": now + timedelta(minutes=10)},
        other_private_key,
        algorithm="ES256",
        headers={"kid": valid_kid},
    )
    es256_expired = jwt.encode(
        {"sub": str(user_a.auth_user_id), "exp": now - timedelta(minutes=5)},
        private_key,
        algorithm="ES256",
        headers={"kid": valid_kid},
    )
    es256_unknown_kid = jwt.encode(
        {"sub": str(user_a.auth_user_id), "exp": now + timedelta(minutes=10)},
        private_key,
        algorithm="ES256",
        headers={"kid": "unknown-kid"},
    )
    hs256_valid = jwt.encode(
        {"sub": str(user_a.auth_user_id), "email": user_a.email, "exp": now + timedelta(minutes=10)},
        TEST_JWT_SECRET,
        algorithm="HS256",
    )
    unsupported_alg = jwt.encode(
        {"sub": str(user_a.auth_user_id)},
        "secret",
        algorithm="HS384",
    )

    try:
        # 1. Valid ES256 token -> 200
        res_es = asyncio.run(_request("GET", "/api/v1/auth/me", token=es256_valid))
        assert res_es.status_code == 200
        assert res_es.json()["has_membership"] is True
        assert res_es.json()["business_user"]["business_id"] == str(user_a.business_id)

        # 2. Valid legacy HS256 token -> 200
        res_hs = asyncio.run(_request("GET", "/api/v1/auth/me", token=hs256_valid))
        assert res_hs.status_code == 200
        assert res_hs.json()["has_membership"] is True

        # 3. Invalid signature, expired, unknown kid, unsupported alg -> 401 with safe logs
        with caplog.at_level(logging.WARNING, logger="app.core.security"):
            for bad_token in (es256_wrong_sig, es256_expired, es256_unknown_kid, unsupported_alg):
                bad_res = asyncio.run(_request("GET", "/api/v1/auth/me", token=bad_token))
                assert bad_res.status_code == 401
                assert bad_token not in caplog.text
                assert TEST_JWT_SECRET not in caplog.text

        assert "error_type=" in caplog.text
        assert "alg=" in caplog.text
        assert "kid=" in caplog.text

        # 4. Missing SUPABASE_URL for ES256 -> 503
        app.dependency_overrides[get_settings] = lambda: Settings(
            supabase_url=None,
            supabase_jwt_secret=TEST_JWT_SECRET,
        )
        no_url = asyncio.run(_request("GET", "/api/v1/auth/me", token=es256_valid))
        assert no_url.status_code == 503

        # 5. Unavailable JWKS endpoint -> 503
        class FailingJWKClient:
            def get_signing_key_from_jwt(self, _token: str):
                raise PyJWKClientConnectionError("Connection refused")

        monkeypatch.setattr("app.core.security._get_jwk_client", lambda _url: FailingJWKClient())
        app.dependency_overrides[get_settings] = lambda: Settings(
            supabase_url="https://example.supabase.co",
            supabase_jwt_secret=TEST_JWT_SECRET,
        )
        jwks_down = asyncio.run(_request("GET", "/api/v1/auth/me", token=es256_valid))
        assert jwks_down.status_code == 503
    finally:
        app.dependency_overrides.clear()
