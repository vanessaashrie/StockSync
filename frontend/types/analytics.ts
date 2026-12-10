export type DatePreset = "today" | "7d" | "30d" | "this_month" | "custom";
export type SalesGranularity = "daily" | "weekly" | "monthly";

export interface AnalyticsOverview {
  date_from: string;
  date_to: string;
  total_sales_revenue: string;
  confirmed_orders_count: number;
  average_order_value: string;
  payments_collected: string;
  outstanding_dues: string;
  previous_period_revenue: string;
  previous_period_orders: number;
  revenue_change_pct: number | null;
  orders_change_pct: number | null;
  date_basis_notes: Record<string, string>;
}

export interface SalesSeriesPoint {
  period: string;
  label: string;
  revenue: string;
  order_count: number;
}

export interface SalesAnalytics {
  date_from: string;
  date_to: string;
  granularity: SalesGranularity;
  total_revenue: string;
  total_orders: number;
  previous_period_revenue: string;
  previous_period_orders: number;
  revenue_change_pct: number | null;
  series: SalesSeriesPoint[];
}

export interface ProductSalesItem {
  product_id: string;
  product_name: string;
  sku: string;
  quantity_sold: number;
  sales_revenue: string;
  order_count: number;
}

export interface ProductAnalytics {
  date_from: string;
  date_to: string;
  active_products_count: number;
  low_stock_count: number;
  out_of_stock_count: number;
  top_by_quantity: ProductSalesItem[];
  top_by_revenue: ProductSalesItem[];
  items: ProductSalesItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface RetailerAnalyticsItem {
  retailer_id: string;
  shop_name: string;
  owner_name: string | null;
  period_purchases: string;
  period_order_count: number;
  all_time_purchases: string;
  all_time_payments: string;
  outstanding_dues: string;
  last_order_date: string | null;
}

export interface RetailerAnalytics {
  date_from: string;
  date_to: string;
  top_by_purchases: RetailerAnalyticsItem[];
  items: RetailerAnalyticsItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface PaymentMethodBreakdown {
  method: "cash" | "upi" | "bank_transfer";
  label: string;
  amount: string;
  count: number;
}

export interface PaymentTrendPoint {
  period: string;
  label: string;
  amount: string;
  count: number;
}

export interface PaymentAnalytics {
  date_from: string;
  date_to: string;
  total_collected: string;
  collection_count: number;
  by_method: PaymentMethodBreakdown[];
  trend: PaymentTrendPoint[];
}

export interface DeliveryStatusBreakdown {
  status: "scheduled" | "dispatched" | "delivered" | "failed";
  label: string;
  count: number;
}

export interface DeliveryAnalytics {
  date_from: string;
  date_to: string;
  total_deliveries: number;
  scheduled_count: number;
  dispatched_count: number;
  delivered_count: number;
  failed_count: number;
  success_rate: number;
  status_breakdown: DeliveryStatusBreakdown[];
}
