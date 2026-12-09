"use client";

import { useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { ApiError } from "@/lib/inventory-api";
import { createRetailer, updateRetailer } from "@/lib/retailer-api";
import type { Retailer } from "@/types/retailer";

interface RetailerFormModalProps {
  open: boolean;
  retailer: Retailer | null;
  onClose: () => void;
  onSaved: () => void;
}

const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

export function RetailerFormModal({
  open,
  retailer,
  onClose,
  onSaved,
}: RetailerFormModalProps) {
  const isEditing = retailer !== null;

  const [shopName, setShopName] = useState(retailer?.shop_name ?? "");
  const [ownerName, setOwnerName] = useState(retailer?.owner_name ?? "");
  const [phoneNumber, setPhoneNumber] = useState(retailer?.phone_number ?? "");
  const [email, setEmail] = useState(retailer?.email ?? "");
  const [address, setAddress] = useState(retailer?.address ?? "");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);

    if (!shopName.trim()) {
      setError("Shop name is required.");
      return;
    }

    const digitsOnly = phoneNumber.replace(/[\s\-().+]/g, "");
    if (!/^\d{10,15}$/.test(digitsOnly)) {
      setError("Enter a valid 10-digit mobile number or international number with country code.");
      return;
    }

    if (email.trim() && !EMAIL_RE.test(email.trim())) {
      setError("Enter a valid email address.");
      return;
    }

    setSubmitting(true);
    try {
      const payload = {
        shop_name: shopName.trim(),
        owner_name: ownerName.trim() || null,
        phone_number: phoneNumber.trim(),
        email: email.trim() || null,
        address: address.trim() || null,
      };

      if (isEditing && retailer) {
        await updateRetailer(retailer.id, payload);
      } else {
        await createRetailer(payload);
      }
      onSaved();
      onClose();
    } catch (err: unknown) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Unable to save retailer. Check backend connectivity."
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={isEditing ? "Edit Retailer" : "Add Retailer"}
      description="Phone numbers are normalized automatically. Financial totals are calculated from orders and payments."
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {error ? (
          <div className="rounded-md border border-[#FF6B6B]/40 bg-[#FF6B6B]/10 px-3.5 py-2.5 text-xs font-medium text-[#AA0003]">
            {error}
          </div>
        ) : null}

        <div className="grid gap-4 sm:grid-cols-2">
          <div className="sm:col-span-2">
            <label className="mb-1.5 block text-xs font-medium text-[#242424]">
              Shop Name *
            </label>
            <Input
              value={shopName}
              onChange={(e) => setShopName(e.target.value)}
              placeholder="e.g. Shree Ganesh Kirana Store"
              required
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-medium text-[#242424]">
              Owner Name
            </label>
            <Input
              value={ownerName}
              onChange={(e) => setOwnerName(e.target.value)}
              placeholder="e.g. Ramesh Patel"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-medium text-[#242424]">
              Phone Number *
            </label>
            <Input
              value={phoneNumber}
              onChange={(e) => setPhoneNumber(e.target.value)}
              placeholder="e.g. +91 98765 43210"
              required
            />
          </div>

          <div className="sm:col-span-2">
            <label className="mb-1.5 block text-xs font-medium text-[#242424]">
              Email (Optional)
            </label>
            <Input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="e.g. owner@ganeshkirana.in"
            />
          </div>

          <div className="sm:col-span-2">
            <label className="mb-1.5 block text-xs font-medium text-[#242424]">
              Address
            </label>
            <Input
              value={address}
              onChange={(e) => setAddress(e.target.value)}
              placeholder="e.g. 14 MG Road, Market Yard, Pune"
            />
          </div>
        </div>

        <div className="flex items-center justify-end gap-2 border-t border-[#EAEAEA] pt-4">
          <Button type="button" variant="outline" onClick={onClose} disabled={submitting}>
            Cancel
          </Button>
          <Button type="submit" disabled={submitting}>
            {submitting
              ? "Saving..."
              : isEditing
                ? "Save Changes"
                : "Add Retailer"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
