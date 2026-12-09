"use client";

import { BarChart3 } from "lucide-react";
import { PagePlaceholder } from "@/components/layout/page-placeholder";

export default function AnalyticsPage() {
  return (
    <PagePlaceholder
      title="Sales & Inventory Analytics"
      description="Analyze top-selling SKUs, retailer order frequency, and stock velocity."
      milestoneNote="Planned: Milestone 4"
      icon={BarChart3}
      plannedCapabilities={[
        "Daily and weekly revenue charts powered by Recharts and aggregated SQL queries.",
        "Low-stock turnover alerts and reorder forecasting.",
        "Approval turnaround and delivery capacity utilization metrics.",
      ]}
    />
  );
}
