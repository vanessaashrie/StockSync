"use client";

import { useEffect, useState, type FormEvent } from "react";
import { Plus, Search, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { Select } from "@/components/ui/select";
import { ApiError, listProducts } from "@/lib/inventory-api";
import { createOrder, updateOrder } from "@/lib/order-api";
import { listRetailers } from "@/lib/retailer-api";
import type { Product } from "@/types/inventory";
import type { OrderDetail } from "@/types/order";
import type { Retailer } from "@/types/retailer";

interface OrderFormModalProps {
  open: boolean;
  existingOrder?: OrderDetail | null;
  onClose: () => void;
  onSaved: (order: OrderDetail) => void;
}

interface DraftLine {
  product_id: string;
  name: string;
  sku: string;
  unit: string;
  unit_price: number;
  available_stock: number;
  quantity: number;
}

const CURRENCY_FORMATTER = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  minimumFractionDigits: 2,
});

export function OrderFormModal({
  open,
  existingOrder = null,
  onClose,
  onSaved,
}: OrderFormModalProps) {
  const isEditing = existingOrder !== null;

  const [retailers, setRetailers] = useState<Retailer[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [catalogLoading, setCatalogLoading] = useState(true);

  const [retailerId, setRetailerId] = useState(existingOrder?.retailer.id ?? "");
  const [productSearch, setProductSearch] = useState("");
  const [lines, setLines] = useState<DraftLine[]>(() =>
    existingOrder
      ? existingOrder.items.map((item) => ({
          product_id: item.product_id,
          name: item.product_name_snapshot,
          sku: item.sku_snapshot,
          unit: "unit",
          unit_price: Number(item.unit_price),
          available_stock: 999999,
          quantity: item.quantity,
        }))
      : []
  );
  const [notes, setNotes] = useState(existingOrder?.notes ?? "");
  const [requestedDeliveryDate, setRequestedDeliveryDate] = useState(
    existingOrder?.requested_delivery_date ?? ""
  );
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!open) return;
    const controller = new AbortController();

    Promise.all([
      listRetailers({ page: 1, page_size: 100 }, controller.signal),
      listProducts({ page: 1, page_size: 100, sort_by: "name", sort_order: "asc" }, controller.signal),
    ])
      .then(([retRes, prodRes]) => {
        setRetailers(retRes.items);
        setProducts(prodRes.items);
        // Hydrate real available stock & unit on edit lines
        setLines((prev) =>
          prev.map((line) => {
            const match = prodRes.items.find((p) => p.id === line.product_id);
            return match
              ? {
                  ...line,
                  unit: match.unit,
                  available_stock: match.stock_quantity,
                  unit_price: Number(match.selling_price),
                }
              : line;
          })
        );
        setCatalogLoading(false);
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        setError(
          err instanceof ApiError
            ? err.message
            : "Failed to load retailers or inventory catalog."
        );
        setCatalogLoading(false);
      });

    return () => controller.abort();
  }, [open]);

  function handleAddProduct(product: Product) {
    setError(null);
    if (product.stock_quantity <= 0) {
      setError(`'${product.name}' is currently out of stock.`);
      return;
    }

    setLines((prev) => {
      const existing = prev.find((l) => l.product_id === product.id);
      if (existing) {
        return prev.map((l) =>
          l.product_id === product.id ? { ...l, quantity: l.quantity + 1 } : l
        );
      }
      return [
        ...prev,
        {
          product_id: product.id,
          name: product.name,
          sku: product.sku,
          unit: product.unit,
          unit_price: Number(product.selling_price),
          available_stock: product.stock_quantity,
          quantity: 1,
        },
      ];
    });
  }

  function handleQuantityChange(productId: string, value: string) {
    const qty = Number(value);
    setLines((prev) =>
      prev.map((l) =>
        l.product_id === productId
          ? { ...l, quantity: Number.isFinite(qty) ? Math.max(0, Math.floor(qty)) : 0 }
          : l
      )
    );
  }

  function handleRemoveLine(productId: string) {
    setLines((prev) => prev.filter((l) => l.product_id !== productId));
  }

  const filteredProducts = products.filter((p) => {
    if (!productSearch.trim()) return true;
    const q = productSearch.trim().toLowerCase();
    return p.name.toLowerCase().includes(q) || p.sku.toLowerCase().includes(q);
  });

  const estimatedTotal = lines.reduce(
    (sum, line) => sum + line.unit_price * line.quantity,
    0
  );

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);

    if (!isEditing && !retailerId) {
      setError("Please select a retailer.");
      return;
    }
    if (lines.length === 0) {
      setError("Add at least one product to the order.");
      return;
    }
    for (const line of lines) {
      if (line.quantity <= 0) {
        setError(`Quantity for '${line.name}' must be greater than 0.`);
        return;
      }
      if (line.quantity > line.available_stock) {
        setError(
          `Insufficient stock for '${line.name}': requested ${line.quantity}, available ${line.available_stock}.`
        );
        return;
      }
    }

    setSubmitting(true);
    try {
      const itemsPayload = lines.map((l) => ({
        product_id: l.product_id,
        quantity: l.quantity,
      }));

      const saved = isEditing && existingOrder
        ? await updateOrder(existingOrder.id, {
            items: itemsPayload,
            notes: notes.trim() || null,
            requested_delivery_date: requestedDeliveryDate || null,
          })
        : await createOrder({
            retailer_id: retailerId,
            items: itemsPayload,
            notes: notes.trim() || null,
            requested_delivery_date: requestedDeliveryDate || null,
          });

      onSaved(saved);
      onClose();
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Unable to save order.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={isEditing ? `Edit Order ${existingOrder?.order_number}` : "Create Order"}
      description="Orders enter pending_approval status without deducting stock. Totals are verified on the backend."
      maxWidthClass="max-w-3xl"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {error ? (
          <div className="rounded-md border border-[#FF6B6B]/40 bg-[#FF6B6B]/10 px-3.5 py-2.5 text-xs font-medium text-[#AA0003]">
            {error}
          </div>
        ) : null}

        {catalogLoading ? (
          <p className="py-6 text-center text-xs text-[#737373]">
            Loading retailers and inventory catalog...
          </p>
        ) : (
          <>
            {/* Retailer & Delivery Date */}
            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-medium text-[#242424]">
                  Retailer *
                </label>
                {isEditing ? (
                  <Input value={existingOrder?.retailer.shop_name ?? ""} disabled />
                ) : (
                  <Select
                    value={retailerId}
                    onChange={(e) => setRetailerId(e.target.value)}
                    required
                  >
                    <option value="">Select a retailer...</option>
                    {retailers.map((r) => (
                      <option key={r.id} value={r.id}>
                        {r.shop_name} ({r.phone_number})
                      </option>
                    ))}
                  </Select>
                )}
              </div>

              <div>
                <label className="mb-1 block text-xs font-medium text-[#242424]">
                  Requested Delivery Date (Optional)
                </label>
                <Input
                  type="date"
                  value={requestedDeliveryDate}
                  onChange={(e) => setRequestedDeliveryDate(e.target.value)}
                />
              </div>
            </div>

            {/* Product Catalog Picker */}
            <div className="rounded-md border border-[#EAEAEA] bg-[#F8F8F8] p-3">
              <div className="mb-2 flex items-center justify-between gap-2">
                <p className="text-xs font-semibold text-[#242424]">Add Products</p>
                <div className="relative w-64">
                  <Search className="pointer-events-none absolute top-2.5 left-2.5 h-3.5 w-3.5 text-[#737373]" />
                  <Input
                    value={productSearch}
                    onChange={(e) => setProductSearch(e.target.value)}
                    placeholder="Search catalog..."
                    className="h-8 pl-8 text-xs"
                  />
                </div>
              </div>

              <div className="max-h-36 overflow-y-auto rounded-md border border-[#EAEAEA] bg-white divide-y divide-[#EAEAEA]">
                {filteredProducts.length === 0 ? (
                  <p className="p-3 text-center text-xs text-[#737373]">
                    No matching products in catalog.
                  </p>
                ) : (
                  filteredProducts.slice(0, 25).map((p) => (
                    <div
                      key={p.id}
                      className="flex items-center justify-between gap-3 px-3 py-2 text-xs"
                    >
                      <div className="min-w-0">
                        <p className="truncate font-medium text-[#242424]">{p.name}</p>
                        <p className="text-[11px] text-[#737373]">
                          <span className="font-mono">{p.sku}</span> ·{" "}
                          {CURRENCY_FORMATTER.format(Number(p.selling_price))}/{p.unit} ·{" "}
                          <span
                            className={
                              p.stock_quantity <= 0 ? "text-[#AA0003]" : "text-emerald-700"
                            }
                          >
                            {p.stock_quantity} available
                          </span>
                        </p>
                      </div>
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        disabled={p.stock_quantity <= 0}
                        onClick={() => handleAddProduct(p)}
                      >
                        <Plus className="h-3 w-3" />
                        Add
                      </Button>
                    </div>
                  ))
                )}
              </div>
            </div>

            {/* Selected Order Items */}
            <div className="overflow-x-auto rounded-md border border-[#EAEAEA]">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-[#EAEAEA] bg-[#F8F8F8] text-[11px] font-medium uppercase tracking-wider text-[#737373]">
                  <tr>
                    <th className="px-3 py-2">Product</th>
                    <th className="px-3 py-2 text-right">Price</th>
                    <th className="px-3 py-2 text-right">Qty</th>
                    <th className="px-3 py-2 text-right">Subtotal</th>
                    <th className="px-3 py-2 text-right"></th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#EAEAEA] bg-white">
                  {lines.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="px-3 py-5 text-center text-[#737373]">
                        No items selected yet. Add products from the catalog above.
                      </td>
                    </tr>
                  ) : (
                    lines.map((line) => (
                      <tr key={line.product_id}>
                        <td className="px-3 py-2">
                          <p className="font-medium text-[#242424]">{line.name}</p>
                          <p className="font-mono text-[11px] text-[#737373]">
                            {line.sku} · {line.available_stock} in stock
                          </p>
                        </td>
                        <td className="px-3 py-2 text-right font-mono">
                          {CURRENCY_FORMATTER.format(line.unit_price)}
                        </td>
                        <td className="px-3 py-2 text-right">
                          <Input
                            type="number"
                            min={1}
                            max={line.available_stock}
                            value={line.quantity}
                            onChange={(e) =>
                              handleQuantityChange(line.product_id, e.target.value)
                            }
                            className="ml-auto h-7 w-20 text-right font-mono text-xs"
                          />
                        </td>
                        <td className="px-3 py-2 text-right font-mono font-medium">
                          {CURRENCY_FORMATTER.format(line.unit_price * line.quantity)}
                        </td>
                        <td className="px-3 py-2 text-right">
                          <Button
                            type="button"
                            variant="ghost"
                            size="icon"
                            onClick={() => handleRemoveLine(line.product_id)}
                            title="Remove item"
                          >
                            <Trash2 className="h-3.5 w-3.5 text-[#FF6B6B]" />
                          </Button>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>

            {/* Notes & Review Total */}
            <div className="grid gap-3 sm:grid-cols-12">
              <div className="sm:col-span-8">
                <label className="mb-1 block text-xs font-medium text-[#242424]">
                  Order Notes (Optional)
                </label>
                <Input
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="Delivery instructions or payment note..."
                />
              </div>
              <div className="flex flex-col justify-center rounded-md border border-[#EAEAEA] bg-[#F8F8F8] px-3.5 py-2 sm:col-span-4">
                <span className="text-[11px] text-[#737373]">Estimated Order Total</span>
                <span className="font-mono text-base font-semibold text-[#242424]">
                  {CURRENCY_FORMATTER.format(estimatedTotal)}
                </span>
              </div>
            </div>
          </>
        )}

        <div className="flex items-center justify-end gap-2 border-t border-[#EAEAEA] pt-4">
          <Button type="button" variant="outline" onClick={onClose} disabled={submitting}>
            Cancel
          </Button>
          <Button type="submit" disabled={submitting || catalogLoading}>
            {submitting
              ? "Submitting..."
              : isEditing
                ? "Save Order Changes"
                : "Submit Order for Approval"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
