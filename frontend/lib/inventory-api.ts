import { API_BASE_URL } from "@/lib/api";
import { notifyUnauthorized } from "@/lib/auth-api";
import type {
  InventoryMovementListResponse,
  Product,
  ProductCreatePayload,
  ProductListResponse,
  ProductSortField,
  ProductUpdatePayload,
  SortOrder,
  StockAdjustmentPayload,
  StockAdjustmentResponse,
  StockStatus,
} from "@/types/inventory";

export class ApiError extends Error {
  status: number;
  code?: string;

  constructor(message: string, status: number, code?: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

function getAuthHeaders(): HeadersInit {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    Accept: "application/json",
  };
  if (typeof window !== "undefined") {
    const token = window.localStorage.getItem("stocksync_access_token");
    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }
  }
  return headers;
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (response.status === 204) {
    return undefined as T;
  }

  let body: { detail?: unknown; code?: string } | null = null;
  try {
    body = (await response.json()) as { detail?: unknown; code?: string };
  } catch {
    body = null;
  }

  if (!response.ok) {
    if (response.status === 401) {
      notifyUnauthorized();
    }
    const message =
      typeof body?.detail === "string"
        ? body.detail
        : Array.isArray(body?.detail)
          ? body.detail
              .map((item: { msg?: string }) => item.msg || "Validation error")
              .join(", ")
          : `Request failed with status ${response.status}`;
    throw new ApiError(message, response.status, body?.code);
  }

  return body as T;
}

export interface ListProductsParams {
  search?: string;
  category?: string;
  stock_status?: StockStatus | "";
  sort_by?: ProductSortField;
  sort_order?: SortOrder;
  page?: number;
  page_size?: number;
}

export async function listProducts(
  params: ListProductsParams,
  signal?: AbortSignal
): Promise<ProductListResponse> {
  const query = new URLSearchParams();
  if (params.search?.trim()) query.set("search", params.search.trim());
  if (params.category?.trim()) query.set("category", params.category.trim());
  if (params.stock_status) query.set("stock_status", params.stock_status);
  if (params.sort_by) query.set("sort_by", params.sort_by);
  if (params.sort_order) query.set("sort_order", params.sort_order);
  if (params.page) query.set("page", String(params.page));
  if (params.page_size) query.set("page_size", String(params.page_size));

  const response = await fetch(
    `${API_BASE_URL}/api/v1/inventory/products?${query.toString()}`,
    {
      method: "GET",
      headers: getAuthHeaders(),
      cache: "no-store",
      signal,
    }
  );
  return handleResponse<ProductListResponse>(response);
}

export async function createProduct(payload: ProductCreatePayload): Promise<Product> {
  const response = await fetch(`${API_BASE_URL}/api/v1/inventory/products`, {
    method: "POST",
    headers: getAuthHeaders(),
    body: JSON.stringify(payload),
  });
  return handleResponse<Product>(response);
}

export async function updateProduct(
  productId: string,
  payload: ProductUpdatePayload
): Promise<Product> {
  const response = await fetch(`${API_BASE_URL}/api/v1/inventory/products/${productId}`, {
    method: "PATCH",
    headers: getAuthHeaders(),
    body: JSON.stringify(payload),
  });
  return handleResponse<Product>(response);
}

export async function deleteProduct(productId: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/v1/inventory/products/${productId}`, {
    method: "DELETE",
    headers: getAuthHeaders(),
  });
  return handleResponse<void>(response);
}

export async function adjustProductStock(
  productId: string,
  payload: StockAdjustmentPayload
): Promise<StockAdjustmentResponse> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/inventory/products/${productId}/adjust-stock`,
    {
      method: "POST",
      headers: getAuthHeaders(),
      body: JSON.stringify(payload),
    }
  );
  return handleResponse<StockAdjustmentResponse>(response);
}

export async function listProductMovements(
  productId: string,
  page = 1,
  pageSize = 15
): Promise<InventoryMovementListResponse> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/inventory/products/${productId}/movements?page=${page}&page_size=${pageSize}`,
    {
      method: "GET",
      headers: getAuthHeaders(),
      cache: "no-store",
    }
  );
  return handleResponse<InventoryMovementListResponse>(response);
}
