"""Pydantic schemas for tenant-scoped Sales, Product, Retailer, Payment, and Delivery analytics."""

from datetime import date, datetime
from decimal import Decimal
from typing import Literal
import uuid

from pydantic import BaseModel

DatePreset = Literal["today", "7d", "30d", "this_month", "custom"]
SalesGranularity = Literal["daily", "weekly", "monthly"]


class AnalyticsOverviewResponse(BaseModel):
    """Top-level KPI metrics distinguishing sales revenue, collections, and dues."""

    date_from: date
    date_to: date
    total_sales_revenue: Decimal
    confirmed_orders_count: int
    average_order_value: Decimal
    payments_collected: Decimal
    outstanding_dues: Decimal
    previous_period_revenue: Decimal
    previous_period_orders: int
    revenue_change_pct: float | None
    orders_change_pct: float | None
    date_basis_notes: dict[str, str]


class SalesSeriesPoint(BaseModel):
    """Single time-bucket point for sales revenue and order volume charts."""

    period: str
    label: str
    revenue: Decimal
    order_count: int


class SalesAnalyticsResponse(BaseModel):
    """Sales time-series and period comparison."""

    date_from: date
    date_to: date
    granularity: SalesGranularity
    total_revenue: Decimal
    total_orders: int
    previous_period_revenue: Decimal
    previous_period_orders: int
    revenue_change_pct: float | None
    series: list[SalesSeriesPoint]


class ProductSalesItem(BaseModel):
    """Aggregated sales metrics for one product SKU."""

    product_id: uuid.UUID
    product_name: str
    sku: str
    quantity_sold: int
    sales_revenue: Decimal
    order_count: int


class ProductAnalyticsResponse(BaseModel):
    """Product rankings, paginated breakdown, and current stock health counts."""

    date_from: date
    date_to: date
    active_products_count: int
    low_stock_count: int
    out_of_stock_count: int
    top_by_quantity: list[ProductSalesItem]
    top_by_revenue: list[ProductSalesItem]
    items: list[ProductSalesItem]
    total: int
    page: int
    page_size: int
    total_pages: int


class RetailerAnalyticsItem(BaseModel):
    """Retailer purchasing and real outstanding dues summary."""

    retailer_id: uuid.UUID
    shop_name: str
    owner_name: str | None
    period_purchases: Decimal
    period_order_count: int
    all_time_purchases: Decimal
    all_time_payments: Decimal
    outstanding_dues: Decimal
    last_order_date: datetime | None


class RetailerAnalyticsResponse(BaseModel):
    """Top retailers and paginated retailer purchasing/dues breakdown."""

    date_from: date
    date_to: date
    top_by_purchases: list[RetailerAnalyticsItem]
    items: list[RetailerAnalyticsItem]
    total: int
    page: int
    page_size: int
    total_pages: int


class PaymentMethodBreakdown(BaseModel):
    """Payment collections grouped by method."""

    method: Literal["cash", "upi", "bank_transfer"]
    label: str
    amount: Decimal
    count: int


class PaymentTrendPoint(BaseModel):
    """Daily payment collection point."""

    period: str
    label: str
    amount: Decimal
    count: int


class PaymentAnalyticsResponse(BaseModel):
    """Payment collection totals, method split, and trend."""

    date_from: date
    date_to: date
    total_collected: Decimal
    collection_count: int
    by_method: list[PaymentMethodBreakdown]
    trend: list[PaymentTrendPoint]


class DeliveryStatusBreakdown(BaseModel):
    """Delivery counts per lifecycle status."""

    status: Literal["scheduled", "dispatched", "delivered", "failed"]
    label: str
    count: int


class DeliveryAnalyticsResponse(BaseModel):
    """Delivery volume, completion rate, and status breakdown."""

    date_from: date
    date_to: date
    total_deliveries: int
    scheduled_count: int
    dispatched_count: int
    delivered_count: int
    failed_count: int
    success_rate: float
    status_breakdown: list[DeliveryStatusBreakdown]
