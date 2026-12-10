import { API_BASE_URL } from "@/lib/api";
import type { AuthMeResponse, OnboardingPayload } from "@/types/auth";

export const ACCESS_TOKEN_STORAGE_KEY = "stocksync_access_token";
export const AUTH_UNAUTHORIZED_EVENT = "stocksync:unauthorized";

export function setStoredAccessToken(token: string | null): void {
  if (typeof window === "undefined") return;
  if (token) {
    window.localStorage.setItem(ACCESS_TOKEN_STORAGE_KEY, token);
  } else {
    window.localStorage.removeItem(ACCESS_TOKEN_STORAGE_KEY);
  }
}

export function getStoredAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(ACCESS_TOKEN_STORAGE_KEY);
}

export function notifyUnauthorized(): void {
  if (typeof window === "undefined") return;
  window.dispatchEvent(new CustomEvent(AUTH_UNAUTHORIZED_EVENT));
}

async function parseError(response: Response): Promise<Error> {
  try {
    const body = (await response.json()) as { detail?: unknown };
    if (typeof body?.detail === "string") {
      return new Error(body.detail);
    }
    if (Array.isArray(body?.detail)) {
      return new Error(
        body.detail.map((item: { msg?: string }) => item.msg || "Validation error").join(", ")
      );
    }
  } catch {
    // Ignore parse error
  }
  return new Error(`Request failed with status ${response.status}`);
}

export async function fetchAuthMe(
  accessToken: string,
  signal?: AbortSignal
): Promise<AuthMeResponse> {
  const response = await fetch(`${API_BASE_URL}/api/v1/auth/me`, {
    method: "GET",
    headers: {
      Accept: "application/json",
      Authorization: `Bearer ${accessToken}`,
    },
    cache: "no-store",
    signal,
  });

  if (response.status === 401) {
    notifyUnauthorized();
  }
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as AuthMeResponse;
}

export async function completeBusinessOnboarding(
  accessToken: string,
  payload: OnboardingPayload
): Promise<AuthMeResponse> {
  const response = await fetch(`${API_BASE_URL}/api/v1/auth/onboarding`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify(payload),
  });

  if (response.status === 401) {
    notifyUnauthorized();
  }
  if (!response.ok) {
    throw await parseError(response);
  }
  return (await response.json()) as AuthMeResponse;
}
