export type BalanceStatusFilter = "all" | "with_balance" | "settled";

export type RetailerSortField =
  | "shop_name"
  | "owner_name"
  | "total_purchases"
  | "outstanding_balance"
  | "last_order_date"
  | "created_at";

export type SortOrder = "asc" | "desc";

export interface Retailer {
  id: string;
  business_id: string;
  shop_name: string;
  owner_name: string | null;
  phone_number: string;
  email: string | null;
  address: string | null;
  total_purchases: string;
  total_payments_received: string;
  outstanding_balance: string;
  last_order_date: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface RetailerSummary {
  total_retailers: number;
  retailers_with_balance: number;
  total_purchases: string;
  total_outstanding: string;
}

export interface RetailerListResponse {
  items: Retailer[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  summary: RetailerSummary;
}

export interface RetailerCreatePayload {
  shop_name: string;
  owner_name: string | null;
  phone_number: string;
  address: string | null;
  email: string | null;
}

export interface RetailerUpdatePayload {
  shop_name?: string;
  owner_name?: string | null;
  phone_number?: string;
  address?: string | null;
  email?: string | null;
}

export interface RetailerOrderHistoryItem {
  id: string;
  order_number: string;
  status: string;
  source: string;
  total_amount: string;
  created_at: string;
}

export interface RetailerPaymentHistoryItem {
  id: string;
  order_id: string | null;
  order_number: string | null;
  amount: string;
  method: string;
  reference: string | null;
  payment_date: string;
  received_at: string;
}

export interface RetailerUnpaidOrderItem {
  order_id: string;
  order_number: string;
  status: string;
  total_amount: string;
  paid_amount: string;
  remaining_due: string;
  created_at: string;
}

export interface RetailerActivityItem {
  id: string;
  event_type: "retailer_created" | "order_created" | "payment_received";
  title: string;
  description: string;
  timestamp: string;
}

export interface RetailerProfileResponse {
  retailer: Retailer;
  order_count: number;
  order_history: RetailerOrderHistoryItem[];
  unpaid_orders: RetailerUnpaidOrderItem[];
  payment_history: RetailerPaymentHistoryItem[];
  recent_activity: RetailerActivityItem[];
}
