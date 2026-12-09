export type DeliveryStatus = "scheduled" | "dispatched" | "delivered" | "failed";
export type DeliveryTransitionTarget = "dispatched" | "delivered" | "failed";
export type DeliverySortField =
  | "scheduled_date"
  | "created_at"
  | "delivery_reference"
  | "status";
export type SortOrder = "asc" | "desc";

export interface DeliveryListItem {
  id: string;
  delivery_reference: string;
  order_id: string;
  order_number: string;
  retailer_name_snapshot: string;
  retailer_phone_snapshot: string;
  delivery_address_snapshot: string | null;
  status: DeliveryStatus;
  scheduled_date: string | null;
  dispatched_at: string | null;
  delivered_at: string | null;
  created_at: string;
}

export interface DeliverySummaryMetrics {
  total_deliveries: number;
  scheduled_count: number;
  dispatched_count: number;
  delivered_count: number;
  failed_count: number;
}

export interface DeliveryListResponse {
  items: DeliveryListItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  summary: DeliverySummaryMetrics;
}

export interface DeliveryOrderItemSummary {
  id: string;
  product_name_snapshot: string;
  sku_snapshot: string;
  quantity: number;
}

export interface DeliveryStatusHistoryEntry {
  status: DeliveryStatus;
  label: string;
  timestamp: string;
  detail: string | null;
}

export interface DeliveryDetail {
  id: string;
  business_id: string;
  delivery_reference: string;
  order_id: string;
  order_number: string;
  order_status: string;
  order_total_amount: string;
  status: DeliveryStatus;
  retailer_name_snapshot: string;
  retailer_phone_snapshot: string;
  delivery_address_snapshot: string | null;
  scheduled_date: string | null;
  dispatched_at: string | null;
  delivered_at: string | null;
  failure_reason: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
  items: DeliveryOrderItemSummary[];
  allowed_transitions: DeliveryTransitionTarget[];
  status_history: DeliveryStatusHistoryEntry[];
}
