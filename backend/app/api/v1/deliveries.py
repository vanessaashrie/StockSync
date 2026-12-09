"""FastAPI routes for StockSync Delivery Management."""

from datetime import date
import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_business_user
from app.database.session import get_db
from app.models.business_user import BusinessUser
from app.schemas.delivery import (
    DeliveryDetailResponse,
    DeliveryListResponse,
    DeliverySortField,
    DeliveryStatus,
    DeliveryStatusUpdateRequest,
    SortOrder,
)
from app.services.delivery_service import DeliveryService

router = APIRouter(prefix="/deliveries", tags=["deliveries"])


@router.get("", response_model=DeliveryListResponse)
def list_deliveries(
    search: str | None = Query(default=None, max_length=120),
    status_filter: DeliveryStatus | None = Query(default=None, alias="status"),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    sort_by: DeliverySortField = Query(default="scheduled_date"),
    sort_order: SortOrder = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> DeliveryListResponse:
    """List deliveries for the authenticated business with KPIs, search, and filters."""
    return DeliveryService.list_deliveries(
        db,
        actor,
        search=search,
        status=status_filter,
        date_from=date_from,
        date_to=date_to,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )


@router.get("/{delivery_id}", response_model=DeliveryDetailResponse)
def get_delivery_detail(
    delivery_id: uuid.UUID,
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> DeliveryDetailResponse:
    """Fetch full delivery details, address/contact snapshots, and order items."""
    return DeliveryService.get_delivery_detail(db, actor, delivery_id)


@router.patch("/{delivery_id}/status", response_model=DeliveryDetailResponse)
def update_delivery_status(
    delivery_id: uuid.UUID,
    payload: DeliveryStatusUpdateRequest,
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> DeliveryDetailResponse:
    """Transition a delivery through scheduled -> dispatched -> delivered or failed."""
    return DeliveryService.update_delivery_status(db, actor, delivery_id, payload)
