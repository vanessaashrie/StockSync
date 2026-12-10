"""Authentication profile and secure business onboarding endpoints."""

from fastapi import APIRouter, Depends, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.api.deps import bearer_scheme
from app.core.config import Settings, get_settings
from app.core.exceptions import UnauthorizedError
from app.core.security import VerifiedSupabaseToken, decode_supabase_token_claims
from app.database.session import get_db
from app.schemas.auth import AuthMeResponse, OnboardingRequest
from app.services.auth_service import get_auth_profile, onboard_business_owner

router = APIRouter(prefix="/auth", tags=["Authentication"])


def get_verified_token_claims(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    settings: Settings = Depends(get_settings),
) -> VerifiedSupabaseToken:
    """Verify Supabase Bearer JWT without requiring an existing business membership."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError("Missing Bearer authentication token.")
    return decode_supabase_token_claims(credentials.credentials, settings)


@router.get("/me", response_model=AuthMeResponse)
def read_auth_me(
    claims: VerifiedSupabaseToken = Depends(get_verified_token_claims),
    db: Session = Depends(get_db),
) -> AuthMeResponse:
    """Return the authenticated Supabase user and their active business membership."""
    return get_auth_profile(db, claims)


@router.post(
    "/onboarding",
    response_model=AuthMeResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_business_onboarding(
    payload: OnboardingRequest,
    claims: VerifiedSupabaseToken = Depends(get_verified_token_claims),
    db: Session = Depends(get_db),
) -> AuthMeResponse:
    """Provision a new wholesaler business and attach the authenticated user as owner."""
    return onboard_business_owner(db, claims, payload)
