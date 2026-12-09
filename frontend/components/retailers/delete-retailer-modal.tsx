"use client";

import { useState } from "react";
import { AlertTriangle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Modal } from "@/components/ui/modal";
import { ApiError } from "@/lib/inventory-api";
import { deleteRetailer } from "@/lib/retailer-api";
import type { Retailer } from "@/types/retailer";

interface DeleteRetailerModalProps {
  open: boolean;
  retailer: Retailer | null;
  onClose: () => void;
  onDeleted: () => void;
}

export function DeleteRetailerModal({
  open,
  retailer,
  onClose,
  onDeleted,
}: DeleteRetailerModalProps) {
  const [error, setError] = useState<string | null>(null);
  const [deleting, setDeleting] = useState(false);

  if (!retailer) return null;

  async function handleConfirm() {
    if (!retailer) return;
    setError(null);
    setDeleting(true);
    try {
      await deleteRetailer(retailer.id);
      onDeleted();
      onClose();
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Unable to delete retailer.");
    } finally {
      setDeleting(false);
    }
  }

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Delete Retailer"
      description="Retailers with existing order history cannot be deleted."
    >
      <div className="space-y-4">
        <div className="flex items-start gap-3 rounded-md border border-[#EAEAEA] bg-[#F8F8F8] p-3.5 text-xs text-[#242424]">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-[#AA0003]" />
          <p>
            Are you sure you want to delete{" "}
            <span className="font-semibold">{retailer.shop_name}</span> ({retailer.phone_number})?
          </p>
        </div>

        {error ? (
          <div className="rounded-md border border-[#FF6B6B]/40 bg-[#FF6B6B]/10 px-3.5 py-2.5 text-xs font-medium text-[#AA0003]">
            {error}
          </div>
        ) : null}

        <div className="flex items-center justify-end gap-2 border-t border-[#EAEAEA] pt-4">
          <Button type="button" variant="outline" onClick={onClose} disabled={deleting}>
            Cancel
          </Button>
          <Button type="button" onClick={handleConfirm} disabled={deleting}>
            {deleting ? "Deleting..." : "Delete Retailer"}
          </Button>
        </div>
      </div>
    </Modal>
  );
}
