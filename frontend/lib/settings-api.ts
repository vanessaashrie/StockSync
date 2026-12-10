import { API_BASE_URL } from "@/lib/api";
import { notifyUnauthorized } from "@/lib/auth-api";
import { ApiError } from "@/lib/inventory-api";

export interface AutoApprovalSettings {
  auto_approval_enabled: boolean;
  auto_approval_limit: string;
}

function getAuthHeaders(): HeadersInit {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    Accept: "application/json",
  };
  if (typeof window !== "undefined") {
    const token = window.localStorage.getItem("stocksync_access_token");
    if (token) headers.Authorization = `Bearer ${token}`;
  }
  return headers;
}

async function handleResponse<T>(response: Response): Promise<T> {
  let body: { detail?: unknown } | null = null;
  try {
    body = (await response.json()) as { detail?: unknown };
  } catch {
    body = null;
  }
  if (!response.ok) {
    if (response.status === 401) notifyUnauthorized();
    throw new ApiError(
      typeof body?.detail === "string" ? body.detail : `Request failed with status ${response.status}`,
      response.status
    );
  }
  return body as T;
}

export async function getAutoApprovalSettings(): Promise<AutoApprovalSettings> {
  const response = await fetch(`${API_BASE_URL}/api/v1/settings/auto-approval`, {
    headers: getAuthHeaders(),
    cache: "no-store",
  });
  return handleResponse<AutoApprovalSettings>(response);
}

export async function updateAutoApprovalSettings(
  payload: AutoApprovalSettings
): Promise<AutoApprovalSettings> {
  const response = await fetch(`${API_BASE_URL}/api/v1/settings/auto-approval`, {
    method: "PUT",
    headers: getAuthHeaders(),
    body: JSON.stringify(payload),
  });
  return handleResponse<AutoApprovalSettings>(response);
}
