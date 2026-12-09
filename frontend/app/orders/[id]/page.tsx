"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  ArrowLeft,
  Calendar,
  MapPin,
  Pencil,
  Phone,
  ShieldCheck,
  Store,
  XCircle,
} from "lucide-react";
import { OrderFormModal } from "@/components/orders/create-order-modal";
import {
  formatOrderSource,
  OrderStatusBadge,
} from "@/components/orders/order-status-badge";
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
import { ApiError } from "@/lib/inventory-api";
import { cancelOrder, getOrderDetail } from "@/lib/order-api";
import type { OrderDetail } from "@/types/order";

const CURRENCY_FORMATTER = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  minimumFractionDigits: 2,
});

function formatCurrency(value: string): string {
  const num = Number(value);
  return Number.isFinite(num) ? CURRENCY_FORMATTER.format(num) : value;
}

function OrderDetailContent() {
  const params = useParams<{ id: string }>();
  const orderId = params.id;

  const [order, setOrder] = useState<OrderDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadTick, setReloadTick] = useState(0);

  const [editOpen, setEditOpen] = useState(false);
  const [cancelOpen, setCancelOpen] = useState(false);
  const [cancelReason, setCancelReason] = useState("");
  const [cancelling, setCancelling] = useState(false);
  const [cancelError, setCancelError] = useState<string | null>(null);

  const refreshOrder = useCallback(() => {
    setLoading(true);
    setReloadTick((prev) => prev + 1);
  }, []);

  useEffect(() => {
    if (!orderId) return;
    const controller = new AbortController();

    getOrderDetail(orderId, controller.signal)
      .then((res) => {
        setOrder(res);
        setError(null);
        setLoading(false);
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        setOrder(null);
        setError(err instanceof ApiError ? err.message : "Unable to load order details.");
        setLoading(false);
      });

    return () => controller.abort();
  }, [orderId, reloadTick]);

  async function handleCancelConfirm() {
    if (!order) return;
    setCancelError(null);
    setCancelling(true);
    try {
      const updated = await cancelOrder(order.id, cancelReason);
      setOrder(updated);
      setCancelOpen(false);
      setCancelReason("");
    } catch (err: unknown) {
      setCancelError(err instanceof ApiError ? err.message : "Failed to cancel order.");
    } finally {
      setCancelling(false);
    }
  }

  if (loading) {
    return (
      <div className="mx-auto max-w-5xl">
        <Card className="p-10 text-center text-xs text-[#737373]">
          Loading order details...
        </Card>
      </div>
    );
  }

  if (error || !order) {
    return (
      <div className="mx-auto max-w-3xl space-y-4">
        <Link
          href="/orders"
          className="inline-flex items-center gap-1.5 text-xs font-medium text-[#737373] hover:text-[#242424]"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to Orders
        </Link>
        <Card className="flex flex-col items-center gap-3 p-10 text-center">
          <AlertCircle className="h-6 w-6 text-[#AA0003]" />
          <p className="text-sm font-semibold text-[#242424]">Unable to load order</p>
          <p className="text-xs text-[#737373]">{error}</p>
          <Button type="button" variant="outline" size="sm" onClick={refreshOrder}>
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
            href="/orders"
            className="inline-flex items-center gap-1.5 text-xs font-medium text-[#737373] hover:text-[#242424]"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Orders
          </Link>
          <div className="mt-1 flex flex-wrap items-center gap-2.5">
            <h2 className="font-mono text-lg font-semibold tracking-tight text-[#242424]">
              {order.order_number}
            </h2>
            <OrderStatusBadge status={order.status} />
            <Badge variant="neutral">{formatOrderSource(order.source)}</Badge>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {order.status === "pending_approval" ? (
            <Link href={`/approvals/${order.id}`}>
              <Button type="button" size="sm">
                <ShieldCheck className="h-3.5 w-3.5" />
                Review in Approvals
              </Button>
            </Link>
          ) : null}
          {order.can_edit ? (
            <Button type="button" variant="outline" size="sm" onClick={() => setEditOpen(true)}>
              <Pencil className="h-3.5 w-3.5" />
              Edit Order
            </Button>
          ) : null}
          {order.can_cancel ? (
            <Button type="button" variant="outline" size="sm" onClick={() => setCancelOpen(true)}>
              <XCircle className="h-3.5 w-3.5 text-[#FF6B6B]" />
              Cancel Order
            </Button>
          ) : null}
        </div>
      </div>

      {/* Metadata & Retailer Grid */}
      <div className="grid gap-5 lg:grid-cols-12">
        <Card className="lg:col-span-6">
          <CardHeader className="border-b border-[#EAEAEA] pb-3">
            <CardTitle>Retailer Details</CardTitle>
            <CardDescription>Customer account associated with this order</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2.5 pt-4 text-[13px]">
            <div className="flex items-center gap-2.5 font-medium text-[#242424]">
              <Store className="h-4 w-4 text-[#737373]" />
              <Link
                href={`/retailers/${order.retailer.id}`}
                className="hover:text-[#AA0003] hover:underline"
              >
                {order.retailer.shop_name}
              </Link>
            </div>
            <div className="flex items-center gap-2.5 font-mono text-xs text-[#737373]">
              <Phone className="h-4 w-4" />
              <span>{order.retailer.phone_number}</span>
            </div>
            <div className="flex items-start gap-2.5 text-xs text-[#737373]">
              <MapPin className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{order.retailer.address || "No address on file"}</span>
            </div>
          </CardContent>
        </Card>

        <Card className="lg:col-span-6">
          <CardHeader className="border-b border-[#EAEAEA] pb-3">
            <CardTitle>Schedule & Notes</CardTitle>
            <CardDescription>Order intake timestamps and delivery preferences</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2.5 pt-4 text-xs text-[#242424]">
            <div className="flex items-center justify-between">
              <span className="text-[#737373]">Order Date</span>
              <span className="font-medium">
                {new Date(order.created_at).toLocaleString("en-IN", {
                  dateStyle: "medium",
                  timeStyle: "short",
                })}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="inline-flex items-center gap-1.5 text-[#737373]">
                <Calendar className="h-3.5 w-3.5" />
                Requested Delivery
              </span>
              <span className="font-medium">
                {order.requested_delivery_date
                  ? new Date(order.requested_delivery_date).toLocaleDateString("en-IN", {
                      dateStyle: "medium",
                    })
                  : "Not specified"}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-[#737373]">Scheduled Delivery</span>
              <span className="font-medium">
                {order.scheduled_delivery_date
                  ? new Date(order.scheduled_delivery_date).toLocaleDateString("en-IN", {
                      dateStyle: "medium",
                    })
                  : "Assigned upon approval"}
              </span>
            </div>
            <div className="border-t border-[#EAEAEA] pt-2">
              <span className="block text-[11px] font-medium text-[#737373]">Notes</span>
              <p className="mt-1 whitespace-pre-wrap text-xs text-[#242424]">
                {order.notes || "No notes added."}
              </p>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Line Items Table */}
      <Card className="overflow-hidden">
        <CardHeader className="flex flex-row items-center justify-between border-b border-[#EAEAEA] pb-3">
          <div>
            <CardTitle>Order Line Items</CardTitle>
            <CardDescription>
              Prices and SKUs are snapshotted at order creation; stock is deducted only on approval.
            </CardDescription>
          </div>
          <Badge variant="neutral">{order.items.length} items</Badge>
        </CardHeader>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-[13px]">
            <thead className="border-b border-[#EAEAEA] bg-[#F8F8F8] text-[11px] font-medium uppercase tracking-wider text-[#737373]">
              <tr>
                <th className="px-4 py-2.5">Product</th>
                <th className="px-4 py-2.5">SKU</th>
                <th className="px-4 py-2.5 text-right">Quantity</th>
                <th className="px-4 py-2.5 text-right">Unit Price</th>
                <th className="px-4 py-2.5 text-right">Subtotal</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#EAEAEA] bg-white">
              {order.items.map((item) => (
                <tr key={item.id}>
                  <td className="px-4 py-2.5 font-medium text-[#242424]">
                    {item.product_name_snapshot}
                  </td>
                  <td className="px-4 py-2.5 font-mono text-xs text-[#737373]">
                    {item.sku_snapshot}
                  </td>
                  <td className="px-4 py-2.5 text-right font-mono text-xs text-[#242424]">
                    {item.quantity}
                  </td>
                  <td className="px-4 py-2.5 text-right font-mono text-xs text-[#737373]">
                    {formatCurrency(item.unit_price)}
                  </td>
                  <td className="px-4 py-2.5 text-right font-mono text-xs font-medium text-[#242424]">
                    {formatCurrency(item.line_total)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="flex items-center justify-end gap-6 border-t border-[#EAEAEA] bg-[#F8F8F8] px-4 py-3">
          <span className="text-xs font-medium text-[#737373]">Order Total</span>
          <span className="font-mono text-base font-semibold text-[#242424]">
            {formatCurrency(order.total_amount)}
          </span>
        </div>
      </Card>

      <Card className="overflow-hidden">
        <CardHeader className="flex flex-row items-center justify-between border-b border-[#EAEAEA] pb-3">
          <div>
            <CardTitle>Approval History</CardTitle>
            <CardDescription>
              Audit trail of approval and rejection decisions for this order.
            </CardDescription>
          </div>
        </CardHeader>
        <CardContent className="pt-4">
          {!order.approval_history || order.approval_history.length === 0 ? (
            <p className="text-xs text-[#737373]">
              No approval or rejection decision recorded yet.
            </p>
          ) : (
            <ul className="divide-y divide-[#EAEAEA]">
              {order.approval_history.map((entry) => (
                <li
                  key={entry.id}
                  className="flex flex-col gap-1 py-2.5 first:pt-0 last:pb-0 sm:flex-row sm:items-center sm:justify-between"
                >
                  <div>
                    <div className="flex items-center gap-2">
                      <Badge
                        variant={entry.action === "approved" ? "success" : "accent"}
                      >
                        {entry.action === "approved" ? "Approved" : "Rejected"}
                      </Badge>
                      <span className="text-xs font-medium text-[#242424]">
                        {entry.performed_by_name ||
                          entry.performed_by_email ||
                          "Authenticated Staff"}
                      </span>
                    </div>
                    {entry.reason ? (
                      <p className="mt-1 text-xs text-[#737373]">
                        Reason: {entry.reason}
                      </p>
                    ) : null}
                  </div>
                  <span className="text-[11px] text-[#737373]">
                    {new Date(entry.created_at).toLocaleString("en-IN", {
                      dateStyle: "medium",
                      timeStyle: "short",
                    })}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>

      {editOpen ? (
        <OrderFormModal
          key={`edit-order-${order.id}`}
          open={editOpen}
          existingOrder={order}
          onClose={() => setEditOpen(false)}
          onSaved={(updated) => setOrder(updated)}
        />
      ) : null}

      <Modal
        open={cancelOpen}
        onClose={() => setCancelOpen(false)}
        title={`Cancel ${order.order_number}`}
        description="Cancelling a pending order leaves inventory unchanged."
      >
        <div className="space-y-4">
          {cancelError ? (
            <div className="rounded-md border border-[#FF6B6B]/40 bg-[#FF6B6B]/10 px-3.5 py-2.5 text-xs font-medium text-[#AA0003]">
              {cancelError}
            </div>
          ) : null}
          <div>
            <label className="mb-1.5 block text-xs font-medium text-[#242424]">
              Cancellation Reason (Optional)
            </label>
            <Input
              value={cancelReason}
              onChange={(e) => setCancelReason(e.target.value)}
              placeholder="e.g. Retailer requested cancellation"
            />
          </div>
          <div className="flex items-center justify-end gap-2 border-t border-[#EAEAEA] pt-4">
            <Button
              type="button"
              variant="outline"
              onClick={() => setCancelOpen(false)}
              disabled={cancelling}
            >
              Keep Order
            </Button>
            <Button
              type="button"
              onClick={handleCancelConfirm}
              disabled={cancelling}
            >
              {cancelling ? "Cancelling..." : "Confirm Cancellation"}
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}

export default function OrderDetailPage() {
  return (
    <Suspense
      fallback={
        <div className="mx-auto max-w-5xl">
          <Card className="p-10 text-center text-xs text-[#737373]">
            Loading order details...
          </Card>
        </div>
      }
    >
      <OrderDetailContent />
    </Suspense>
  );
}
