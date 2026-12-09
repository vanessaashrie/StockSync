"use client";

import { ShieldCheck } from "lucide-react";
import { PagePlaceholder } from "@/components/layout/page-placeholder";

export default function ApprovalsPage() {
  return (
    <PagePlaceholder
      title="Order Approvals Queue"
      description="Human-in-the-loop review required before inventory deduction or dispatch."
      milestoneNote="Planned: Milestone 3"
      icon={ShieldCheck}
      plannedCapabilities={[
        "Review AI-extracted order drafts with matched catalog SKUs and backend-calculated totals.",
        "Edit quantities, approve, or reject orders with transactional stock re-validation.",
        "Schedule delivery date against daily delivery capacity and notify the retailer via WhatsApp.",
      ]}
    />
  );
}
