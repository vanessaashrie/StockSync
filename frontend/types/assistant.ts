export type AssistantRole = "user" | "assistant";

export interface AssistantMessage {
  id: string;
  role: AssistantRole;
  content: string;
  tools_used: string[];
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
