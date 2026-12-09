"use client";

import { useState } from "react";
import { AlertTriangle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Modal } from "@/components/ui/modal";
import { ApiError, deleteProduct } from "@/lib/inventory-api";
import type { Product } from "@/types/inventory";

interface DeleteProductModalProps {
  open: boolean;
  product: Product | null;
  onClose: () => void;
  onDeleted: () => void;
}

export function DeleteProductModal({
  open,
  product,
  onClose,
  onDeleted,
}: DeleteProductModalProps) {
  const [error, setError] = useState<string | null>(null);
  const [deleting, setDeleting] = useState(false);

  if (!product) return null;

  async function handleConfirm() {
    if (!product) return;
    setError(null);
    setDeleting(true);
    try {
      await deleteProduct(product.id);
      onDeleted();
      onClose();
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Unable to delete product.");
    } finally {
      setDeleting(false);
    }
  }

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Delete Product"
      description="Safeguards block deletion when stock remains or orders reference this SKU."
    >
      <div className="space-y-4">
        <div className="flex items-start gap-3 rounded-lg border border-amber-200 bg-amber-50 p-3.5 text-xs text-amber-900">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
          <p>
            Are you sure you want to delete{" "}
            <span className="font-semibold">{product.name}</span> ({product.sku})?
          </p>
        </div>

        {error ? (
          <div className="rounded-lg border border-[#FF6B6B]/40 bg-[#FF6B6B]/10 px-3.5 py-2.5 text-xs font-medium text-[#9B1C1C]">
            {error}
          </div>
        ) : null}

        <div className="flex items-center justify-end gap-2.5 border-t border-[#EDD5BC] pt-4">
          <Button type="button" variant="outline" onClick={onClose} disabled={deleting}>
            Cancel
          </Button>
          <Button type="button" onClick={handleConfirm} disabled={deleting}>
            {deleting ? "Deleting..." : "Delete Product"}
          </Button>
        </div>
      </div>
    </Modal>
  );
}
