import { API_BASE_URL } from "@/lib/api";
import { notifyUnauthorized } from "@/lib/auth-api";
import { ApiError } from "@/lib/inventory-api";
import type {
  AnalyticsOverview,
  DatePreset,
  DeliveryAnalytics,
  PaymentAnalytics,
  ProductAnalytics,
  RetailerAnalytics,
  SalesAnalytics,
  SalesGranularity,
} from "@/types/analytics";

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

async function fetchAnalytics<T>(path: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "GET",
    headers: getAuthHeaders(),
    cache: "no-store",
    signal,
  });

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
        : `Request failed with status ${response.status}`;
    throw new ApiError(message, response.status, body?.code);
  }

  return body as T;
}

export interface AnalyticsRangeParams {
  preset: DatePreset;
  date_from?: string;
  date_to?: string;
}

function buildRangeQuery(params: AnalyticsRangeParams): URLSearchParams {
  const query = new URLSearchParams();
  query.set("preset", params.preset);
  if (params.preset === "custom") {
    if (params.date_from) query.set("date_from", params.date_from);
    if (params.date_to) query.set("date_to", params.date_to);
  }
  return query;
}

export function getAnalyticsOverview(
  params: AnalyticsRangeParams,
  signal?: AbortSignal
): Promise<AnalyticsOverview> {
  const query = buildRangeQuery(params);
  return fetchAnalytics<AnalyticsOverview>(
    `/api/v1/analytics/overview?${query.toString()}`,
    signal
  );
}

export function getSalesAnalytics(
  params: AnalyticsRangeParams & { granularity: SalesGranularity },
  signal?: AbortSignal
): Promise<SalesAnalytics> {
  const query = buildRangeQuery(params);
  query.set("granularity", params.granularity);
  return fetchAnalytics<SalesAnalytics>(
    `/api/v1/analytics/sales?${query.toString()}`,
    signal
  );
}

export function getProductAnalytics(
  params: AnalyticsRangeParams & { page?: number; page_size?: number },
  signal?: AbortSignal
): Promise<ProductAnalytics> {
  const query = buildRangeQuery(params);
  if (params.page) query.set("page", String(params.page));
  if (params.page_size) query.set("page_size", String(params.page_size));
  return fetchAnalytics<ProductAnalytics>(
    `/api/v1/analytics/products?${query.toString()}`,
    signal
  );
}

export function getRetailerAnalytics(
  params: AnalyticsRangeParams & { page?: number; page_size?: number },
  signal?: AbortSignal
): Promise<RetailerAnalytics> {
  const query = buildRangeQuery(params);
  if (params.page) query.set("page", String(params.page));
  if (params.page_size) query.set("page_size", String(params.page_size));
  return fetchAnalytics<RetailerAnalytics>(
    `/api/v1/analytics/retailers?${query.toString()}`,
    signal
  );
}

export function getPaymentAnalytics(
  params: AnalyticsRangeParams,
  signal?: AbortSignal
): Promise<PaymentAnalytics> {
  const query = buildRangeQuery(params);
  return fetchAnalytics<PaymentAnalytics>(
    `/api/v1/analytics/payments?${query.toString()}`,
    signal
  );
}

export function getDeliveryAnalytics(
  params: AnalyticsRangeParams,
  signal?: AbortSignal
): Promise<DeliveryAnalytics> {
  const query = buildRangeQuery(params);
  return fetchAnalytics<DeliveryAnalytics>(
    `/api/v1/analytics/deliveries?${query.toString()}`,
    signal
  );
}
