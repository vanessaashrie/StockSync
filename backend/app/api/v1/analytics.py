"""FastAPI routes for tenant-scoped StockSync Analytics & Reports."""

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_business_user
from app.database.session import get_db
from app.models.business_user import BusinessUser
from app.schemas.analytics import (
    AnalyticsOverviewResponse,
    DatePreset,
    DeliveryAnalyticsResponse,
    PaymentAnalyticsResponse,
    ProductAnalyticsResponse,
    RetailerAnalyticsResponse,
    SalesAnalyticsResponse,
    SalesGranularity,
)
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/overview", response_model=AnalyticsOverviewResponse)
def get_analytics_overview(
    preset: DatePreset = Query(default="30d"),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> AnalyticsOverviewResponse:
    """Return top-level KPIs distinguishing sales revenue, payments collected, and dues."""
    return AnalyticsService.get_overview(
        db, actor, preset=preset, date_from=date_from, date_to=date_to
    )


@router.get("/sales", response_model=SalesAnalyticsResponse)
def get_sales_analytics(
    preset: DatePreset = Query(default="30d"),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    granularity: SalesGranularity = Query(default="daily"),
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> SalesAnalyticsResponse:
    """Return confirmed sales revenue and order volume over time."""
    return AnalyticsService.get_sales(
        db,
        actor,
        preset=preset,
        date_from=date_from,
        date_to=date_to,
        granularity=granularity,
    )


@router.get("/products", response_model=ProductAnalyticsResponse)
def get_product_analytics(
    preset: DatePreset = Query(default="30d"),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> ProductAnalyticsResponse:
    """Return top-selling products, paginated sales breakdown, and stock health counts."""
    return AnalyticsService.get_products(
        db,
        actor,
        preset=preset,
        date_from=date_from,
        date_to=date_to,
        page=page,
        page_size=page_size,
    )


@router.get("/retailers", response_model=RetailerAnalyticsResponse)
def get_retailer_analytics(
    preset: DatePreset = Query(default="30d"),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> RetailerAnalyticsResponse:
    """Return top retailers by confirmed purchases and real outstanding dues."""
    return AnalyticsService.get_retailers(
        db,
        actor,
        preset=preset,
        date_from=date_from,
        date_to=date_to,
        page=page,
        page_size=page_size,
    )


@router.get("/payments", response_model=PaymentAnalyticsResponse)
def get_payment_analytics(
    preset: DatePreset = Query(default="30d"),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> PaymentAnalyticsResponse:
    """Return payment collections, method breakdown, and daily collection trend."""
    return AnalyticsService.get_payments(
        db, actor, preset=preset, date_from=date_from, date_to=date_to
    )


@router.get("/deliveries", response_model=DeliveryAnalyticsResponse)
def get_delivery_analytics(
    preset: DatePreset = Query(default="30d"),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    db: Session = Depends(get_db),
    actor: BusinessUser = Depends(get_current_business_user),
) -> DeliveryAnalyticsResponse:
    """Return delivery counts, status breakdown, and completion success rate."""
    return AnalyticsService.get_deliveries(
        db, actor, preset=preset, date_from=date_from, date_to=date_to
    )
