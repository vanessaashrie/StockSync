"""FastAPI routes for StockSync Retailer directory and profiles."""

import uuid

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_business_user
from app.database.session import get_db
from app.models.business_user import BusinessUser
from app.schemas.retailer import (
    BalanceStatusFilter,
    RetailerCreate,
    RetailerListResponse,
    RetailerProfileResponse,
    RetailerResponse,
    RetailerSortField,
    RetailerUpdate,
    SortOrder,
)
from app.services.retailer_service import RetailerService

router = APIRouter(prefix="/retailers", tags=["retailers"])


@router.get("", response_model=RetailerListResponse)
def list_retailers(
    search: str | None = Query(default=None, max_length=120),
    balance_status: BalanceStatusFilter = Query(default="all"),
    sort_by: RetailerSortField = Query(default="shop_name"),
    sort_order: SortOrder = Query(default="asc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> RetailerListResponse:
    """List retailers for the authenticated business with search, filter, sort, and pagination."""
    return RetailerService.list_retailers(
        db,
        actor,
        search=search,
        balance_status=balance_status,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )


@router.post(
    "",
    response_model=RetailerResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_retailer(
    payload: RetailerCreate,
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> RetailerResponse:
    """Create a retailer inside the authenticated business."""
    return RetailerService.create_retailer(db, actor, payload)


@router.get("/{retailer_id}", response_model=RetailerProfileResponse)
def get_retailer_profile(
    retailer_id: uuid.UUID,
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> RetailerProfileResponse:
    """Fetch detailed retailer profile with backend-calculated financials and history."""
    return RetailerService.get_retailer_profile(db, actor, retailer_id)


@router.patch("/{retailer_id}", response_model=RetailerResponse)
def update_retailer(
    retailer_id: uuid.UUID,
    payload: RetailerUpdate,
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> RetailerResponse:
    """Update retailer contact information."""
    return RetailerService.update_retailer(db, actor, retailer_id, payload)


@router.delete("/{retailer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_retailer(
    retailer_id: uuid.UUID,
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> Response:
    """Delete an unreferenced retailer."""
    RetailerService.delete_retailer(db, actor, retailer_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
