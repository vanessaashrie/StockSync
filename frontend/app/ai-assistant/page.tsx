"use client";

import { Bot } from "lucide-react";
import { PagePlaceholder } from "@/components/layout/page-placeholder";

export default function AiAssistantPage() {
  return (
    <PagePlaceholder
      title="AI Business Assistant"
      description="Gemini-powered assistant for natural-language and Hinglish business queries."
      milestoneNote="Planned: Milestone 3–4"
      icon={Bot}
      plannedCapabilities={[
        "Parse Hinglish WhatsApp order messages into structured, Pydantic-validated drafts.",
        "Answer wholesaler questions via strictly scoped backend read-only tools.",
        "Guard against prompt injection—AI can never approve orders or execute SQL.",
      ]}
    />
  );
}
