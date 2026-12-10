import type { OrderRetailerSummary, OrderSource, OrderStatus } from "@/types/order";

export type ApprovalAction = "approved" | "rejected";
export type ApprovalSource = "manual" | "automatic";
export type ApprovalStatusFilter = "pending_approval" | "confirmed" | "rejected" | "all";
export type ApprovalSortField =
  | "created_at"
  | "order_number"
  | "total_amount"
  | "requested_delivery_date";
export type SortOrder = "asc" | "desc";
export type StockAvailability = "sufficient" | "insufficient";

export interface OrderApprovalAudit {
  id: string;
  order_id: string;
  action: ApprovalAction;
  approval_source: ApprovalSource;
  reason: string | null;
  order_total_snapshot: string;
  performed_by_user_id: string | null;
  performed_by_name: string | null;
  performed_by_email: string | null;
  created_at: string;
}

export interface ApprovalQueueItem {
  id: string;
  order_number: string;
  retailer_id: string;
  retailer_shop_name: string;
  status: OrderStatus;
  source: OrderSource;
  item_count: number;
  total_amount: string;
  requested_delivery_date: string | null;
  stock_availability: StockAvailability;
  insufficient_items_count: number;
  created_at: string;
}

export interface ApprovalSummaryMetrics {
  pending_approval_count: number;
  total_pending_value: string;
  ready_to_approve_count: number;
  stock_issue_count: number;
}

export interface ApprovalQueueListResponse {
  items: ApprovalQueueItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  summary: ApprovalSummaryMetrics;
}

export interface ApprovalReviewItem {
  id: string;
  product_id: string;
  product_name_snapshot: string;
  sku_snapshot: string;
  quantity: number;
  available_stock: number;
  has_stock_shortage: boolean;
  unit_price: string;
  line_total: string;
}

export interface ApprovalReviewDetail {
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
  items: ApprovalReviewItem[];
  stock_warnings: string[];
  can_approve: boolean;
  can_reject: boolean;
  can_edit: boolean;
  approval_history: OrderApprovalAudit[];
}

export interface ApprovalDecisionResponse {
  order_id: string;
  order_number: string;
  status: OrderStatus;
  decision: ApprovalAction;
  approval: OrderApprovalAudit;
  movements_created: number;
}
