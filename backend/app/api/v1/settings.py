from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_business_user
from app.core.exceptions import ForbiddenError
from app.database.session import get_db
from app.models.business import Business
from app.models.business_user import BusinessUser
from app.schemas.settings import AutoApprovalSettingsResponse, AutoApprovalSettingsUpdate

router = APIRouter(prefix="/settings", tags=["settings"])


def _get_business(db: Session, actor: BusinessUser) -> Business:
    business = db.execute(
        select(Business).where(Business.id == actor.business_id, Business.is_active.is_(True))
    ).scalar_one()
    return business


@router.get("/auto-approval", response_model=AutoApprovalSettingsResponse)
def get_auto_approval_settings(
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> AutoApprovalSettingsResponse:
    business = _get_business(db, actor)
    return AutoApprovalSettingsResponse.model_validate(business)


@router.put("/auto-approval", response_model=AutoApprovalSettingsResponse)
def update_auto_approval_settings(
    payload: AutoApprovalSettingsUpdate,
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> AutoApprovalSettingsResponse:
    if actor.role not in ("owner", "manager"):
        raise ForbiddenError("Only business owners or managers can change approval settings.")

    business = _get_business(db, actor)
    business.auto_approval_enabled = payload.auto_approval_enabled
    business.auto_approval_limit = payload.auto_approval_limit
    db.commit()
    db.refresh(business)
    return AutoApprovalSettingsResponse.model_validate(business)
