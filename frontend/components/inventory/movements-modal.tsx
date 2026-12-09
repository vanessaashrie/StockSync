"use client";

import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Modal } from "@/components/ui/modal";
import { ApiError, listProductMovements } from "@/lib/inventory-api";
import type { InventoryMovement, Product } from "@/types/inventory";

interface MovementsModalProps {
  open: boolean;
  product: Product | null;
  onClose: () => void;
}

const MOVEMENT_LABELS: Record<InventoryMovement["movement_type"], string> = {
  initial_stock: "Initial Stock",
  stock_in: "Stock In",
  stock_out: "Stock Out",
  order_deduction: "Order Deduction",
  adjustment: "Adjustment",
};

export function MovementsModal({ open, product, onClose }: MovementsModalProps) {
  const [items, setItems] = useState<InventoryMovement[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open || !product) return;
    let active = true;

    listProductMovements(product.id)
      .then((res) => {
        if (!active) return;
        setItems(res.items);
        setError(null);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(err instanceof ApiError ? err.message : "Failed to load movement history.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [open, product]);

  if (!product) return null;

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Inventory Movement History"
      description={`${product.name} (${product.sku}) — Current stock: ${product.stock_quantity} ${product.unit}`}
      maxWidthClass="max-w-2xl"
    >
      {loading ? (
        <p className="py-8 text-center text-sm text-[#6E5649]">Loading movement history...</p>
      ) : error ? (
        <div className="rounded-lg border border-[#FF6B6B]/40 bg-[#FF6B6B]/10 px-4 py-3 text-xs font-medium text-[#9B1C1C]">
          {error}
        </div>
      ) : items.length === 0 ? (
        <p className="py-8 text-center text-sm text-[#6E5649]">
          No stock movements recorded yet for this product.
        </p>
      ) : (
        <div className="overflow-x-auto rounded-lg border border-[#EDD5BC]">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#FFF4E6] text-[#5C4438]">
              <tr>
                <th className="px-3 py-2.5 font-semibold">Type</th>
                <th className="px-3 py-2.5 font-semibold">Qty</th>
                <th className="px-3 py-2.5 font-semibold">Stock</th>
                <th className="px-3 py-2.5 font-semibold">Reason</th>
                <th className="px-3 py-2.5 font-semibold">Recorded</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#F1DAC2] bg-white">
              {items.map((m) => {
                const isAddition = m.new_stock >= m.previous_stock;
                return (
                  <tr key={m.id}>
                    <td className="px-3 py-2.5">
                      <Badge variant={isAddition ? "success" : "accent"}>
                        {MOVEMENT_LABELS[m.movement_type]}
                      </Badge>
                    </td>
                    <td className="px-3 py-2.5 font-mono font-medium">
                      {isAddition ? `+${m.quantity}` : `-${m.quantity}`}
                    </td>
                    <td className="px-3 py-2.5 font-mono text-[#4D382D]">
                      {m.previous_stock} → {m.new_stock}
                    </td>
                    <td className="px-3 py-2.5 text-[#1E120D]">{m.reason}</td>
                    <td className="px-3 py-2.5 text-[#6E5649] whitespace-nowrap">
                      {new Date(m.created_at).toLocaleString("en-IN", {
                        dateStyle: "medium",
                        timeStyle: "short",
                      })}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      <div className="mt-4 flex justify-end border-t border-[#EDD5BC] pt-4">
        <Button type="button" variant="outline" onClick={onClose}>
          Close
        </Button>
      </div>
    </Modal>
  );
}
