"""Service layer for user session profile lookup and secure business onboarding."""

import re
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.core.security import VerifiedSupabaseToken
from app.models.business import Business
from app.models.business_user import BusinessUser
from app.schemas.auth import AuthMeResponse, BusinessUserProfile, OnboardingRequest

_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")


def _generate_unique_slug(db: Session, business_name: str) -> str:
    """Generate a URL-safe unique business slug without colliding with existing tenants."""
    base = _NON_ALNUM_RE.sub("-", business_name.lower()).strip("-")[:80] or "business"
    candidate = base
    for _ in range(5):
        exists = db.execute(
            select(Business.id).where(Business.slug == candidate).limit(1)
        ).scalar_one_or_none()
        if exists is None:
            return candidate
        candidate = f"{base[:72]}-{uuid.uuid4().hex[:6]}"
    return f"{base[:72]}-{uuid.uuid4().hex[:8]}"


def _to_auth_me(
    claims: VerifiedSupabaseToken,
    membership: BusinessUser | None,
    business_name: str | None,
) -> AuthMeResponse:
    if membership is None or business_name is None:
        return AuthMeResponse(
            auth_user_id=claims.auth_user_id,
            email=claims.email,
            has_membership=False,
            business_user=None,
        )
    return AuthMeResponse(
        auth_user_id=claims.auth_user_id,
        email=claims.email or membership.email,
        has_membership=True,
        business_user=BusinessUserProfile(
            id=membership.id,
            business_id=membership.business_id,
            business_name=business_name,
            email=membership.email,
            full_name=membership.full_name,
            role=membership.role,
        ),
    )


def get_auth_profile(db: Session, claims: VerifiedSupabaseToken) -> AuthMeResponse:
    """Return the authenticated user's active business membership, if any."""
    row = db.execute(
        select(BusinessUser, Business.name)
        .join(Business, BusinessUser.business_id == Business.id)
        .where(
            BusinessUser.auth_user_id == claims.auth_user_id,
            BusinessUser.is_active.is_(True),
            Business.is_active.is_(True),
        )
        .limit(1)
    ).first()

    if row is None:
        return _to_auth_me(claims, None, None)

    membership, business_name = row
    return _to_auth_me(claims, membership, business_name)


def onboard_business_owner(
    db: Session,
    claims: VerifiedSupabaseToken,
    payload: OnboardingRequest,
) -> AuthMeResponse:
    """Create a new wholesaler Business and assign the authenticated user as its owner.

    Users cannot specify a business_id or role; each onboarding call provisions a new
    isolated tenant for an authenticated user who does not yet have a membership.
    """
    existing = db.execute(
        select(BusinessUser.id)
        .where(BusinessUser.auth_user_id == claims.auth_user_id)
        .limit(1)
    ).scalar_one_or_none()

    if existing is not None:
        raise ConflictError("User is already associated with a wholesaler business.")

    slug = _generate_unique_slug(db, payload.business_name)
    business = Business(
        name=payload.business_name,
        slug=slug,
        phone_number=payload.phone_number or None,
        gstin=payload.gstin or None,
        is_active=True,
    )
    db.add(business)
    db.flush()

    email = claims.email or f"{claims.auth_user_id}@stocksync.local"
    full_name = payload.full_name or claims.full_name

    membership = BusinessUser(
        business_id=business.id,
        auth_user_id=claims.auth_user_id,
        email=email,
        full_name=full_name,
        role="owner",
        is_active=True,
    )
    db.add(membership)
    db.commit()
    db.refresh(membership)

    return _to_auth_me(claims, membership, business.name)
