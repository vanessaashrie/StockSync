"""FastAPI routes for StockSync Order Approvals workflow."""

from datetime import date
import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_business_user
from app.database.session import get_db
from app.models.business_user import BusinessUser
from app.schemas.approval import (
    ApprovalDecisionResponse,
    ApprovalQueueListResponse,
    ApprovalReviewDetailResponse,
    ApprovalSortField,
    ApprovalStatusFilter,
    RejectOrderRequest,
    SortOrder,
)
from app.services.approval_service import ApprovalService

router = APIRouter(prefix="/approvals", tags=["approvals"])


@router.get("/orders", response_model=ApprovalQueueListResponse)
def list_approval_queue(
    search: str | None = Query(default=None, max_length=120),
    status_filter: ApprovalStatusFilter = Query(default="pending_approval", alias="status"),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    sort_by: ApprovalSortField = Query(default="created_at"),
    sort_order: SortOrder = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> ApprovalQueueListResponse:
    """List orders for review with real-time stock readiness indicators."""
    return ApprovalService.list_queue(
        db,
        actor,
        search=search,
        status_filter=status_filter,
        date_from=date_from,
        date_to=date_to,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )


@router.get("/orders/{order_id}", response_model=ApprovalReviewDetailResponse)
def get_approval_review_detail(
    order_id: uuid.UUID,
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> ApprovalReviewDetailResponse:
    """Fetch order review details with live available stock per item and audit history."""
    return ApprovalService.get_review_detail(db, actor, order_id)


@router.post("/orders/{order_id}/approve", response_model=ApprovalDecisionResponse)
def approve_order(
    order_id: uuid.UUID,
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> ApprovalDecisionResponse:
    """Transactionally re-validate stock, deduct inventory, record movements, and confirm order."""
    return ApprovalService.approve_order(db, actor, order_id)


@router.post("/orders/{order_id}/reject", response_model=ApprovalDecisionResponse)
def reject_order(
    order_id: uuid.UUID,
    payload: RejectOrderRequest,
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> ApprovalDecisionResponse:
    """Reject a pending order with a required reason without modifying inventory."""
    return ApprovalService.reject_order(db, actor, order_id, payload)
