"""Supabase JWT verification helpers."""

import uuid

import jwt
from jwt import InvalidTokenError

from app.core.config import Settings
from app.core.exceptions import DomainError, UnauthorizedError


def decode_supabase_access_token(token: str, settings: Settings) -> uuid.UUID:
    """Verify a Supabase HS256 JWT and return the authenticated user's UUID."""
    if not settings.supabase_jwt_secret:
        raise DomainError(
            "Authentication is not configured on the backend. Set SUPABASE_JWT_SECRET in backend/.env.",
            status_code=503,
            code="auth_not_configured",
        )

    try:
        payload = jwt.decode(
            token,
            settings.supabase_jwt_secret,
            algorithms=["HS256"],
            options={"verify_aud": False},
        )
    except InvalidTokenError as exc:
        raise UnauthorizedError("Invalid or expired authentication token.") from exc

    subject = payload.get("sub")
    if not subject:
        raise UnauthorizedError("Token is missing user subject.")

    try:
        return uuid.UUID(str(subject))
    except ValueError as exc:
        raise UnauthorizedError("Token subject is not a valid UUID.") from exc
