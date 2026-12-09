"""Shared FastAPI dependencies for database sessions and tenant authorization."""

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_supabase_access_token
from app.database.session import get_db
from app.models.business import Business
from app.models.business_user import BusinessUser

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_business_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> BusinessUser:
    """Resolve the active BusinessUser from the verified JWT without trusting client IDs."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError("Missing Bearer authentication token.")

    auth_user_id = decode_supabase_access_token(credentials.credentials, settings)

    membership = db.execute(
        select(BusinessUser)
        .join(Business, BusinessUser.business_id == Business.id)
        .where(
            BusinessUser.auth_user_id == auth_user_id,
            BusinessUser.is_active.is_(True),
            Business.is_active.is_(True),
        )
        .limit(1)
    ).scalar_one_or_none()

    if membership is None:
        raise ForbiddenError("No active wholesaler business membership found for this user.")

    return membership
