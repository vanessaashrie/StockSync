export type StockStatus = "in_stock" | "low_stock" | "out_of_stock";

export type MovementType =
  | "initial_stock"
  | "stock_in"
  | "stock_out"
  | "order_deduction"
  | "adjustment";

export type ProductSortField =
  | "name"
  | "sku"
  | "category"
  | "purchase_price"
  | "selling_price"
  | "stock_quantity"
  | "updated_at";

export type SortOrder = "asc" | "desc";

export interface Product {
  id: string;
  business_id: string;
  name: string;
  sku: string;
  category: string | null;
  unit: string;
  purchase_price: string;
  selling_price: string;
  stock_quantity: number;
  minimum_stock_level: number;
  stock_status: StockStatus;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface InventorySummary {
  total_products: number;
  in_stock_count: number;
  low_stock_count: number;
  out_of_stock_count: number;
}

export interface ProductListResponse {
  items: Product[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  categories: string[];
  summary: InventorySummary;
}

export interface ProductCreatePayload {
  name: string;
  sku: string;
  category: string | null;
  unit: string;
  purchase_price: string;
  selling_price: string;
  stock_quantity: number;
  minimum_stock_level: number;
}

export interface ProductUpdatePayload {
  name?: string;
  sku?: string;
  category?: string | null;
  unit?: string;
  purchase_price?: string;
  selling_price?: string;
  minimum_stock_level?: number;
}

export interface StockAdjustmentPayload {
  movement_type: "stock_in" | "stock_out";
  quantity: number;
  reason: string;
}

export interface InventoryMovement {
  id: string;
  business_id: string;
  product_id: string;
  performed_by_user_id: string | null;
  movement_type: MovementType;
  quantity: number;
  previous_stock: number;
  new_stock: number;
  reason: string;
  created_at: string;
}

export interface StockAdjustmentResponse {
  product: Product;
  movement: InventoryMovement;
}

export interface InventoryMovementListResponse {
  items: InventoryMovement[];
  total: number;
  page: number;
  page_size: number;
}
