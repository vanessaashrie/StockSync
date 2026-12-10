"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AlertCircle, CheckCircle2, Layers3, Loader2 } from "lucide-react";
import { useAuth } from "@/components/auth/auth-provider";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { completeBusinessOnboarding } from "@/lib/auth-api";
import { getSupabaseBrowserClient } from "@/lib/supabase";

export default function SignupPage() {
  const router = useRouter();
  const { authConfigured } = useAuth();

  const [fullName, setFullName] = useState("");
  const [businessName, setBusinessName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setNotice(null);

    const trimmedBusiness = businessName.trim();
    const trimmedName = fullName.trim();
    const trimmedEmail = email.trim();

    if (trimmedBusiness.length < 2) {
      setError("Business name must be at least 2 characters.");
      return;
    }
    if (!trimmedEmail || !trimmedEmail.includes("@")) {
      setError("Please enter a valid work email address.");
      return;
    }
    if (password.length < 8) {
      setError("Password must be at least 8 characters.");
      return;
    }
    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    if (!authConfigured) {
      setError(
        "Supabase Auth is not configured. Set NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY in frontend/.env.local."
      );
      return;
    }

    setSubmitting(true);
    try {
      const supabase = getSupabaseBrowserClient();
      const { data, error: signUpError } = await supabase.auth.signUp({
        email: trimmedEmail,
        password,
        options: {
          data: {
            full_name: trimmedName || undefined,
            business_name: trimmedBusiness,
          },
        },
      });

      if (signUpError) {
        setError(signUpError.message);
        return;
      }

      if (data.session?.access_token) {
        await completeBusinessOnboarding(data.session.access_token, {
          business_name: trimmedBusiness,
          full_name: trimmedName || undefined,
        });
        router.replace("/");
        return;
      }

      setNotice(
        "Account created. Please check your email to confirm your address, then sign in to finish setting up your workspace."
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to create account.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-[#F8F8F8] px-4 py-12">
      <div className="w-full max-w-sm">
        <div className="mb-6 flex items-center justify-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-md bg-[#AA0003] text-white">
            <Layers3 className="h-4 w-4" />
          </div>
          <span className="text-base font-semibold tracking-tight text-[#242424]">
            StockSync
          </span>
        </div>

        <div className="rounded-lg border border-[#EAEAEA] bg-white p-6">
          <div className="mb-5">
            <h1 className="text-lg font-semibold text-[#242424]">
              Create your wholesaler workspace
            </h1>
            <p className="mt-1 text-xs text-[#737373]">
              Register your business to manage inventory, retailers, and orders.
            </p>
          </div>

          {error ? (
            <div
              role="alert"
              className="mb-4 flex items-start gap-2 rounded-md border border-[#AA0003]/30 bg-[#AA0003]/5 p-3 text-xs text-[#AA0003]"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          ) : null}

          {notice ? (
            <div
              role="status"
              className="mb-4 flex items-start gap-2 rounded-md border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-800"
            >
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{notice}</span>
            </div>
          ) : null}

          <form onSubmit={handleSubmit} className="space-y-3.5" noValidate>
            <div>
              <label
                htmlFor="signup-business"
                className="mb-1.5 block text-xs font-medium text-[#242424]"
              >
                Wholesaler business name
              </label>
              <Input
                id="signup-business"
                type="text"
                placeholder="Sharma Wholesale Traders"
                value={businessName}
                onChange={(e) => setBusinessName(e.target.value)}
                disabled={submitting}
                required
              />
            </div>

            <div>
              <label
                htmlFor="signup-name"
                className="mb-1.5 block text-xs font-medium text-[#242424]"
              >
                Your full name
              </label>
              <Input
                id="signup-name"
                type="text"
                autoComplete="name"
                placeholder="Rajesh Sharma"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                disabled={submitting}
              />
            </div>

            <div>
              <label
                htmlFor="signup-email"
                className="mb-1.5 block text-xs font-medium text-[#242424]"
              >
                Work email
              </label>
              <Input
                id="signup-email"
                type="email"
                autoComplete="email"
                placeholder="owner@wholesaler.in"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                disabled={submitting}
                required
              />
            </div>

            <div>
              <label
                htmlFor="signup-password"
                className="mb-1.5 block text-xs font-medium text-[#242424]"
              >
                Password
              </label>
              <Input
                id="signup-password"
                type="password"
                autoComplete="new-password"
                placeholder="At least 8 characters"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                disabled={submitting}
                required
              />
            </div>

            <div>
              <label
                htmlFor="signup-confirm"
                className="mb-1.5 block text-xs font-medium text-[#242424]"
              >
                Confirm password
              </label>
              <Input
                id="signup-confirm"
                type="password"
                autoComplete="new-password"
                placeholder="Re-enter password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                disabled={submitting}
                required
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
                  Creating workspace...
                </>
              ) : (
                "Create account"
              )}
            </Button>
          </form>

          <p className="mt-5 text-center text-xs text-[#737373]">
            Already have an account?{" "}
            <Link
              href="/login"
              className="font-medium text-[#AA0003] hover:underline"
            >
              Sign in
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
