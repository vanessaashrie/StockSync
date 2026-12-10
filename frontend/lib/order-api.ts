import { API_BASE_URL } from "@/lib/api";
import { notifyUnauthorized } from "@/lib/auth-api";
import { ApiError } from "@/lib/inventory-api";
import type {
  OrderCreatePayload,
  OrderDetail,
  OrderListResponse,
  OrderSortField,
  OrderStatus,
  OrderUpdatePayload,
  SortOrder,
} from "@/types/order";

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

export interface ListOrdersParams {
  search?: string;
  status?: OrderStatus | "";
  retailer_id?: string;
  date_from?: string;
  date_to?: string;
  sort_by?: OrderSortField;
  sort_order?: SortOrder;
  page?: number;
  page_size?: number;
}

export async function listOrders(
  params: ListOrdersParams,
  signal?: AbortSignal
): Promise<OrderListResponse> {
  const query = new URLSearchParams();
  if (params.search?.trim()) query.set("search", params.search.trim());
  if (params.status) query.set("status", params.status);
  if (params.retailer_id) query.set("retailer_id", params.retailer_id);
  if (params.date_from) query.set("date_from", params.date_from);
  if (params.date_to) query.set("date_to", params.date_to);
  if (params.sort_by) query.set("sort_by", params.sort_by);
  if (params.sort_order) query.set("sort_order", params.sort_order);
  if (params.page) query.set("page", String(params.page));
  if (params.page_size) query.set("page_size", String(params.page_size));

  const response = await fetch(`${API_BASE_URL}/api/v1/orders?${query.toString()}`, {
    method: "GET",
    headers: getAuthHeaders(),
    cache: "no-store",
    signal,
  });
  return handleResponse<OrderListResponse>(response);
}

export async function createOrder(payload: OrderCreatePayload): Promise<OrderDetail> {
  const response = await fetch(`${API_BASE_URL}/api/v1/orders`, {
    method: "POST",
    headers: getAuthHeaders(),
    body: JSON.stringify(payload),
  });
  return handleResponse<OrderDetail>(response);
}

export async function getOrderDetail(
  orderId: string,
  signal?: AbortSignal
): Promise<OrderDetail> {
  const response = await fetch(`${API_BASE_URL}/api/v1/orders/${orderId}`, {
    method: "GET",
    headers: getAuthHeaders(),
    cache: "no-store",
    signal,
  });
  return handleResponse<OrderDetail>(response);
}

export async function updateOrder(
  orderId: string,
  payload: OrderUpdatePayload
): Promise<OrderDetail> {
  const response = await fetch(`${API_BASE_URL}/api/v1/orders/${orderId}`, {
    method: "PATCH",
    headers: getAuthHeaders(),
    body: JSON.stringify(payload),
  });
  return handleResponse<OrderDetail>(response);
}

export async function cancelOrder(
  orderId: string,
  reason?: string
): Promise<OrderDetail> {
  const response = await fetch(`${API_BASE_URL}/api/v1/orders/${orderId}/cancel`, {
    method: "POST",
    headers: getAuthHeaders(),
    body: JSON.stringify({ reason: reason?.trim() || null }),
  });
  return handleResponse<OrderDetail>(response);
}
