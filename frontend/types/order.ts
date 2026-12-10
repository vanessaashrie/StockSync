export type OrderStatus =
  | "received"
  | "processing"
  | "needs_clarification"
  | "pending_approval"
  | "confirmed"
  | "approved"
  | "rejected"
  | "scheduled"
  | "dispatched"
  | "delivered"
  | "cancelled";

export type OrderSource = "whatsapp" | "dashboard" | "ai_assistant";

export type OrderSortField = "created_at" | "order_number" | "total_amount" | "status";
export type SortOrder = "asc" | "desc";

export interface OrderItemInput {
  product_id: string;
  quantity: number;
}

export interface OrderCreatePayload {
  retailer_id: string;
  items: OrderItemInput[];
  notes: string | null;
  requested_delivery_date: string | null;
}

export interface OrderUpdatePayload {
  items?: OrderItemInput[];
  notes?: string | null;
  requested_delivery_date?: string | null;
}

export interface OrderItem {
  id: string;
  product_id: string;
  product_name_snapshot: string;
  sku_snapshot: string;
  quantity: number;
  unit_price: string;
  line_total: string;
}

export interface OrderRetailerSummary {
  id: string;
  shop_name: string;
  owner_name: string | null;
  phone_number: string;
  address: string | null;
}

export interface OrderListItem {
  id: string;
  order_number: string;
  retailer_id: string;
  retailer_shop_name: string;
  status: OrderStatus;
  source: OrderSource;
  item_count: number;
  total_amount: string;
  requested_delivery_date: string | null;
  created_at: string;
  updated_at: string;
}

export interface OrderApprovalSummary {
  id: string;
  action: "approved" | "rejected";
  approval_source: "manual" | "automatic";
  reason: string | null;
  order_total_snapshot: string;
  performed_by_user_id: string | null;
  performed_by_name: string | null;
  performed_by_email: string | null;
  created_at: string;
}

export interface OrderDetail {
  id: string;
  business_id: string;
  order_number: string;
  status: OrderStatus;
  source: OrderSource;
  subtotal_amount: string;
  tax_amount: string;
  total_amount: string;
  notes: string | null;
  requested_delivery_date: string | null;
  scheduled_delivery_date: string | null;
  created_at: string;
  updated_at: string;
  retailer: OrderRetailerSummary;
  items: OrderItem[];
  approval_history?: OrderApprovalSummary[];
  can_edit: boolean;
  can_cancel: boolean;
}

export interface OrderSummaryMetrics {
  total_orders: number;
  pending_approval_count: number;
  confirmed_count: number;
  total_pending_value: string;
}

export interface OrderListResponse {
  items: OrderListItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  summary: OrderSummaryMetrics;
}
