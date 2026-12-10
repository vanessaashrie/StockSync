import { API_BASE_URL } from "@/lib/api";
import { notifyUnauthorized } from "@/lib/auth-api";
import { ApiError } from "@/lib/inventory-api";
import type {
  BalanceStatusFilter,
  Retailer,
  RetailerCreatePayload,
  RetailerListResponse,
  RetailerProfileResponse,
  RetailerSortField,
  RetailerUpdatePayload,
  SortOrder,
} from "@/types/retailer";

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

export interface ListRetailersParams {
  search?: string;
  balance_status?: BalanceStatusFilter;
  sort_by?: RetailerSortField;
  sort_order?: SortOrder;
  page?: number;
  page_size?: number;
}

export async function listRetailers(
  params: ListRetailersParams,
  signal?: AbortSignal
): Promise<RetailerListResponse> {
  const query = new URLSearchParams();
  if (params.search?.trim()) query.set("search", params.search.trim());
  if (params.balance_status) query.set("balance_status", params.balance_status);
  if (params.sort_by) query.set("sort_by", params.sort_by);
  if (params.sort_order) query.set("sort_order", params.sort_order);
  if (params.page) query.set("page", String(params.page));
  if (params.page_size) query.set("page_size", String(params.page_size));

  const response = await fetch(
    `${API_BASE_URL}/api/v1/retailers?${query.toString()}`,
    {
      method: "GET",
      headers: getAuthHeaders(),
      cache: "no-store",
      signal,
    }
  );
  return handleResponse<RetailerListResponse>(response);
}

export async function createRetailer(
  payload: RetailerCreatePayload
): Promise<Retailer> {
  const response = await fetch(`${API_BASE_URL}/api/v1/retailers`, {
    method: "POST",
    headers: getAuthHeaders(),
    body: JSON.stringify(payload),
  });
  return handleResponse<Retailer>(response);
}

export async function getRetailerProfile(
  retailerId: string,
  signal?: AbortSignal
): Promise<RetailerProfileResponse> {
  const response = await fetch(`${API_BASE_URL}/api/v1/retailers/${retailerId}`, {
    method: "GET",
    headers: getAuthHeaders(),
    cache: "no-store",
    signal,
  });
  return handleResponse<RetailerProfileResponse>(response);
}

export async function updateRetailer(
  retailerId: string,
  payload: RetailerUpdatePayload
): Promise<Retailer> {
  const response = await fetch(`${API_BASE_URL}/api/v1/retailers/${retailerId}`, {
    method: "PATCH",
    headers: getAuthHeaders(),
    body: JSON.stringify(payload),
  });
  return handleResponse<Retailer>(response);
}

export async function deleteRetailer(retailerId: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/v1/retailers/${retailerId}`, {
    method: "DELETE",
    headers: getAuthHeaders(),
  });
  return handleResponse<void>(response);
}
