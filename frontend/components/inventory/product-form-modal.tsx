"use client";

import { useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { ApiError, createProduct, updateProduct } from "@/lib/inventory-api";
import type { Product } from "@/types/inventory";

interface ProductFormModalProps {
  open: boolean;
  product: Product | null;
  onClose: () => void;
  onSaved: () => void;
}

export function ProductFormModal({
  open,
  product,
  onClose,
  onSaved,
}: ProductFormModalProps) {
  const isEditing = product !== null;

  const [name, setName] = useState(product?.name ?? "");
  const [sku, setSku] = useState(product?.sku ?? "");
  const [category, setCategory] = useState(product?.category ?? "");
  const [unit, setUnit] = useState(product?.unit ?? "unit");
  const [purchasePrice, setPurchasePrice] = useState(product?.purchase_price ?? "");
  const [sellingPrice, setSellingPrice] = useState(product?.selling_price ?? "");
  const [stockQuantity, setStockQuantity] = useState(
    product ? String(product.stock_quantity) : "0"
  );
  const [minimumStockLevel, setMinimumStockLevel] = useState(
    product ? String(product.minimum_stock_level) : "5"
  );
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);

    const parsedPurchase = Number(purchasePrice);
    const parsedSelling = Number(sellingPrice);
    const parsedStock = Number(stockQuantity);
    const parsedMinStock = Number(minimumStockLevel);

    if (!name.trim() || !sku.trim() || !unit.trim()) {
      setError("Product name, SKU, and unit are required.");
      return;
    }
    if (!Number.isFinite(parsedPurchase) || parsedPurchase <= 0) {
      setError("Purchase price must be greater than 0.");
      return;
    }
    if (!Number.isFinite(parsedSelling) || parsedSelling <= 0) {
      setError("Selling price must be greater than 0.");
      return;
    }
    if (!Number.isInteger(parsedMinStock) || parsedMinStock < 0) {
      setError("Minimum stock level must be 0 or greater.");
      return;
    }
    if (!isEditing && (!Number.isInteger(parsedStock) || parsedStock < 0)) {
      setError("Initial stock quantity must be a whole number (0 or greater).");
      return;
    }

    setSubmitting(true);
    try {
      if (isEditing && product) {
        await updateProduct(product.id, {
          name: name.trim(),
          sku: sku.trim().toUpperCase(),
          category: category.trim() || null,
          unit: unit.trim(),
          purchase_price: parsedPurchase.toFixed(2),
          selling_price: parsedSelling.toFixed(2),
          minimum_stock_level: parsedMinStock,
        });
      } else {
        await createProduct({
          name: name.trim(),
          sku: sku.trim().toUpperCase(),
          category: category.trim() || null,
          unit: unit.trim(),
          purchase_price: parsedPurchase.toFixed(2),
          selling_price: parsedSelling.toFixed(2),
          stock_quantity: parsedStock,
          minimum_stock_level: parsedMinStock,
        });
      }
      onSaved();
      onClose();
    } catch (err: unknown) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError("Unable to save product. Check backend connectivity.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={isEditing ? "Edit Product" : "Add Product"}
      description={
        isEditing
          ? "Update catalog details. Use Adjust Stock to record stock-in or stock-out movements."
          : "Create a new wholesale SKU in your active business catalog."
      }
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {error ? (
          <div className="rounded-lg border border-[#FF6B6B]/40 bg-[#FF6B6B]/10 px-3.5 py-2.5 text-xs font-medium text-[#9B1C1C]">
            {error}
          </div>
        ) : null}

        <div className="grid gap-4 sm:grid-cols-2">
          <div className="sm:col-span-2">
            <label className="mb-1.5 block text-xs font-medium text-[#4D382D]">
              Product Name *
            </label>
            <Input
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. India Gate Basmati Rice 25kg"
              required
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-medium text-[#4D382D]">
              SKU *
            </label>
            <Input
              value={sku}
              onChange={(e) => setSku(e.target.value)}
              placeholder="e.g. RICE-25KG"
              required
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-medium text-[#4D382D]">
              Category
            </label>
            <Input
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              placeholder="e.g. Grains, Oils, Beverages"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-medium text-[#4D382D]">
              Unit *
            </label>
            <Input
              value={unit}
              onChange={(e) => setUnit(e.target.value)}
              placeholder="e.g. bag, carton, tin, kg"
              required
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-medium text-[#4D382D]">
              Minimum Stock Level *
            </label>
            <Input
              type="number"
              min={0}
              step={1}
              value={minimumStockLevel}
              onChange={(e) => setMinimumStockLevel(e.target.value)}
              required
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-medium text-[#4D382D]">
              Purchase Price (INR) *
            </label>
            <Input
              type="number"
              min="0.01"
              step="0.01"
              value={purchasePrice}
              onChange={(e) => setPurchasePrice(e.target.value)}
              placeholder="0.00"
              required
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-medium text-[#4D382D]">
              Selling Price (INR) *
            </label>
            <Input
              type="number"
              min="0.01"
              step="0.01"
              value={sellingPrice}
              onChange={(e) => setSellingPrice(e.target.value)}
              placeholder="0.00"
              required
            />
          </div>

          {!isEditing ? (
            <div className="sm:col-span-2">
              <label className="mb-1.5 block text-xs font-medium text-[#4D382D]">
                Opening Stock Quantity
              </label>
              <Input
                type="number"
                min={0}
                step={1}
                value={stockQuantity}
                onChange={(e) => setStockQuantity(e.target.value)}
                required
              />
            </div>
          ) : null}
        </div>

        <div className="flex items-center justify-end gap-2.5 border-t border-[#EDD5BC] pt-4">
          <Button type="button" variant="outline" onClick={onClose} disabled={submitting}>
            Cancel
          </Button>
          <Button type="submit" disabled={submitting}>
            {submitting
              ? "Saving..."
              : isEditing
                ? "Save Changes"
                : "Create Product"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
