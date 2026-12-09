"""FastAPI routes for StockSync Payments & Dues Management."""

from datetime import date
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_business_user
from app.database.session import get_db
from app.models.business_user import BusinessUser
from app.schemas.payment import (
    PaymentCreate,
    PaymentListResponse,
    PaymentMethod,
    PaymentResponse,
    PaymentSortField,
    SortOrder,
)
from app.services.payment_service import PaymentService

router = APIRouter(prefix="/payments", tags=["payments"])


@router.get("", response_model=PaymentListResponse)
def list_payments(
    search: str | None = Query(default=None, max_length=120),
    payment_method: PaymentMethod | None = Query(default=None),
    retailer_id: uuid.UUID | None = Query(default=None),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    sort_by: PaymentSortField = Query(default="payment_date"),
    sort_order: SortOrder = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> PaymentListResponse:
    """List recorded payments with summary metrics, search, filters, and pagination."""
    return PaymentService.list_payments(
        db,
        actor,
        search=search,
        payment_method=payment_method,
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
    response_model=PaymentResponse,
    status_code=status.HTTP_201_CREATED,
)
def record_payment(
    payload: PaymentCreate,
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> PaymentResponse:
    """Record a payment for a retailer (with optional order allocation) transactionally."""
    return PaymentService.record_payment(db, actor, payload)
