"use client";

import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import {
  AlertCircle,
  Bot,
  MessageSquare,
  Plus,
  Send,
  ShieldCheck,
  Trash2,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { MarkdownMessage } from "@/components/assistant/markdown-message";
import {
  deleteAssistantConversation,
  confirmInventoryAction,
  cancelInventoryAction,
  getAssistantConversation,
  listAssistantConversations,
  sendAssistantChat,
} from "@/lib/assistant-api";
import { ApiError } from "@/lib/inventory-api";
import type {
  AssistantConversationSummary,
  AssistantMessage,
} from "@/types/assistant";

const SUGGESTED_QUESTIONS = [
  "What are my top-selling products this month?",
  "Which products are running low on stock?",
  "Which retailers have the highest outstanding dues?",
  "How much payment did I collect this week?",
  "How many orders are awaiting approval?",
  "Show me my delivery performance.",
];

export default function AiAssistantPage() {
  const [conversations, setConversations] = useState<AssistantConversationSummary[]>([]);
  const [activeConversationId, setActiveConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<AssistantMessage[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionLoading, setActionLoading] = useState<string | null>(null);
  const endRef = useRef<HTMLDivElement | null>(null);
  const nextTempIdRef = useRef(0);

  const loadConversationList = useCallback(() => {
    const controller = new AbortController();
    listAssistantConversations(controller.signal)
      .then((list) => {
        setConversations(list);
        setHistoryLoading(false);
      })
      .catch((err) => {
        if (!controller.signal.aborted) {
          setHistoryLoading(false);
          setError(
            err instanceof ApiError
              ? err.message
              : "Unable to load AI conversation history."
          );
        }
      });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    return loadConversationList();
  }, [loadConversationList]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  async function handleSelectConversation(id: string) {
    setError(null);
    setActiveConversationId(id);
    try {
      const detail = await getAssistantConversation(id);
      setMessages(detail.messages);
    } catch (err: unknown) {
      setError(
        err instanceof ApiError ? err.message : "Unable to load conversation."
      );
    }
  }

  function handleNewConversation() {
    setActiveConversationId(null);
    setMessages([]);
    setError(null);
  }

  async function handleClearConversation() {
    if (!activeConversationId) {
      setMessages([]);
      setError(null);
      return;
    }
    try {
      await deleteAssistantConversation(activeConversationId);
      setConversations((prev) => prev.filter((c) => c.id !== activeConversationId));
      setActiveConversationId(null);
      setMessages([]);
      setError(null);
    } catch (err: unknown) {
      setError(
        err instanceof ApiError ? err.message : "Unable to clear conversation."
      );
    }
  }

  async function handleConfirmAction(actionId: string) {
    setActionLoading(actionId);
    setError(null);
    try {
      const result = await confirmInventoryAction(actionId);
      setMessages((prev) =>
        prev.map((msg) =>
          msg.pending_action?.id === actionId
            ? { ...msg, pending_action: result.action }
            : msg
        )
      );
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Unable to confirm stock update.");
    } finally {
      setActionLoading(null);
    }
  }

  async function handleCancelAction(actionId: string) {
    setActionLoading(actionId);
    setError(null);
    try {
      const result = await cancelInventoryAction(actionId);
      setMessages((prev) =>
        prev.map((msg) =>
          msg.pending_action?.id === actionId
            ? { ...msg, pending_action: result.action }
            : msg
        )
      );
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Unable to cancel stock update.");
    } finally {
      setActionLoading(null);
    }
  }

  async function submitMessage(text: string) {
    const trimmed = text.trim();
    if (!trimmed || sending) return;

    setError(null);
    setSending(true);
    setInput("");

    nextTempIdRef.current += 1;
    const tempSeq = nextTempIdRef.current;
    const optimisticUserMsg: AssistantMessage = {
      id: `temp-${tempSeq}`,
      role: "user",
      content: trimmed,
      tools_used: [],
      created_at: "",
    };
    setMessages((prev) => [...prev, optimisticUserMsg]);

    try {
      const res = await sendAssistantChat(trimmed, activeConversationId);
      setActiveConversationId(res.conversation_id);
      setMessages((prev) => [
        ...prev.filter((m) => m.id !== optimisticUserMsg.id),
        { ...optimisticUserMsg, id: `user-${tempSeq}` },
        res.reply,
      ]);
      loadConversationList();
    } catch (err: unknown) {
      setMessages((prev) => prev.filter((m) => m.id !== optimisticUserMsg.id));
      setInput(trimmed);
      setError(
        err instanceof ApiError
          ? err.message
          : "Unable to reach the AI Assistant service."
      );
    } finally {
      setSending(false);
    }
  }

  function handleFormSubmit(event: FormEvent) {
    event.preventDefault();
    void submitMessage(input);
  }

  return (
    <div className="mx-auto max-w-7xl space-y-4">
      {/* Header */}
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-lg font-semibold tracking-tight text-[#242424]">
            AI Business Assistant
          </h2>
          <p className="text-xs text-[#737373]">
            Ask questions about your live inventory, sales, dues, approvals, and deliveries.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Badge variant="default">
            <ShieldCheck className="h-3 w-3" />
            Read-only · Grounded in StockSync DB
          </Badge>
          {messages.length > 0 || activeConversationId ? (
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={handleClearConversation}
            >
              <Trash2 className="h-3.5 w-3.5 text-[#FF6B6B]" />
              Clear Chat
            </Button>
          ) : null}
        </div>
      </div>

      {/* Main Layout */}
      <div className="grid gap-4 lg:grid-cols-12">
        {/* Conversations Sidebar */}
        <Card className="flex flex-col lg:col-span-3">
          <div className="flex items-center justify-between border-b border-[#EAEAEA] px-4 py-3">
            <span className="text-xs font-semibold text-[#242424]">Sessions</span>
            <Button type="button" variant="outline" size="sm" onClick={handleNewConversation}>
              <Plus className="h-3.5 w-3.5" />
              New
            </Button>
          </div>
          <div className="max-h-[60vh] flex-1 overflow-y-auto p-2">
            {historyLoading ? (
              <p className="p-3 text-xs text-[#737373]">Loading sessions...</p>
            ) : conversations.length === 0 ? (
              <p className="p-3 text-xs text-[#737373]">
                No saved conversations yet.
              </p>
            ) : (
              <div className="space-y-1">
                {conversations.map((conv) => {
                  const active = conv.id === activeConversationId;
                  return (
                    <button
                      key={conv.id}
                      type="button"
                      onClick={() => void handleSelectConversation(conv.id)}
                      className={`flex w-full items-center gap-2 rounded-md px-2.5 py-2 text-left text-xs transition-colors ${
                        active
                          ? "bg-[#FFEDD5]/60 font-medium text-[#AA0003]"
                          : "text-[#242424] hover:bg-[#F8F8F8]"
                      }`}
                    >
                      <MessageSquare className="h-3.5 w-3.5 shrink-0 text-[#737373]" />
                      <span className="truncate">{conv.title}</span>
                    </button>
                  );
                })}
              </div>
            )}
          </div>
        </Card>

        {/* Chat Panel */}
        <Card className="flex min-h-[540px] flex-col lg:col-span-9">
          <div className="flex-1 space-y-4 overflow-y-auto p-5">
            {messages.length === 0 ? (
              <div className="flex h-full flex-col items-center justify-center py-8 text-center">
                <div className="flex h-10 w-10 items-center justify-center rounded-md border border-[#EAEAEA] bg-[#F8F8F8] text-[#AA0003]">
                  <Bot className="h-5 w-5" />
                </div>
                <h3 className="mt-3 text-sm font-semibold text-[#242424]">
                  Ask StockSync AI about your wholesale business
                </h3>
                <p className="mt-1 max-w-md text-xs text-[#737373]">
                  Answers are retrieved from your authenticated business records via read-only tools.
                </p>

                <div className="mt-6 grid w-full max-w-2xl gap-2 sm:grid-cols-2">
                  {SUGGESTED_QUESTIONS.map((q) => (
                    <button
                      key={q}
                      type="button"
                      onClick={() => void submitMessage(q)}
                      disabled={sending}
                      className="rounded-md border border-[#EAEAEA] bg-[#F8F8F8] px-3.5 py-2.5 text-left text-xs font-medium text-[#242424] transition-colors hover:border-[#AA0003]/30 hover:bg-[#FFEDD5]/40"
                    >
                      {q}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <>
                {messages.map((msg) => (
                  <div
                    key={msg.id}
                    className={`flex ${
                      msg.role === "user" ? "justify-end" : "justify-start"
                    }`}
                  >
                    <div
                      className={`max-w-[85%] rounded-lg px-4 py-3 text-[13px] leading-relaxed ${
                        msg.role === "user"
                          ? "bg-[#AA0003] text-white"
                          : "border border-[#EAEAEA] bg-[#F8F8F8] text-[#242424]"
                      }`}
                    >
                      {msg.role === "assistant" ? (
                        <MarkdownMessage content={msg.content} />
                      ) : (
                        <p className="whitespace-pre-wrap">{msg.content}</p>
                      )}
                      {msg.role === "assistant" && msg.tools_used.length > 0 ? (
                        <div className="mt-2 flex flex-wrap gap-1 border-t border-[#EAEAEA] pt-2">
                          {msg.tools_used.map((tool) => (
                            <Badge key={tool} variant="neutral">
                              {tool}
                            </Badge>
                          ))}
                        </div>
                      ) : null}
                      {msg.pending_action ? (
                        <div className="mt-3 rounded-md border border-[#EAEAEA] bg-white p-3 text-[#242424]">
                          <div className="text-xs font-semibold">Inventory Update</div>
                          <dl className="mt-2 grid grid-cols-2 gap-x-3 gap-y-1 text-xs">
                            <dt className="text-[#737373]">Product</dt>
                            <dd>{msg.pending_action.product_name}</dd>
                            <dt className="text-[#737373]">SKU</dt>
                            <dd className="font-mono">{msg.pending_action.sku}</dd>
                            <dt className="text-[#737373]">Operation</dt>
                            <dd>Stock In</dd>
                            <dt className="text-[#737373]">Quantity</dt>
                            <dd>{msg.pending_action.quantity} {msg.pending_action.unit}</dd>
                            <dt className="text-[#737373]">Current stock</dt>
                            <dd>{msg.pending_action.current_stock}</dd>
                            <dt className="text-[#737373]">Expected stock</dt>
                            <dd>{msg.pending_action.expected_stock}</dd>
                          </dl>
                          {msg.pending_action.status === "pending" ? (
                            <div className="mt-3 flex gap-2">
                              <Button
                                type="button"
                                size="sm"
                                disabled={actionLoading === msg.pending_action.id}
                                onClick={() => void handleConfirmAction(msg.pending_action!.id)}
                              >
                                Confirm Stock Update
                              </Button>
                              <Button
                                type="button"
                                variant="outline"
                                size="sm"
                                disabled={actionLoading === msg.pending_action.id}
                                onClick={() => void handleCancelAction(msg.pending_action!.id)}
                              >
                                Cancel
                              </Button>
                            </div>
                          ) : (
                            <p className="mt-3 text-xs font-medium text-[#737373]">
                              {msg.pending_action.status === "confirmed"
                                ? "Stock update completed."
                                : msg.pending_action.status === "cancelled"
                                  ? "Stock update cancelled."
                                  : "This stock update has expired."}
                            </p>
                          )}
                        </div>
                      ) : null}
                    </div>
                  </div>
                ))}

                {sending ? (
                  <div className="flex justify-start">
                    <div className="rounded-lg border border-[#EAEAEA] bg-[#F8F8F8] px-4 py-3 text-xs text-[#737373]">
                      Checking StockSync records and generating reply...
                    </div>
                  </div>
                ) : null}
              </>
            )}
            <div ref={endRef} />
          </div>

          {error ? (
            <div className="mx-5 mb-3 flex items-center gap-2 rounded-md border border-[#FF6B6B]/40 bg-[#FF6B6B]/10 px-3.5 py-2.5 text-xs font-medium text-[#AA0003]">
              <AlertCircle className="h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          ) : null}

          <form
            onSubmit={handleFormSubmit}
            className="flex items-center gap-2 border-t border-[#EAEAEA] bg-white p-4"
          >
            <Input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about sales, low stock, retailer dues, pending approvals, or deliveries..."
              disabled={sending}
              className="flex-1"
            />
            <Button type="submit" disabled={sending || !input.trim()}>
              <Send className="h-3.5 w-3.5" />
              Send
            </Button>
          </form>
        </Card>
      </div>
    </div>
  );
}
