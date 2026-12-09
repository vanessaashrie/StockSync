"""FastAPI routes for StockSync Inventory management."""

import uuid

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_business_user
from app.database.session import get_db
from app.models.business_user import BusinessUser
from app.schemas.inventory import (
    InventoryMovementListResponse,
    ProductCreate,
    ProductListResponse,
    ProductResponse,
    ProductSortField,
    ProductUpdate,
    SortOrder,
    StockAdjustmentRequest,
    StockAdjustmentResponse,
    StockStatus,
)
from app.services.inventory_service import InventoryService

router = APIRouter(prefix="/inventory", tags=["inventory"])


@router.get("/products", response_model=ProductListResponse)
def list_products(
    search: str | None = Query(default=None, max_length=120),
    category: str | None = Query(default=None, max_length=120),
    stock_status: StockStatus | None = Query(default=None),
    sort_by: ProductSortField = Query(default="updated_at"),
    sort_order: SortOrder = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> ProductListResponse:
    """List products for the authenticated business with search, filters, sorting, and pagination."""
    return InventoryService.list_products(
        db,
        actor,
        search=search,
        category=category,
        stock_status=stock_status,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )


@router.post(
    "/products",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_product(
    payload: ProductCreate,
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> ProductResponse:
    """Create a new product SKU inside the authenticated business."""
    return InventoryService.create_product(db, actor, payload)


@router.get("/products/{product_id}", response_model=ProductResponse)
def get_product(
    product_id: uuid.UUID,
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> ProductResponse:
    """Fetch a single product belonging to the authenticated business."""
    return InventoryService.get_product(db, actor, product_id)


@router.patch("/products/{product_id}", response_model=ProductResponse)
def update_product(
    product_id: uuid.UUID,
    payload: ProductUpdate,
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> ProductResponse:
    """Update product details (stock quantity changes require adjust-stock)."""
    return InventoryService.update_product(db, actor, product_id, payload)


@router.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: uuid.UUID,
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> Response:
    """Delete an unreferenced zero-stock product."""
    InventoryService.delete_product(db, actor, product_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/products/{product_id}/adjust-stock",
    response_model=StockAdjustmentResponse,
)
def adjust_stock(
    product_id: uuid.UUID,
    payload: StockAdjustmentRequest,
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> StockAdjustmentResponse:
    """Record a transactional stock-in or stock-out adjustment with a required reason."""
    return InventoryService.adjust_stock(db, actor, product_id, payload)


@router.get(
    "/products/{product_id}/movements",
    response_model=InventoryMovementListResponse,
)
def list_product_movements(
    product_id: uuid.UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> InventoryMovementListResponse:
    """List inventory movement audit history for a product."""
    return InventoryService.list_movements(
        db, actor, product_id, page=page, page_size=page_size
    )
