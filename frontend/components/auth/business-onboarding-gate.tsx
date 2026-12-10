"use client";

import { useState, type FormEvent } from "react";
import { AlertCircle, Building2, Loader2, LogOut } from "lucide-react";
import { useAuth } from "@/components/auth/auth-provider";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

export function BusinessOnboardingGate() {
  const { user, profileError, completeOnboarding, signOut } = useAuth();
  const [businessName, setBusinessName] = useState("");
  const [fullName, setFullName] = useState(
    typeof user?.user_metadata?.full_name === "string"
      ? user.user_metadata.full_name
      : ""
  );
  const [phoneNumber, setPhoneNumber] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    if (businessName.trim().length < 2) {
      setError("Please enter your wholesaler business name (at least 2 characters).");
      return;
    }

    setSubmitting(true);
    try {
      await completeOnboarding({
        business_name: businessName.trim(),
        full_name: fullName.trim() || undefined,
        phone_number: phoneNumber.trim() || undefined,
      });
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to create wholesaler workspace."
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#F8F8F8] px-4 py-12">
      <div className="w-full max-w-md rounded-lg border border-[#EAEAEA] bg-white p-6">
        <div className="mb-4 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-md bg-[#FFEDD5] text-[#AA0003]">
              <Building2 className="h-4 w-4" />
            </div>
            <div>
              <h1 className="text-base font-semibold text-[#242424]">
                Complete Business Setup
              </h1>
              <p className="text-xs text-[#737373]">
                Signed in as {user?.email || "authenticated user"}
              </p>
            </div>
          </div>
          <Button type="button" variant="ghost" size="sm" onClick={() => void signOut()}>
            <LogOut className="h-3.5 w-3.5" />
            Sign out
          </Button>
        </div>

        {error || profileError ? (
          <div
            role="alert"
            className="mb-4 flex items-start gap-2 rounded-md border border-[#AA0003]/30 bg-[#AA0003]/5 p-3 text-xs text-[#AA0003]"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{error || profileError}</span>
          </div>
        ) : null}

        <form onSubmit={handleSubmit} className="space-y-3.5">
          <div>
            <label
              htmlFor="onboard-business"
              className="mb-1.5 block text-xs font-medium text-[#242424]"
            >
              Wholesaler business name
            </label>
            <Input
              id="onboard-business"
              type="text"
              placeholder="e.g. Bharat Agro Distributors"
              value={businessName}
              onChange={(e) => setBusinessName(e.target.value)}
              disabled={submitting}
              required
            />
          </div>

          <div>
            <label
              htmlFor="onboard-name"
              className="mb-1.5 block text-xs font-medium text-[#242424]"
            >
              Owner / contact name
            </label>
            <Input
              id="onboard-name"
              type="text"
              placeholder="Your full name"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              disabled={submitting}
            />
          </div>

          <div>
            <label
              htmlFor="onboard-phone"
              className="mb-1.5 block text-xs font-medium text-[#242424]"
            >
              Business phone (optional)
            </label>
            <Input
              id="onboard-phone"
              type="tel"
              placeholder="+91 98765 43210"
              value={phoneNumber}
              onChange={(e) => setPhoneNumber(e.target.value)}
              disabled={submitting}
            />
          </div>

          <Button
            type="submit"
            variant="default"
            className="w-full"
            disabled={submitting}
          >
            {submitting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Provisioning workspace...
              </>
            ) : (
              "Create workspace & continue"
            )}
          </Button>
        </form>
      </div>
    </div>
  );
}
