"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  ArrowLeft,
  Clock,
  IndianRupee,
  Mail,
  MapPin,
  Pencil,
  Phone,
  Plus,
  ShoppingBag,
  Trash2,
  User,
} from "lucide-react";
import { RecordPaymentModal } from "@/components/payments/record-payment-modal";
import { DeleteRetailerModal } from "@/components/retailers/delete-retailer-modal";
import { RetailerFormModal } from "@/components/retailers/retailer-form-modal";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { ApiError } from "@/lib/inventory-api";
import { getRetailerProfile } from "@/lib/retailer-api";
import type { RetailerProfileResponse } from "@/types/retailer";

const CURRENCY_FORMATTER = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  minimumFractionDigits: 2,
});

function formatCurrency(value: string): string {
  const num = Number(value);
  return Number.isFinite(num) ? CURRENCY_FORMATTER.format(num) : value;
}

function RetailerProfileContent() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const retailerId = params.id;

  const [profile, setProfile] = useState<RetailerProfileResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadTick, setReloadTick] = useState(0);
  const [editOpen, setEditOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [paymentModal, setPaymentModal] = useState<{ open: boolean; orderId?: string }>({
    open: false,
  });

  const refreshProfile = useCallback(() => {
    setLoading(true);
    setReloadTick((prev) => prev + 1);
  }, []);

  useEffect(() => {
    if (!retailerId) return;
    const controller = new AbortController();

    getRetailerProfile(retailerId, controller.signal)
      .then((res) => {
        setProfile(res);
        setError(null);
        setLoading(false);
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        setProfile(null);
        setError(
          err instanceof ApiError ? err.message : "Unable to load retailer profile."
        );
        setLoading(false);
      });

    return () => controller.abort();
  }, [retailerId, reloadTick]);

  if (loading) {
    return (
      <div className="mx-auto max-w-6xl">
        <Card className="p-10 text-center text-xs text-[#737373]">
          Loading retailer profile...
        </Card>
      </div>
    );
  }

  if (error || !profile) {
    return (
      <div className="mx-auto max-w-3xl space-y-4">
        <Link
          href="/retailers"
          className="inline-flex items-center gap-1.5 text-xs font-medium text-[#737373] hover:text-[#242424]"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to Retailers
        </Link>
        <Card className="flex flex-col items-center gap-3 p-10 text-center">
          <AlertCircle className="h-6 w-6 text-[#AA0003]" />
          <p className="text-sm font-semibold text-[#242424]">Unable to load retailer</p>
          <p className="text-xs text-[#737373]">{error}</p>
          <Button type="button" variant="outline" size="sm" onClick={refreshProfile}>
            Retry
          </Button>
        </Card>
      </div>
    );
  }

  const {
    retailer,
    order_count,
    order_history,
    unpaid_orders,
    payment_history,
    recent_activity,
  } = profile;

  return (
    <div className="mx-auto max-w-6xl space-y-5">
      {/* Top Bar */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <Link
            href="/retailers"
            className="inline-flex items-center gap-1.5 text-xs font-medium text-[#737373] hover:text-[#242424]"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Retailers
          </Link>
          <h2 className="mt-1 text-lg font-semibold tracking-tight text-[#242424]">
            {retailer.shop_name}
          </h2>
        </div>

        <div className="flex items-center gap-2">
          {Number(retailer.outstanding_balance) > 0 ? (
            <Button
              type="button"
              size="sm"
              onClick={() => setPaymentModal({ open: true })}
            >
              <Plus className="h-3.5 w-3.5" />
              Record Payment
            </Button>
          ) : null}
          <Button type="button" variant="outline" size="sm" onClick={() => setEditOpen(true)}>
            <Pencil className="h-3.5 w-3.5" />
            Edit
          </Button>
          <Button type="button" variant="outline" size="sm" onClick={() => setDeleteOpen(true)}>
            <Trash2 className="h-3.5 w-3.5 text-[#FF6B6B]" />
            Delete
          </Button>
        </div>
      </div>

      {/* Financial Summary Strip */}
      <div className="grid grid-cols-2 divide-y divide-[#EAEAEA] rounded-lg border border-[#EAEAEA] bg-white sm:grid-cols-4 sm:divide-y-0 sm:divide-x">
        <div className="p-4">
          <p className="text-xs font-medium text-[#737373]">Total Purchases</p>
          <p className="mt-1.5 font-mono text-xl font-semibold text-[#242424]">
            {formatCurrency(retailer.total_purchases)}
          </p>
        </div>
        <div className="p-4">
          <p className="text-xs font-medium text-[#737373]">Payments Received</p>
          <p className="mt-1.5 font-mono text-xl font-semibold text-emerald-700">
            {formatCurrency(retailer.total_payments_received)}
          </p>
        </div>
        <div className="p-4">
          <p className="text-xs font-medium text-[#737373]">Outstanding Balance</p>
          <p className="mt-1.5 font-mono text-xl font-semibold text-[#AA0003]">
            {formatCurrency(retailer.outstanding_balance)}
          </p>
        </div>
        <div className="p-4">
          <p className="text-xs font-medium text-[#737373]">Confirmed Orders</p>
          <p className="mt-1.5 font-mono text-xl font-semibold text-[#242424]">
            {order_count}
          </p>
        </div>
      </div>

      {/* Contact Info + Recent Activity */}
      <div className="grid gap-5 lg:grid-cols-12">
        <Card className="lg:col-span-5">
          <CardHeader className="border-b border-[#EAEAEA] pb-3">
            <CardTitle>Contact Information</CardTitle>
            <CardDescription>Verified business directory record</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3 pt-4 text-[13px]">
            <div className="flex items-center gap-2.5 text-[#242424]">
              <User className="h-4 w-4 text-[#737373]" />
              <span>{retailer.owner_name || "No owner name recorded"}</span>
            </div>
            <div className="flex items-center gap-2.5 font-mono text-xs text-[#242424]">
              <Phone className="h-4 w-4 text-[#737373]" />
              <span>{retailer.phone_number}</span>
            </div>
            <div className="flex items-center gap-2.5 text-[#242424]">
              <Mail className="h-4 w-4 text-[#737373]" />
              <span>{retailer.email || "No email provided"}</span>
            </div>
            <div className="flex items-start gap-2.5 text-[#242424]">
              <MapPin className="mt-0.5 h-4 w-4 shrink-0 text-[#737373]" />
              <span>{retailer.address || "No address provided"}</span>
            </div>
          </CardContent>
        </Card>

        <Card className="lg:col-span-7">
          <CardHeader className="border-b border-[#EAEAEA] pb-3">
            <div className="flex items-center gap-2">
              <Clock className="h-4 w-4 text-[#737373]" />
              <CardTitle>Recent Activity</CardTitle>
            </div>
          </CardHeader>
          <CardContent className="pt-4">
            {recent_activity.length === 0 ? (
              <p className="text-xs text-[#737373]">No activity recorded yet.</p>
            ) : (
              <ul className="divide-y divide-[#EAEAEA]">
                {recent_activity.map((item) => (
                  <li key={item.id} className="flex items-start justify-between gap-4 py-2.5 first:pt-0 last:pb-0">
                    <div>
                      <p className="text-xs font-medium text-[#242424]">{item.title}</p>
                      <p className="text-[11px] text-[#737373]">{item.description}</p>
                    </div>
                    <span className="shrink-0 text-[11px] text-[#737373]">
                      {new Date(item.timestamp).toLocaleDateString("en-IN", {
                        day: "2-digit",
                        month: "short",
                        year: "numeric",
                      })}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Unpaid / Partially Paid Orders */}
      <Card className="overflow-hidden">
        <CardHeader className="flex flex-row items-center justify-between border-b border-[#EAEAEA] pb-3">
          <div>
            <CardTitle>Unpaid & Partially Paid Orders</CardTitle>
            <CardDescription>
              Confirmed orders with remaining balance due
            </CardDescription>
          </div>
          <Badge variant={unpaid_orders.length > 0 ? "accent" : "success"}>
            {unpaid_orders.length} open
          </Badge>
        </CardHeader>
        {unpaid_orders.length === 0 ? (
          <CardContent className="py-6 text-center">
            <p className="text-xs font-medium text-[#242424]">All confirmed orders are settled</p>
          </CardContent>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-[13px]">
              <thead className="border-b border-[#EAEAEA] bg-[#F8F8F8] text-[11px] font-medium uppercase tracking-wider text-[#737373]">
                <tr>
                  <th className="px-4 py-2.5">Order #</th>
                  <th className="px-4 py-2.5 text-right">Order Total</th>
                  <th className="px-4 py-2.5 text-right">Paid</th>
                  <th className="px-4 py-2.5 text-right">Remaining Due</th>
                  <th className="px-4 py-2.5 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EAEAEA] bg-white">
                {unpaid_orders.map((uo) => (
                  <tr key={uo.order_id}>
                    <td className="px-4 py-2.5 font-mono text-xs font-medium text-[#242424]">
                      <Link
                        href={`/orders/${uo.order_id}`}
                        className="hover:text-[#AA0003] hover:underline"
                      >
                        {uo.order_number}
                      </Link>
                    </td>
                    <td className="px-4 py-2.5 text-right font-mono text-xs text-[#737373]">
                      {formatCurrency(uo.total_amount)}
                    </td>
                    <td className="px-4 py-2.5 text-right font-mono text-xs text-emerald-700">
                      {formatCurrency(uo.paid_amount)}
                    </td>
                    <td className="px-4 py-2.5 text-right font-mono text-xs font-semibold text-[#AA0003]">
                      {formatCurrency(uo.remaining_due)}
                    </td>
                    <td className="px-4 py-2.5 text-right">
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        onClick={() =>
                          setPaymentModal({ open: true, orderId: uo.order_id })
                        }
                      >
                        Settle
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {/* Order History & Payment History */}
      <div className="grid gap-5 lg:grid-cols-12">
        <Card className="overflow-hidden lg:col-span-7">
          <CardHeader className="flex flex-row items-center justify-between border-b border-[#EAEAEA] pb-3">
            <div className="flex items-center gap-2">
              <ShoppingBag className="h-4 w-4 text-[#737373]" />
              <CardTitle>Order History</CardTitle>
            </div>
            <Badge variant="neutral">{order_history.length} total</Badge>
          </CardHeader>
          {order_history.length === 0 ? (
            <CardContent className="py-8 text-center">
              <p className="text-xs font-medium text-[#242424]">No orders yet</p>
              <p className="mt-1 text-[11px] text-[#737373]">
                Confirmed and pending orders for this retailer will appear here once Order Management is active.
              </p>
            </CardContent>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-[13px]">
                <thead className="border-b border-[#EAEAEA] bg-[#F8F8F8] text-[11px] font-medium uppercase tracking-wider text-[#737373]">
                  <tr>
                    <th className="px-4 py-2.5">Order #</th>
                    <th className="px-4 py-2.5">Source</th>
                    <th className="px-4 py-2.5">Status</th>
                    <th className="px-4 py-2.5 text-right">Amount</th>
                    <th className="px-4 py-2.5">Date</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#EAEAEA] bg-white">
                  {order_history.map((order) => (
                    <tr key={order.id}>
                      <td className="px-4 py-2.5 font-mono text-xs font-medium text-[#242424]">
                        {order.order_number}
                      </td>
                      <td className="px-4 py-2.5 text-xs text-[#737373]">{order.source}</td>
                      <td className="px-4 py-2.5">
                        <Badge
                          variant={
                            order.status === "rejected" || order.status === "cancelled"
                              ? "accent"
                              : order.status === "pending_approval"
                                ? "warning"
                                : "success"
                          }
                        >
                          {order.status.replace("_", " ")}
                        </Badge>
                      </td>
                      <td className="px-4 py-2.5 text-right font-mono text-xs text-[#242424]">
                        {formatCurrency(order.total_amount)}
                      </td>
                      <td className="px-4 py-2.5 text-xs text-[#737373]">
                        {new Date(order.created_at).toLocaleDateString("en-IN", {
                          day: "2-digit",
                          month: "short",
                          year: "numeric",
                        })}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>

        <Card className="overflow-hidden lg:col-span-5">
          <CardHeader className="flex flex-row items-center justify-between border-b border-[#EAEAEA] pb-3">
            <div className="flex items-center gap-2">
              <IndianRupee className="h-4 w-4 text-[#737373]" />
              <CardTitle>Payment History</CardTitle>
            </div>
            <Badge variant="neutral">{payment_history.length} recorded</Badge>
          </CardHeader>
          {payment_history.length === 0 ? (
            <CardContent className="py-8 text-center">
              <p className="text-xs font-medium text-[#242424]">No payments recorded yet</p>
              <p className="mt-1 text-[11px] text-[#737373]">
                Partial and full settlements will appear here once recorded.
              </p>
            </CardContent>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-[13px]">
                <thead className="border-b border-[#EAEAEA] bg-[#F8F8F8] text-[11px] font-medium uppercase tracking-wider text-[#737373]">
                  <tr>
                    <th className="px-4 py-2.5">Date</th>
                    <th className="px-4 py-2.5">Method</th>
                    <th className="px-4 py-2.5">Order</th>
                    <th className="px-4 py-2.5 text-right">Amount</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#EAEAEA] bg-white">
                  {payment_history.map((ph) => (
                    <tr key={ph.id}>
                      <td className="px-4 py-2.5 text-xs text-[#737373] whitespace-nowrap">
                        {new Date(ph.payment_date).toLocaleDateString("en-IN", {
                          day: "2-digit",
                          month: "short",
                          year: "numeric",
                        })}
                      </td>
                      <td className="px-4 py-2.5">
                        <Badge variant="neutral">
                          {ph.method === "upi"
                            ? "UPI"
                            : ph.method === "bank_transfer"
                              ? "Bank"
                              : "Cash"}
                        </Badge>
                      </td>
                      <td className="px-4 py-2.5 font-mono text-xs text-[#737373]">
                        {ph.order_number || "General"}
                      </td>
                      <td className="px-4 py-2.5 text-right font-mono text-xs font-semibold text-emerald-700">
                        {formatCurrency(ph.amount)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      </div>

      {editOpen ? (
        <RetailerFormModal
          key={`edit-profile-${retailer.id}`}
          open={editOpen}
          retailer={retailer}
          onClose={() => setEditOpen(false)}
          onSaved={refreshProfile}
        />
      ) : null}

      {deleteOpen ? (
        <DeleteRetailerModal
          key={`delete-profile-${retailer.id}`}
          open={deleteOpen}
          retailer={retailer}
          onClose={() => setDeleteOpen(false)}
          onDeleted={() => router.push("/retailers")}
        />
      ) : null}
      {paymentModal.open ? (
        <RecordPaymentModal
          key={`retailer-pay-${retailer.id}-${paymentModal.orderId ?? "general"}`}
          open={paymentModal.open}
          defaultRetailerId={retailer.id}
          defaultOrderId={paymentModal.orderId ?? ""}
          onClose={() => setPaymentModal({ open: false })}
          onRecorded={refreshProfile}
        />
      ) : null}
    </div>
  );
}

export default function RetailerProfilePage() {
  return (
    <Suspense
      fallback={
        <div className="mx-auto max-w-6xl">
          <Card className="p-10 text-center text-xs text-[#737373]">
            Loading retailer profile...
          </Card>
        </div>
      }
    >
      <RetailerProfileContent />
    </Suspense>
  );
}
