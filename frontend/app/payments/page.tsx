"use client";

import { IndianRupee } from "lucide-react";
import { PagePlaceholder } from "@/components/layout/page-placeholder";

export default function PaymentsPage() {
  return (
    <PagePlaceholder
      title="Payments & Receivables"
      description="Monitor retailer dues, credit exposure, and payment settlements."
      milestoneNote="Planned: Milestone 4"
      icon={IndianRupee}
      plannedCapabilities={[
        "Record cash, UPI, and bank-transfer payments against retailer balances.",
        "Track overdue invoices and remaining credit headroom per retailer.",
        "Send automated payment reminders through approved WhatsApp templates.",
      ]}
    />
  );
}
