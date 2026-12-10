import { API_BASE_URL } from "@/lib/api";
import { notifyUnauthorized } from "@/lib/auth-api";
import { ApiError } from "@/lib/inventory-api";
import type {
  AssistantChatResponse,
  AssistantConversationDetail,
  AssistantConversationSummary,
  AssistantPendingAction,
} from "@/types/assistant";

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
        : `Request failed with status ${response.status}`;
    throw new ApiError(message, response.status, body?.code);
  }

  return body as T;
}

export async function sendAssistantChat(
  message: string,
  conversationId: string | null
): Promise<AssistantChatResponse> {
  const response = await fetch(`${API_BASE_URL}/api/v1/assistant/chat`, {
    method: "POST",
    headers: getAuthHeaders(),
    body: JSON.stringify({
      message,
      conversation_id: conversationId,
    }),
  });
  return handleResponse<AssistantChatResponse>(response);
}

export async function listAssistantConversations(
  signal?: AbortSignal
): Promise<AssistantConversationSummary[]> {
  const response = await fetch(`${API_BASE_URL}/api/v1/assistant/conversations`, {
    method: "GET",
    headers: getAuthHeaders(),
    cache: "no-store",
    signal,
  });
  return handleResponse<AssistantConversationSummary[]>(response);
}

export async function getAssistantConversation(
  conversationId: string,
  signal?: AbortSignal
): Promise<AssistantConversationDetail> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/assistant/conversations/${conversationId}`,
    {
      method: "GET",
      headers: getAuthHeaders(),
      cache: "no-store",
      signal,
    }
  );
  return handleResponse<AssistantConversationDetail>(response);
}

export async function deleteAssistantConversation(
  conversationId: string
): Promise<void> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/assistant/conversations/${conversationId}`,
    {
      method: "DELETE",
      headers: getAuthHeaders(),
    }
  );
  return handleResponse<void>(response);
}

export async function confirmInventoryAction(
  actionId: string
): Promise<{ action: AssistantPendingAction }> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/assistant/pending-actions/${actionId}/confirm`,
    {
      method: "POST",
      headers: getAuthHeaders(),
    }
  );
  return handleResponse<{ action: AssistantPendingAction }>(response);
}

export async function cancelInventoryAction(
  actionId: string
): Promise<{ action: AssistantPendingAction }> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/assistant/pending-actions/${actionId}/cancel`,
    {
      method: "POST",
      headers: getAuthHeaders(),
    }
  );
  return handleResponse<{ action: AssistantPendingAction }>(response);
}
