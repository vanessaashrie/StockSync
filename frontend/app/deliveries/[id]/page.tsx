"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  ArrowLeft,
  Calendar,
  CheckCircle2,
  MapPin,
  Phone,
  Store,
  Truck,
  XCircle,
} from "lucide-react";
import { DeliveryStatusBadge } from "@/components/deliveries/delivery-status-badge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { getDeliveryDetail, updateDeliveryStatus } from "@/lib/delivery-api";
import { ApiError } from "@/lib/inventory-api";
import type { DeliveryDetail, DeliveryTransitionTarget } from "@/types/delivery";

const CURRENCY_FORMATTER = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  minimumFractionDigits: 2,
});

function DeliveryDetailContent() {
  const params = useParams<{ id: string }>();
  const deliveryId = params.id;

  const [delivery, setDelivery] = useState<DeliveryDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadTick, setReloadTick] = useState(0);

  const [pendingAction, setPendingAction] =
    useState<DeliveryTransitionTarget | null>(null);
  const [failureReason, setFailureReason] = useState("");
  const [actionNotes, setActionNotes] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [modalError, setModalError] = useState<string | null>(null);

  const refreshDelivery = useCallback(() => {
    setLoading(true);
    setReloadTick((prev) => prev + 1);
  }, []);

  useEffect(() => {
    if (!deliveryId) return;
    const controller = new AbortController();

    getDeliveryDetail(deliveryId, controller.signal)
      .then((res) => {
        setDelivery(res);
        setError(null);
        setLoading(false);
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        setDelivery(null);
        setError(
          err instanceof ApiError ? err.message : "Unable to load delivery details."
        );
        setLoading(false);
      });

    return () => controller.abort();
  }, [deliveryId, reloadTick]);

  async function handleConfirmTransition() {
    if (!delivery || !pendingAction) return;
    setModalError(null);

    if (pendingAction === "failed" && failureReason.trim().length < 3) {
      setModalError("Please enter a failure reason (at least 3 characters).");
      return;
    }

    setSubmitting(true);
    try {
      const updated = await updateDeliveryStatus(delivery.id, {
        status: pendingAction,
        failure_reason:
          pendingAction === "failed" ? failureReason.trim() : null,
        notes: actionNotes.trim() || null,
      });
      setDelivery(updated);
      setPendingAction(null);
      setFailureReason("");
      setActionNotes("");
    } catch (err: unknown) {
      setModalError(
        err instanceof ApiError
          ? err.message
          : "Unable to update delivery status."
      );
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) {
    return (
      <div className="mx-auto max-w-5xl">
        <Card className="p-10 text-center text-xs text-[#737373]">
          Loading delivery details...
        </Card>
      </div>
    );
  }

  if (error || !delivery) {
    return (
      <div className="mx-auto max-w-3xl space-y-4">
        <Link
          href="/deliveries"
          className="inline-flex items-center gap-1.5 text-xs font-medium text-[#737373] hover:text-[#242424]"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to Deliveries
        </Link>
        <Card className="flex flex-col items-center gap-3 p-10 text-center">
          <AlertCircle className="h-6 w-6 text-[#AA0003]" />
          <p className="text-sm font-semibold text-[#242424]">
            Unable to load delivery
          </p>
          <p className="text-xs text-[#737373]">{error}</p>
          <Button type="button" variant="outline" size="sm" onClick={refreshDelivery}>
            Retry
          </Button>
        </Card>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-5xl space-y-5">
      {/* Header */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <Link
            href="/deliveries"
            className="inline-flex items-center gap-1.5 text-xs font-medium text-[#737373] hover:text-[#242424]"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Deliveries
          </Link>
          <div className="mt-1 flex flex-wrap items-center gap-2.5">
            <h2 className="font-mono text-lg font-semibold tracking-tight text-[#242424]">
              {delivery.delivery_reference}
            </h2>
            <DeliveryStatusBadge status={delivery.status} />
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {delivery.allowed_transitions.includes("dispatched") ? (
            <Button
              type="button"
              size="sm"
              onClick={() => {
                setModalError(null);
                setPendingAction("dispatched");
              }}
            >
              <Truck className="h-3.5 w-3.5" />
              Mark as Dispatched
            </Button>
          ) : null}
          {delivery.allowed_transitions.includes("delivered") ? (
            <Button
              type="button"
              size="sm"
              onClick={() => {
                setModalError(null);
                setPendingAction("delivered");
              }}
            >
              <CheckCircle2 className="h-3.5 w-3.5" />
              Mark as Delivered
            </Button>
          ) : null}
          {delivery.allowed_transitions.includes("failed") ? (
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => {
                setModalError(null);
                setPendingAction("failed");
              }}
            >
              <XCircle className="h-3.5 w-3.5 text-[#FF6B6B]" />
              Mark as Failed
            </Button>
          ) : null}
        </div>
      </div>

      {/* Failure Banner */}
      {delivery.status === "failed" && delivery.failure_reason ? (
        <div className="rounded-lg border border-[#FF6B6B]/40 bg-[#FF6B6B]/10 p-4 text-xs">
          <p className="font-semibold text-[#AA0003]">Delivery Failed</p>
          <p className="mt-1 text-[#242424]">Reason: {delivery.failure_reason}</p>
        </div>
      ) : null}

      {/* Snapshot & Timestamps */}
      <div className="grid gap-5 lg:grid-cols-12">
        <Card className="lg:col-span-6">
          <CardHeader className="border-b border-[#EAEAEA] pb-3">
            <CardTitle>Destination Snapshot</CardTitle>
            <CardDescription>
              Captured at order confirmation to preserve historical accuracy
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-2.5 pt-4 text-[13px]">
            <div className="flex items-center gap-2.5 font-medium text-[#242424]">
              <Store className="h-4 w-4 text-[#737373]" />
              <span>{delivery.retailer_name_snapshot}</span>
            </div>
            <div className="flex items-center gap-2.5 font-mono text-xs text-[#737373]">
              <Phone className="h-4 w-4" />
              <span>{delivery.retailer_phone_snapshot}</span>
            </div>
            <div className="flex items-start gap-2.5 text-xs text-[#737373]">
              <MapPin className="mt-0.5 h-4 w-4 shrink-0" />
              <span>
                {delivery.delivery_address_snapshot || "No delivery address recorded"}
              </span>
            </div>
            <div className="border-t border-[#EAEAEA] pt-2.5 text-xs">
              <span className="text-[#737373]">Linked Order: </span>
              <Link
                href={`/orders/${delivery.order_id}`}
                className="font-mono font-medium text-[#AA0003] hover:underline"
              >
                {delivery.order_number}
              </Link>
              <span className="ml-2 text-[#737373]">
                ({CURRENCY_FORMATTER.format(Number(delivery.order_total_amount))})
              </span>
            </div>
          </CardContent>
        </Card>

        <Card className="lg:col-span-6">
          <CardHeader className="border-b border-[#EAEAEA] pb-3">
            <CardTitle>Schedule & Timestamps</CardTitle>
            <CardDescription>Fulfillment milestones and notes</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2.5 pt-4 text-xs text-[#242424]">
            <div className="flex items-center justify-between">
              <span className="inline-flex items-center gap-1.5 text-[#737373]">
                <Calendar className="h-3.5 w-3.5" />
                Scheduled Date
              </span>
              <span className="font-medium">
                {delivery.scheduled_date
                  ? new Date(delivery.scheduled_date).toLocaleDateString("en-IN", {
                      dateStyle: "medium",
                    })
                  : "Not scheduled"}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-[#737373]">Dispatched At</span>
              <span className="font-medium">
                {delivery.dispatched_at
                  ? new Date(delivery.dispatched_at).toLocaleString("en-IN", {
                      dateStyle: "medium",
                      timeStyle: "short",
                    })
                  : "Pending"}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-[#737373]">Delivered At</span>
              <span className="font-medium">
                {delivery.delivered_at
                  ? new Date(delivery.delivered_at).toLocaleString("en-IN", {
                      dateStyle: "medium",
                      timeStyle: "short",
                    })
                  : "Pending"}
              </span>
            </div>
            <div className="border-t border-[#EAEAEA] pt-2">
              <span className="block text-[11px] font-medium text-[#737373]">
                Delivery Notes
              </span>
              <p className="mt-1 whitespace-pre-wrap text-xs text-[#242424]">
                {delivery.notes || "No delivery notes."}
              </p>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Items & Status Timeline */}
      <div className="grid gap-5 lg:grid-cols-12">
        <Card className="overflow-hidden lg:col-span-7">
          <CardHeader className="flex flex-row items-center justify-between border-b border-[#EAEAEA] pb-3">
            <CardTitle>Order Items</CardTitle>
            <Badge variant="neutral">{delivery.items.length} items</Badge>
          </CardHeader>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-[13px]">
              <thead className="border-b border-[#EAEAEA] bg-[#F8F8F8] text-[11px] font-medium uppercase tracking-wider text-[#737373]">
                <tr>
                  <th className="px-4 py-2.5">Product</th>
                  <th className="px-4 py-2.5">SKU</th>
                  <th className="px-4 py-2.5 text-right">Quantity</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EAEAEA] bg-white">
                {delivery.items.map((item) => (
                  <tr key={item.id}>
                    <td className="px-4 py-2.5 font-medium text-[#242424]">
                      {item.product_name_snapshot}
                    </td>
                    <td className="px-4 py-2.5 font-mono text-xs text-[#737373]">
                      {item.sku_snapshot}
                    </td>
                    <td className="px-4 py-2.5 text-right font-mono text-xs font-medium text-[#242424]">
                      {item.quantity}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>

        <Card className="lg:col-span-5">
          <CardHeader className="border-b border-[#EAEAEA] pb-3">
            <CardTitle>Status History</CardTitle>
          </CardHeader>
          <CardContent className="pt-4">
            <ul className="divide-y divide-[#EAEAEA]">
              {delivery.status_history.map((entry) => (
                <li
                  key={`${entry.status}-${entry.timestamp}`}
                  className="flex items-start justify-between gap-3 py-2.5 first:pt-0 last:pb-0"
                >
                  <div>
                    <p className="text-xs font-medium text-[#242424]">
                      {entry.label}
                    </p>
                    {entry.detail ? (
                      <p className="text-[11px] text-[#737373]">{entry.detail}</p>
                    ) : null}
                  </div>
                  <span className="shrink-0 text-[11px] text-[#737373]">
                    {new Date(entry.timestamp).toLocaleString("en-IN", {
                      dateStyle: "medium",
                      timeStyle: "short",
                    })}
                  </span>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      </div>

      {/* Confirmation Modal */}
      <Modal
        open={pendingAction !== null}
        onClose={() => setPendingAction(null)}
        title={
          pendingAction === "dispatched"
            ? `Dispatch ${delivery.delivery_reference}`
            : pendingAction === "delivered"
              ? `Complete ${delivery.delivery_reference}`
              : `Mark ${delivery.delivery_reference} as Failed`
        }
        description="Status transitions are recorded with timestamps and cannot be reversed once completed or failed."
      >
        <div className="space-y-4">
          {modalError ? (
            <div className="rounded-md border border-[#FF6B6B]/40 bg-[#FF6B6B]/10 px-3.5 py-2.5 text-xs font-medium text-[#AA0003]">
              {modalError}
            </div>
          ) : null}

          {pendingAction === "failed" ? (
            <div>
              <label className="mb-1.5 block text-xs font-medium text-[#242424]">
                Failure Reason *
              </label>
              <Input
                value={failureReason}
                onChange={(e) => setFailureReason(e.target.value)}
                placeholder="e.g. Shop closed, retailer unreachable"
                required
              />
            </div>
          ) : null}

          <div>
            <label className="mb-1.5 block text-xs font-medium text-[#242424]">
              Notes (Optional)
            </label>
            <Input
              value={actionNotes}
              onChange={(e) => setActionNotes(e.target.value)}
              placeholder="Driver name, vehicle, or handover note..."
            />
          </div>

          <div className="flex items-center justify-end gap-2 border-t border-[#EAEAEA] pt-4">
            <Button
              type="button"
              variant="outline"
              onClick={() => setPendingAction(null)}
              disabled={submitting}
            >
              Cancel
            </Button>
            <Button
              type="button"
              onClick={handleConfirmTransition}
              disabled={submitting}
            >
              {submitting ? "Updating..." : "Confirm Update"}
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}

export default function DeliveryDetailPage() {
  return (
    <Suspense
      fallback={
        <div className="mx-auto max-w-5xl">
          <Card className="p-10 text-center text-xs text-[#737373]">
            Loading delivery details...
          </Card>
        </div>
      }
    >
      <DeliveryDetailContent />
    </Suspense>
  );
}
