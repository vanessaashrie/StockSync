import { Badge } from "@/components/ui/badge";
import type { OrderSource, OrderStatus } from "@/types/order";

const STATUS_META: Record<
  OrderStatus,
  { label: string; variant: "default" | "accent" | "success" | "warning" | "neutral" }
> = {
  received: { label: "Received", variant: "neutral" },
  processing: { label: "Processing", variant: "neutral" },
  needs_clarification: { label: "Needs Clarification", variant: "warning" },
  pending_approval: { label: "Pending Approval", variant: "warning" },
  confirmed: { label: "Confirmed", variant: "success" },
  approved: { label: "Confirmed", variant: "success" },
  scheduled: { label: "Scheduled", variant: "default" },
  dispatched: { label: "Dispatched", variant: "default" },
  delivered: { label: "Delivered", variant: "success" },
  rejected: { label: "Rejected", variant: "accent" },
  cancelled: { label: "Cancelled", variant: "accent" },
};

export function OrderStatusBadge({ status }: { status: OrderStatus }) {
  const meta = STATUS_META[status] ?? { label: status, variant: "neutral" as const };
  return <Badge variant={meta.variant}>{meta.label}</Badge>;
}

export function formatOrderSource(source: OrderSource): string {
  if (source === "dashboard") return "Manual";
  if (source === "whatsapp") return "WhatsApp";
  return "AI Assistant";
}
