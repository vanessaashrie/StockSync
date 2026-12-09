"use client";

import { ClipboardList } from "lucide-react";
import { PagePlaceholder } from "@/components/layout/page-placeholder";

export default function OrdersPage() {
  return (
    <PagePlaceholder
      title="Wholesale Orders"
      description="Track order drafts from WhatsApp and dashboard intake through delivery."
      milestoneNote="Planned: Milestone 2–3"
      icon={ClipboardList}
      plannedCapabilities={[
        "Filter orders by status: pending_approval, approved, scheduled, dispatched, delivered.",
        "Inspect line-item price and SKU snapshots preserved at order creation.",
        "Track order source (WhatsApp, Dashboard, AI Assistant) with message idempotency.",
      ]}
    />
  );
}
