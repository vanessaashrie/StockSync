export type PaymentMethod = "cash" | "upi" | "bank_transfer";
export type PaymentSortField = "payment_date" | "amount" | "created_at";
export type SortOrder = "asc" | "desc";

export interface PaymentCreatePayload {
  retailer_id: string;
  order_id: string | null;
  amount: string;
  payment_method: PaymentMethod;
  payment_date: string;
  reference_id: string | null;
  notes: string | null;
}

export interface PaymentRecord {
  id: string;
  business_id: string;
  retailer_id: string;
  retailer_shop_name: string;
  order_id: string | null;
  order_number: string | null;
  amount: string;
  payment_method: PaymentMethod;
  payment_date: string;
  reference_id: string | null;
  notes: string | null;
  recorded_by_user_id: string | null;
  created_at: string;
}

export interface PaymentSummaryMetrics {
  total_collected: string;
  total_outstanding: string;
  collected_today: string;
  payment_count: number;
}

export interface PaymentListResponse {
  items: PaymentRecord[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  summary: PaymentSummaryMetrics;
}
