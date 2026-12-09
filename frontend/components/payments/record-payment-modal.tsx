"use client";

import { useEffect, useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { Select } from "@/components/ui/select";
import { ApiError } from "@/lib/inventory-api";
import { recordPayment } from "@/lib/payment-api";
import { getRetailerProfile, listRetailers } from "@/lib/retailer-api";
import type { PaymentMethod } from "@/types/payment";
import type { Retailer, RetailerUnpaidOrderItem } from "@/types/retailer";

interface RecordPaymentModalProps {
  open: boolean;
  defaultRetailerId?: string;
  defaultOrderId?: string;
  onClose: () => void;
  onRecorded: () => void;
}

const CURRENCY_FORMATTER = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  minimumFractionDigits: 2,
});

export function RecordPaymentModal({
  open,
  defaultRetailerId = "",
  defaultOrderId = "",
  onClose,
  onRecorded,
}: RecordPaymentModalProps) {
  const [retailers, setRetailers] = useState<Retailer[]>([]);
  const [retailerId, setRetailerId] = useState(defaultRetailerId);
  const [unpaidOrders, setUnpaidOrders] = useState<RetailerUnpaidOrderItem[]>([]);
  const [retailerOutstanding, setRetailerOutstanding] = useState<string>("0.00");
  const [orderId, setOrderId] = useState(defaultOrderId);
  const [amount, setAmount] = useState("");
  const [method, setMethod] = useState<PaymentMethod>("upi");
  const [paymentDate, setPaymentDate] = useState(() =>
    new Date().toISOString().slice(0, 10)
  );
  const [referenceId, setReferenceId] = useState("");
  const [notes, setNotes] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!open) return;
    const controller = new AbortController();
    listRetailers({ page: 1, page_size: 100 }, controller.signal)
      .then((res) => setRetailers(res.items))
      .catch(() => {
        /* Error surfaced if retailer selection fails */
      });
    return () => controller.abort();
  }, [open]);

  useEffect(() => {
    if (!open || !retailerId) {
      return;
    }
    const controller = new AbortController();
    getRetailerProfile(retailerId, controller.signal)
      .then((profile) => {
        setUnpaidOrders(profile.unpaid_orders ?? []);
        setRetailerOutstanding(profile.retailer.outstanding_balance);
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          setUnpaidOrders([]);
        }
      });
    return () => controller.abort();
  }, [open, retailerId]);

  const selectedOrder = unpaidOrders.find((o) => o.order_id === orderId);
  const maxAllowed = selectedOrder
    ? Number(selectedOrder.remaining_due)
    : Number(retailerOutstanding);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);

    if (!retailerId) {
      setError("Please select a retailer.");
      return;
    }
    const parsedAmount = Number(amount);
    if (!Number.isFinite(parsedAmount) || parsedAmount <= 0) {
      setError("Payment amount must be greater than 0.");
      return;
    }
    if (Number.isFinite(maxAllowed) && parsedAmount > maxAllowed) {
      setError(
        `Amount exceeds remaining balance (${CURRENCY_FORMATTER.format(maxAllowed)}).`
      );
      return;
    }
    if (!paymentDate) {
      setError("Payment date is required.");
      return;
    }

    setSubmitting(true);
    try {
      await recordPayment({
        retailer_id: retailerId,
        order_id: orderId || null,
        amount: parsedAmount.toFixed(2),
        payment_method: method,
        payment_date: paymentDate,
        reference_id: referenceId.trim() || null,
        notes: notes.trim() || null,
      });
      onRecorded();
      onClose();
    } catch (err: unknown) {
      setError(
        err instanceof ApiError ? err.message : "Unable to record payment."
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Record Payment"
      description="Payments are validated against confirmed orders and outstanding dues on the backend."
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {error ? (
          <div className="rounded-md border border-[#FF6B6B]/40 bg-[#FF6B6B]/10 px-3.5 py-2.5 text-xs font-medium text-[#AA0003]">
            {error}
          </div>
        ) : null}

        <div className="grid gap-3.5 sm:grid-cols-2">
          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs font-medium text-[#242424]">
              Retailer *
            </label>
            <Select
              value={retailerId}
              onChange={(e) => {
                setRetailerId(e.target.value);
                setOrderId("");
              }}
              disabled={Boolean(defaultRetailerId)}
              required
            >
              <option value="">Select a retailer...</option>
              {retailers.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.shop_name} (Due: {CURRENCY_FORMATTER.format(Number(r.outstanding_balance))})
                </option>
              ))}
            </Select>
          </div>

          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs font-medium text-[#242424]">
              Associated Order (Optional)
            </label>
            <Select
              value={orderId}
              onChange={(e) => setOrderId(e.target.value)}
              disabled={!retailerId}
            >
              <option value="">General retailer settlement (unallocated)</option>
              {unpaidOrders.map((o) => (
                <option key={o.order_id} value={o.order_id}>
                  {o.order_number} — Due{" "}
                  {CURRENCY_FORMATTER.format(Number(o.remaining_due))} (of{" "}
                  {CURRENCY_FORMATTER.format(Number(o.total_amount))})
                </option>
              ))}
            </Select>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-[#242424]">
              Amount (INR) *
            </label>
            <Input
              type="number"
              min="0.01"
              step="0.01"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              placeholder="0.00"
              required
            />
            {retailerId ? (
              <p className="mt-1 text-[11px] text-[#737373]">
                Remaining due: {CURRENCY_FORMATTER.format(Math.max(0, maxAllowed))}
              </p>
            ) : null}
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-[#242424]">
              Payment Method *
            </label>
            <Select
              value={method}
              onChange={(e) => setMethod(e.target.value as PaymentMethod)}
              required
            >
              <option value="upi">UPI</option>
              <option value="cash">Cash</option>
              <option value="bank_transfer">Bank Transfer</option>
            </Select>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-[#242424]">
              Payment Date *
            </label>
            <Input
              type="date"
              value={paymentDate}
              onChange={(e) => setPaymentDate(e.target.value)}
              required
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-[#242424]">
              Reference / UTR ID (Optional)
            </label>
            <Input
              value={referenceId}
              onChange={(e) => setReferenceId(e.target.value)}
              placeholder="e.g. UTR-948271"
            />
          </div>

          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs font-medium text-[#242424]">
              Notes (Optional)
            </label>
            <Input
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Partial settlement or cash receipt note..."
            />
          </div>
        </div>

        <div className="flex items-center justify-end gap-2 border-t border-[#EAEAEA] pt-4">
          <Button type="button" variant="outline" onClick={onClose} disabled={submitting}>
            Cancel
          </Button>
          <Button type="submit" disabled={submitting}>
            {submitting ? "Recording..." : "Record Payment"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
