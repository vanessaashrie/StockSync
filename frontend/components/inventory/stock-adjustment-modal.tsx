"use client";

import { useState, type FormEvent } from "react";
import { ArrowDownLeft, ArrowUpRight } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { adjustProductStock, ApiError } from "@/lib/inventory-api";
import type { Product } from "@/types/inventory";

interface StockAdjustmentModalProps {
  open: boolean;
  product: Product | null;
  onClose: () => void;
  onAdjusted: () => void;
}

export function StockAdjustmentModal({
  open,
  product,
  onClose,
  onAdjusted,
}: StockAdjustmentModalProps) {
  const [movementType, setMovementType] = useState<"stock_in" | "stock_out">("stock_in");
  const [quantity, setQuantity] = useState("1");
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  if (!product) return null;

  const parsedQty = Number(quantity);
  const validQty = Number.isInteger(parsedQty) && parsedQty > 0;
  const projectedStock = validQty
    ? movementType === "stock_in"
      ? product.stock_quantity + parsedQty
      : product.stock_quantity - parsedQty
    : product.stock_quantity;

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (!product) return;
    setError(null);

    if (!validQty) {
      setError("Quantity must be a positive whole number.");
      return;
    }
    if (reason.trim().length < 3) {
      setError("Please provide a clear reason (at least 3 characters).");
      return;
    }
    if (movementType === "stock_out" && projectedStock < 0) {
      setError(
        `Cannot deduct ${parsedQty} ${product.unit}(s): only ${product.stock_quantity} available.`
      );
      return;
    }

    setSubmitting(true);
    try {
      await adjustProductStock(product.id, {
        movement_type: movementType,
        quantity: parsedQty,
        reason: reason.trim(),
      });
      onAdjusted();
      onClose();
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Failed to record stock adjustment.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Record Stock Adjustment"
      description={`${product.name} (${product.sku})`}
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {error ? (
          <div className="rounded-lg border border-[#FF6B6B]/40 bg-[#FF6B6B]/10 px-3.5 py-2.5 text-xs font-medium text-[#9B1C1C]">
            {error}
          </div>
        ) : null}

        <div className="grid grid-cols-2 gap-2.5">
          <button
            type="button"
            onClick={() => setMovementType("stock_in")}
            className={`flex items-center justify-center gap-2 rounded-lg border px-3 py-2.5 text-sm font-medium transition-colors ${
              movementType === "stock_in"
                ? "border-[#AA0003] bg-[#AA0003] text-white"
                : "border-[#E5CCB2] bg-white text-[#4D382D] hover:bg-[#FFEDD5]"
            }`}
          >
            <ArrowDownLeft className="h-4 w-4" />
            Stock In (+)
          </button>

          <button
            type="button"
            onClick={() => setMovementType("stock_out")}
            className={`flex items-center justify-center gap-2 rounded-lg border px-3 py-2.5 text-sm font-medium transition-colors ${
              movementType === "stock_out"
                ? "border-[#AA0003] bg-[#AA0003] text-white"
                : "border-[#E5CCB2] bg-white text-[#4D382D] hover:bg-[#FFEDD5]"
            }`}
          >
            <ArrowUpRight className="h-4 w-4" />
            Stock Out (-)
          </button>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1.5 block text-xs font-medium text-[#4D382D]">
              Quantity ({product.unit}) *
            </label>
            <Input
              type="number"
              min={1}
              step={1}
              value={quantity}
              onChange={(e) => setQuantity(e.target.value)}
              required
            />
          </div>

          <div className="rounded-lg border border-[#EDD5BC] bg-[#FFF8EE] px-3.5 py-2">
            <p className="text-[11px] font-medium text-[#6E5649]">Stock Preview</p>
            <p className="mt-1 text-sm font-semibold text-[#1E120D]">
              {product.stock_quantity} →{" "}
              <span className={projectedStock < 0 ? "text-[#AA0003]" : "text-emerald-700"}>
                {projectedStock}
              </span>{" "}
              {product.unit}
            </p>
          </div>
        </div>

        <div>
          <label className="mb-1.5 block text-xs font-medium text-[#4D382D]">
            Reason for Adjustment *
          </label>
          <Input
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            placeholder="e.g. Supplier delivery #482, Damaged bags write-off"
            required
          />
        </div>

        <div className="flex items-center justify-end gap-2.5 border-t border-[#EDD5BC] pt-4">
          <Button type="button" variant="outline" onClick={onClose} disabled={submitting}>
            Cancel
          </Button>
          <Button type="submit" disabled={submitting}>
            {submitting ? "Recording..." : "Confirm Adjustment"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
