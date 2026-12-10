"""Supabase JWT verification helpers supporting HS256 and ES256 (JWKS)."""

from dataclasses import dataclass
from functools import lru_cache
import logging
import uuid

import jwt
from jwt import InvalidTokenError, PyJWKClientConnectionError, PyJWKClientError

from app.core.config import Settings
from app.core.exceptions import DomainError, UnauthorizedError

logger = logging.getLogger(__name__)

SUPPORTED_JWT_ALGORITHMS = frozenset({"HS256", "ES256"})


@dataclass(frozen=True)
class VerifiedSupabaseToken:
    """Verified identity claims extracted from a Supabase access token."""

    auth_user_id: uuid.UUID
    email: str | None = None
    full_name: str | None = None


@lru_cache(maxsize=4)
def _get_jwk_client(jwks_url: str) -> jwt.PyJWKClient:
    """Return a cached PyJWKClient so JWKS keys are not fetched on every request."""
    return jwt.PyJWKClient(jwks_url, cache_keys=True, lifespan=300)


def _decode_es256_token(
    token: str,
    settings: Settings,
    kid: str | None,
) -> dict:
    """Verify an ES256 Supabase access token against the project's JWKS endpoint."""
    if not settings.supabase_url:
        raise DomainError(
            "Authentication JWKS is not configured on the backend. Set SUPABASE_URL in backend/.env.",
            status_code=503,
            code="auth_not_configured",
        )

    if not kid:
        logger.warning("JWT verification failed error_type=MissingKeyId alg=ES256 kid=None")
        raise UnauthorizedError("Invalid or expired authentication token.")

    jwks_url = f"{settings.supabase_url.rstrip('/')}/auth/v1/.well-known/jwks.json"
    jwk_client = _get_jwk_client(jwks_url)
    try:
        signing_key = jwk_client.get_signing_key_from_jwt(token)
    except PyJWKClientConnectionError as exc:
        logger.warning(
            "JWT verification failed error_type=%s alg=ES256 kid=%s",
            type(exc).__name__,
            kid,
        )
        raise DomainError(
            "Authentication service JWKS endpoint is currently unavailable.",
            status_code=503,
            code="auth_jwks_unavailable",
        ) from exc
    except PyJWKClientError as exc:
        logger.warning(
            "JWT verification failed error_type=%s alg=ES256 kid=%s",
            type(exc).__name__,
            kid,
        )
        raise UnauthorizedError("Invalid or expired authentication token.") from exc

    return jwt.decode(
        token,
        signing_key.key,
        algorithms=["ES256"],
        options={"verify_aud": False},
    )


def decode_supabase_token_claims(token: str, settings: Settings) -> VerifiedSupabaseToken:
    """Verify a Supabase HS256 or ES256 JWT and return validated user identity claims."""
    try:
        header = jwt.get_unverified_header(token)
    except InvalidTokenError as exc:
        logger.warning("JWT verification failed error_type=%s alg=None kid=None", type(exc).__name__)
        raise UnauthorizedError("Invalid or expired authentication token.") from exc

    alg = header.get("alg")
    kid = header.get("kid")
    alg_str = str(alg) if isinstance(alg, str) else None
    kid_str = str(kid) if isinstance(kid, str) else None

    if alg_str not in SUPPORTED_JWT_ALGORITHMS:
        logger.warning(
            "JWT verification failed error_type=UnsupportedAlgorithm alg=%s kid=%s",
            alg_str,
            kid_str,
        )
        raise UnauthorizedError("Invalid or expired authentication token.")

    try:
        if alg_str == "HS256":
            if not settings.supabase_jwt_secret:
                raise DomainError(
                    "Authentication is not configured on the backend. Set SUPABASE_JWT_SECRET in backend/.env.",
                    status_code=503,
                    code="auth_not_configured",
                )
            payload = jwt.decode(
                token,
                settings.supabase_jwt_secret,
                algorithms=["HS256"],
                options={"verify_aud": False},
            )
        else:
            payload = _decode_es256_token(token, settings, kid_str)
    except InvalidTokenError as exc:
        logger.warning(
            "JWT verification failed error_type=%s alg=%s kid=%s",
            type(exc).__name__,
            alg_str,
            kid_str,
        )
        raise UnauthorizedError("Invalid or expired authentication token.") from exc

    subject = payload.get("sub")
    if not subject:
        raise UnauthorizedError("Token is missing user subject.")

    try:
        auth_user_id = uuid.UUID(str(subject))
    except ValueError as exc:
        raise UnauthorizedError("Token subject is not a valid UUID.") from exc

    raw_email = payload.get("email")
    email = str(raw_email).strip().lower() if isinstance(raw_email, str) and raw_email.strip() else None

    raw_meta = payload.get("user_metadata")
    full_name: str | None = None
    if isinstance(raw_meta, dict):
        candidate = raw_meta.get("full_name") or raw_meta.get("name")
        if isinstance(candidate, str) and candidate.strip():
            full_name = candidate.strip()[:255]

    return VerifiedSupabaseToken(
        auth_user_id=auth_user_id,
        email=email,
        full_name=full_name,
    )


def decode_supabase_access_token(token: str, settings: Settings) -> uuid.UUID:
    """Verify a Supabase HS256 or ES256 JWT and return the authenticated user's UUID."""
    return decode_supabase_token_claims(token, settings).auth_user_id
