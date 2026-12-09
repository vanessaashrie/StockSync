"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  AlertTriangle,
  ArrowLeft,
  Calendar,
  CheckCircle2,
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
import {
  approveOrder,
  getApprovalReviewDetail,
  rejectOrder,
} from "@/lib/approval-api";
import { ApiError } from "@/lib/inventory-api";
import type { ApprovalReviewDetail } from "@/types/approval";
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

function ApprovalReviewContent() {
  const params = useParams<{ id: string }>();
  const orderId = params.id;

  const [review, setReview] = useState<ApprovalReviewDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadTick, setReloadTick] = useState(0);

  const [feedback, setFeedback] = useState<{
    type: "success" | "error";
    message: string;
  } | null>(null);

  const [editOpen, setEditOpen] = useState(false);
  const [approveOpen, setApproveOpen] = useState(false);
  const [rejectOpen, setRejectOpen] = useState(false);
  const [rejectReason, setRejectReason] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [modalError, setModalError] = useState<string | null>(null);

  const refreshReview = useCallback(() => {
    setLoading(true);
    setReloadTick((prev) => prev + 1);
  }, []);

  useEffect(() => {
    if (!orderId) return;
    const controller = new AbortController();

    getApprovalReviewDetail(orderId, controller.signal)
      .then((res) => {
        setReview(res);
        setError(null);
        setLoading(false);
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        setReview(null);
        setError(
          err instanceof ApiError ? err.message : "Unable to load order for review."
        );
        setLoading(false);
      });

    return () => controller.abort();
  }, [orderId, reloadTick]);

  async function handleConfirmApprove() {
    if (!review) return;
    setModalError(null);
    setSubmitting(true);
    try {
      const res = await approveOrder(review.id);
      setApproveOpen(false);
      setFeedback({
        type: "success",
        message: `Order ${res.order_number} confirmed. Stock deducted across ${res.movements_created} item(s).`,
      });
      refreshReview();
    } catch (err: unknown) {
      setModalError(
        err instanceof ApiError ? err.message : "Failed to approve order."
      );
    } finally {
      setSubmitting(false);
    }
  }

  async function handleConfirmReject() {
    if (!review) return;
    setModalError(null);
    if (rejectReason.trim().length < 3) {
      setModalError("Please provide a rejection reason (at least 3 characters).");
      return;
    }

    setSubmitting(true);
    try {
      const res = await rejectOrder(review.id, rejectReason);
      setRejectOpen(false);
      setRejectReason("");
      setFeedback({
        type: "success",
        message: `Order ${res.order_number} was rejected. Inventory was not modified.`,
      });
      refreshReview();
    } catch (err: unknown) {
      setModalError(
        err instanceof ApiError ? err.message : "Failed to reject order."
      );
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) {
    return (
      <div className="mx-auto max-w-5xl">
        <Card className="p-10 text-center text-xs text-[#737373]">
          Loading order review...
        </Card>
      </div>
    );
  }

  if (error || !review) {
    return (
      <div className="mx-auto max-w-3xl space-y-4">
        <Link
          href="/approvals"
          className="inline-flex items-center gap-1.5 text-xs font-medium text-[#737373] hover:text-[#242424]"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to Approvals
        </Link>
        <Card className="flex flex-col items-center gap-3 p-10 text-center">
          <AlertCircle className="h-6 w-6 text-[#AA0003]" />
          <p className="text-sm font-semibold text-[#242424]">
            Unable to load order review
          </p>
          <p className="text-xs text-[#737373]">{error}</p>
          <Button type="button" variant="outline" size="sm" onClick={refreshReview}>
            Retry
          </Button>
        </Card>
      </div>
    );
  }

  // Adapt ApprovalReviewDetail to OrderDetail for the shared OrderFormModal
  const editableOrder: OrderDetail = {
    id: review.id,
    business_id: review.business_id,
    order_number: review.order_number,
    status: review.status,
    source: review.source,
    subtotal_amount: review.subtotal_amount,
    tax_amount: review.tax_amount,
    total_amount: review.total_amount,
    notes: review.notes,
    requested_delivery_date: review.requested_delivery_date,
    scheduled_delivery_date: review.scheduled_delivery_date,
    created_at: review.created_at,
    updated_at: review.updated_at,
    retailer: review.retailer,
    items: review.items,
    approval_history: review.approval_history,
    can_edit: review.can_edit,
    can_cancel: false,
  };

  return (
    <div className="mx-auto max-w-5xl space-y-5">
      {/* Top Bar */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <Link
            href="/approvals"
            className="inline-flex items-center gap-1.5 text-xs font-medium text-[#737373] hover:text-[#242424]"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Approvals Queue
          </Link>
          <div className="mt-1 flex flex-wrap items-center gap-2.5">
            <h2 className="font-mono text-lg font-semibold tracking-tight text-[#242424]">
              {review.order_number}
            </h2>
            <OrderStatusBadge status={review.status} />
            <Badge variant="neutral">{formatOrderSource(review.source)}</Badge>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {review.can_edit ? (
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => setEditOpen(true)}
            >
              <Pencil className="h-3.5 w-3.5" />
              Edit Order
            </Button>
          ) : null}
          {review.can_reject ? (
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => {
                setModalError(null);
                setRejectOpen(true);
              }}
            >
              <XCircle className="h-3.5 w-3.5 text-[#FF6B6B]" />
              Reject
            </Button>
          ) : null}
          {review.status === "pending_approval" ? (
            <Button
              type="button"
              size="sm"
              disabled={!review.can_approve}
              onClick={() => {
                setModalError(null);
                setApproveOpen(true);
              }}
            >
              <ShieldCheck className="h-3.5 w-3.5" />
              Approve Order
            </Button>
          ) : null}
        </div>
      </div>

      {/* Feedback Banner */}
      {feedback ? (
        <div
          className={`flex items-center gap-2.5 rounded-lg border px-4 py-3 text-xs font-medium ${
            feedback.type === "success"
              ? "border-emerald-200 bg-emerald-50 text-emerald-800"
              : "border-[#FF6B6B]/40 bg-[#FF6B6B]/10 text-[#AA0003]"
          }`}
        >
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{feedback.message}</span>
        </div>
      ) : null}

      {/* Stock Shortage Warning */}
      {review.stock_warnings.length > 0 && review.status === "pending_approval" ? (
        <div className="rounded-lg border border-[#FF6B6B]/40 bg-[#FF6B6B]/10 p-4">
          <div className="flex items-start gap-2.5">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-[#AA0003]" />
            <div>
              <p className="text-xs font-semibold text-[#AA0003]">
                Insufficient Stock — Approval Blocked
              </p>
              <ul className="mt-1.5 space-y-1 text-xs text-[#242424]">
                {review.stock_warnings.map((warn) => (
                  <li key={warn}>{warn}</li>
                ))}
              </ul>
              <p className="mt-2 text-[11px] text-[#737373]">
                Adjust quantities via Edit Order or restock the items in Inventory before approving.
              </p>
            </div>
          </div>
        </div>
      ) : null}

      {/* Retailer & Schedule */}
      <div className="grid gap-5 lg:grid-cols-12">
        <Card className="lg:col-span-6">
          <CardHeader className="border-b border-[#EAEAEA] pb-3">
            <CardTitle>Retailer Details</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2.5 pt-4 text-[13px]">
            <div className="flex items-center gap-2.5 font-medium text-[#242424]">
              <Store className="h-4 w-4 text-[#737373]" />
              <Link
                href={`/retailers/${review.retailer.id}`}
                className="hover:text-[#AA0003] hover:underline"
              >
                {review.retailer.shop_name}
              </Link>
            </div>
            <div className="flex items-center gap-2.5 font-mono text-xs text-[#737373]">
              <Phone className="h-4 w-4" />
              <span>{review.retailer.phone_number}</span>
            </div>
            <div className="flex items-start gap-2.5 text-xs text-[#737373]">
              <MapPin className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{review.retailer.address || "No address on file"}</span>
            </div>
          </CardContent>
        </Card>

        <Card className="lg:col-span-6">
          <CardHeader className="border-b border-[#EAEAEA] pb-3">
            <CardTitle>Order Context & Notes</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2.5 pt-4 text-xs text-[#242424]">
            <div className="flex items-center justify-between">
              <span className="text-[#737373]">Order Date</span>
              <span className="font-medium">
                {new Date(review.created_at).toLocaleString("en-IN", {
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
                {review.requested_delivery_date
                  ? new Date(review.requested_delivery_date).toLocaleDateString(
                      "en-IN",
                      { dateStyle: "medium" }
                    )
                  : "Not specified"}
              </span>
            </div>
            <div className="border-t border-[#EAEAEA] pt-2">
              <span className="block text-[11px] font-medium text-[#737373]">
                Notes
              </span>
              <p className="mt-1 whitespace-pre-wrap text-xs text-[#242424]">
                {review.notes || "No notes provided."}
              </p>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Line Items with Live Stock */}
      <Card className="overflow-hidden">
        <CardHeader className="flex flex-row items-center justify-between border-b border-[#EAEAEA] pb-3">
          <div>
            <CardTitle>Line Items & Live Stock Check</CardTitle>
            <CardDescription>
              Stock is re-verified inside a database transaction upon approval.
            </CardDescription>
          </div>
          <Badge variant="neutral">{review.items.length} items</Badge>
        </CardHeader>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-[13px]">
            <thead className="border-b border-[#EAEAEA] bg-[#F8F8F8] text-[11px] font-medium uppercase tracking-wider text-[#737373]">
              <tr>
                <th className="px-4 py-2.5">Product</th>
                <th className="px-4 py-2.5">SKU</th>
                <th className="px-4 py-2.5 text-right">Ordered</th>
                <th className="px-4 py-2.5 text-right">Available Stock</th>
                <th className="px-4 py-2.5 text-right">Unit Price</th>
                <th className="px-4 py-2.5 text-right">Subtotal</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#EAEAEA] bg-white">
              {review.items.map((item) => (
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
                  <td className="px-4 py-2.5 text-right">
                    <Badge
                      variant={
                        item.has_stock_shortage && review.status === "pending_approval"
                          ? "accent"
                          : "success"
                      }
                    >
                      {item.available_stock}
                    </Badge>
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
          <span className="text-xs font-medium text-[#737373]">Total Order Value</span>
          <span className="font-mono text-base font-semibold text-[#242424]">
            {formatCurrency(review.total_amount)}
          </span>
        </div>
      </Card>

      {/* Approval History Audit Trail */}
      <Card>
        <CardHeader className="border-b border-[#EAEAEA] pb-3">
          <CardTitle>Approval History</CardTitle>
          <CardDescription>
            Immutable audit log recorded in the same transaction as order status changes.
          </CardDescription>
        </CardHeader>
        <CardContent className="pt-4">
          {review.approval_history.length === 0 ? (
            <p className="text-xs text-[#737373]">
              No approval or rejection decision has been recorded yet.
            </p>
          ) : (
            <ul className="divide-y divide-[#EAEAEA]">
              {review.approval_history.map((entry) => (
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
                  <div className="text-right text-[11px] text-[#737373]">
                    <p className="font-mono">
                      {formatCurrency(entry.order_total_snapshot)}
                    </p>
                    <p>
                      {new Date(entry.created_at).toLocaleString("en-IN", {
                        dateStyle: "medium",
                        timeStyle: "short",
                      })}
                    </p>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>

      {/* Edit Pending Order Modal */}
      {editOpen ? (
        <OrderFormModal
          key={`review-edit-${review.id}`}
          open={editOpen}
          existingOrder={editableOrder}
          onClose={() => setEditOpen(false)}
          onSaved={() => {
            setFeedback({
              type: "success",
              message: "Order updated. Status remains pending_approval.",
            });
            refreshReview();
          }}
        />
      ) : null}

      {/* Approve Confirmation Modal */}
      <Modal
        open={approveOpen}
        onClose={() => setApproveOpen(false)}
        title={`Approve ${review.order_number}`}
        description="This will confirm the order and deduct inventory atomically."
      >
        <div className="space-y-4">
          {modalError ? (
            <div className="rounded-md border border-[#FF6B6B]/40 bg-[#FF6B6B]/10 px-3.5 py-2.5 text-xs font-medium text-[#AA0003]">
              {modalError}
            </div>
          ) : null}
          <div className="rounded-md border border-[#EAEAEA] bg-[#F8F8F8] p-3.5 text-xs text-[#242424]">
            <p>
              Confirming <span className="font-semibold">{review.order_number}</span>{" "}
              for <span className="font-semibold">{review.retailer.shop_name}</span> (
              {formatCurrency(review.total_amount)}) will:
            </p>
            <ul className="mt-2 list-disc space-y-1 pl-4 text-[#737373]">
              <li>Re-verify current stock inside a database transaction.</li>
              <li>Deduct ordered quantities and record inventory movements.</li>
              <li>Update order status to confirmed and log your approval.</li>
            </ul>
          </div>
          <div className="flex items-center justify-end gap-2 border-t border-[#EAEAEA] pt-4">
            <Button
              type="button"
              variant="outline"
              onClick={() => setApproveOpen(false)}
              disabled={submitting}
            >
              Cancel
            </Button>
            <Button
              type="button"
              onClick={handleConfirmApprove}
              disabled={submitting}
            >
              {submitting ? "Approving..." : "Confirm Approval"}
            </Button>
          </div>
        </div>
      </Modal>

      {/* Reject Confirmation Modal */}
      <Modal
        open={rejectOpen}
        onClose={() => setRejectOpen(false)}
        title={`Reject ${review.order_number}`}
        description="Rejected orders will not deduct stock or create inventory movements."
      >
        <div className="space-y-4">
          {modalError ? (
            <div className="rounded-md border border-[#FF6B6B]/40 bg-[#FF6B6B]/10 px-3.5 py-2.5 text-xs font-medium text-[#AA0003]">
              {modalError}
            </div>
          ) : null}
          <div>
            <label className="mb-1.5 block text-xs font-medium text-[#242424]">
              Rejection Reason *
            </label>
            <Input
              value={rejectReason}
              onChange={(e) => setRejectReason(e.target.value)}
              placeholder="e.g. Credit limit exceeded or out-of-stock items"
              required
            />
          </div>
          <div className="flex items-center justify-end gap-2 border-t border-[#EAEAEA] pt-4">
            <Button
              type="button"
              variant="outline"
              onClick={() => setRejectOpen(false)}
              disabled={submitting}
            >
              Cancel
            </Button>
            <Button
              type="button"
              onClick={handleConfirmReject}
              disabled={submitting}
            >
              {submitting ? "Rejecting..." : "Confirm Rejection"}
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}

export default function ApprovalReviewPage() {
  return (
    <Suspense
      fallback={
        <div className="mx-auto max-w-5xl">
          <Card className="p-10 text-center text-xs text-[#737373]">
            Loading order review...
          </Card>
        </div>
      }
    >
      <ApprovalReviewContent />
    </Suspense>
  );
}
