export type AssistantRole = "user" | "assistant";

export interface AssistantPendingAction {
  id: string;
  product_id: string;
  product_name: string;
  sku: string;
  unit: string;
  operation: "stock_in";
  quantity: number;
  current_stock: number;
  expected_stock: number;
  status: "pending" | "confirmed" | "cancelled" | "expired";
  expires_at: string;
}

export interface AssistantMessage {
  id: string;
  role: AssistantRole;
  content: string;
  tools_used: string[];
  pending_action?: AssistantPendingAction | null;
  created_at: string;
}

export interface AssistantConversationSummary {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface AssistantConversationDetail {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  messages: AssistantMessage[];
}

export interface AssistantChatResponse {
  conversation_id: string;
  conversation_title: string;
  reply: AssistantMessage;
  tools_used: string[];
}
