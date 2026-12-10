import { API_BASE_URL } from "@/lib/api";
import { notifyUnauthorized } from "@/lib/auth-api";
import { ApiError } from "@/lib/inventory-api";
import type {
  DeliveryDetail,
  DeliveryListResponse,
  DeliverySortField,
  DeliveryStatus,
  DeliveryTransitionTarget,
  SortOrder,
} from "@/types/delivery";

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

export interface ListDeliveriesParams {
  search?: string;
  status?: DeliveryStatus | "";
  date_from?: string;
  date_to?: string;
  sort_by?: DeliverySortField;
  sort_order?: SortOrder;
  page?: number;
  page_size?: number;
}

export async function listDeliveries(
  params: ListDeliveriesParams,
  signal?: AbortSignal
): Promise<DeliveryListResponse> {
  const query = new URLSearchParams();
  if (params.search?.trim()) query.set("search", params.search.trim());
  if (params.status) query.set("status", params.status);
  if (params.date_from) query.set("date_from", params.date_from);
  if (params.date_to) query.set("date_to", params.date_to);
  if (params.sort_by) query.set("sort_by", params.sort_by);
  if (params.sort_order) query.set("sort_order", params.sort_order);
  if (params.page) query.set("page", String(params.page));
  if (params.page_size) query.set("page_size", String(params.page_size));

  const response = await fetch(
    `${API_BASE_URL}/api/v1/deliveries?${query.toString()}`,
    {
      method: "GET",
      headers: getAuthHeaders(),
      cache: "no-store",
      signal,
    }
  );
  return handleResponse<DeliveryListResponse>(response);
}

export async function getDeliveryDetail(
  deliveryId: string,
  signal?: AbortSignal
): Promise<DeliveryDetail> {
  const response = await fetch(`${API_BASE_URL}/api/v1/deliveries/${deliveryId}`, {
    method: "GET",
    headers: getAuthHeaders(),
    cache: "no-store",
    signal,
  });
  return handleResponse<DeliveryDetail>(response);
}

export async function updateDeliveryStatus(
  deliveryId: string,
  payload: {
    status: DeliveryTransitionTarget;
    failure_reason?: string | null;
    notes?: string | null;
  }
): Promise<DeliveryDetail> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/deliveries/${deliveryId}/status`,
    {
      method: "PATCH",
      headers: getAuthHeaders(),
      body: JSON.stringify(payload),
    }
  );
  return handleResponse<DeliveryDetail>(response);
}
