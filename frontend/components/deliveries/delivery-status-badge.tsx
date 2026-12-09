import { Badge } from "@/components/ui/badge";
import type { DeliveryStatus } from "@/types/delivery";

const STATUS_META: Record<
  DeliveryStatus,
  { label: string; variant: "default" | "accent" | "success" | "warning" | "neutral" }
> = {
  scheduled: { label: "Scheduled", variant: "warning" },
  dispatched: { label: "Dispatched", variant: "default" },
  delivered: { label: "Delivered", variant: "success" },
  failed: { label: "Failed", variant: "accent" },
};

export function DeliveryStatusBadge({ status }: { status: DeliveryStatus }) {
  const meta = STATUS_META[status] ?? { label: status, variant: "neutral" as const };
  return <Badge variant={meta.variant}>{meta.label}</Badge>;
}
