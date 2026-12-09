"""FastAPI routes for StockSync Orders management."""

from datetime import date
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_business_user
from app.database.session import get_db
from app.models.business_user import BusinessUser
from app.schemas.order import (
    OrderCancelRequest,
    OrderCreate,
    OrderDetailResponse,
    OrderListResponse,
    OrderSortField,
    OrderStatus,
    OrderUpdate,
    SortOrder,
)
from app.services.order_service import OrderService

router = APIRouter(prefix="/orders", tags=["orders"])


@router.get("", response_model=OrderListResponse)
def list_orders(
    search: str | None = Query(default=None, max_length=120),
    status_filter: OrderStatus | None = Query(default=None, alias="status"),
    retailer_id: uuid.UUID | None = Query(default=None),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    sort_by: OrderSortField = Query(default="created_at"),
    sort_order: SortOrder = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> OrderListResponse:
    """List orders for the authenticated business with search, filters, sorting, and pagination."""
    return OrderService.list_orders(
        db,
        actor,
        search=search,
        status=status_filter,
        retailer_id=retailer_id,
        date_from=date_from,
        date_to=date_to,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )


@router.post(
    "",
    response_model=OrderDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_order(
    payload: OrderCreate,
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> OrderDetailResponse:
    """Create a manual wholesale order in pending_approval status without deducting stock."""
    return OrderService.create_order(db, actor, payload)


@router.get("/{order_id}", response_model=OrderDetailResponse)
def get_order(
    order_id: uuid.UUID,
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> OrderDetailResponse:
    """Fetch full details for a single order belonging to the authenticated business."""
    return OrderService.get_order_detail(db, actor, order_id)


@router.patch("/{order_id}", response_model=OrderDetailResponse)
def update_order(
    order_id: uuid.UUID,
    payload: OrderUpdate,
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> OrderDetailResponse:
    """Edit items, notes, or requested delivery date on a pending order."""
    return OrderService.update_order(db, actor, order_id, payload)


@router.post("/{order_id}/cancel", response_model=OrderDetailResponse)
def cancel_order(
    order_id: uuid.UUID,
    payload: OrderCancelRequest | None = None,
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> OrderDetailResponse:
    """Cancel a pre-approval/pre-dispatch order without affecting inventory."""
    return OrderService.cancel_order(db, actor, order_id, payload)
