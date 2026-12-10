"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AlertCircle, Layers3, Loader2 } from "lucide-react";
import { useAuth } from "@/components/auth/auth-provider";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { getSupabaseBrowserClient } from "@/lib/supabase";

export default function LoginPage() {
  const router = useRouter();
  const { authConfigured } = useAuth();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);

    const trimmedEmail = email.trim();
    if (!trimmedEmail || !trimmedEmail.includes("@")) {
      setError("Please enter a valid work email address.");
      return;
    }
    if (password.length < 6) {
      setError("Password must be at least 6 characters.");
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
      const { error: authError } = await supabase.auth.signInWithPassword({
        email: trimmedEmail,
        password,
      });
      if (authError) {
        setError(authError.message);
        return;
      }
      router.replace("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to sign in.");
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
              Sign in to StockSync
            </h1>
            <p className="mt-1 text-xs text-[#737373]">
              Access your wholesaler inventory, orders, and business dashboard.
            </p>
          </div>

          {!authConfigured ? (
            <div className="mb-4 flex items-start gap-2 rounded-md border border-[#FF6B6B]/40 bg-[#FFEDD5]/50 p-3 text-xs text-[#242424]">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-[#AA0003]" />
              <span>
                Supabase environment variables are not configured in{" "}
                <code className="font-mono">frontend/.env.local</code>.
              </span>
            </div>
          ) : null}

          {error ? (
            <div
              role="alert"
              className="mb-4 flex items-start gap-2 rounded-md border border-[#AA0003]/30 bg-[#AA0003]/5 p-3 text-xs text-[#AA0003]"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          ) : null}

          <form onSubmit={handleSubmit} className="space-y-4" noValidate>
            <div>
              <label
                htmlFor="login-email"
                className="mb-1.5 block text-xs font-medium text-[#242424]"
              >
                Email address
              </label>
              <Input
                id="login-email"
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
                htmlFor="login-password"
                className="mb-1.5 block text-xs font-medium text-[#242424]"
              >
                Password
              </label>
              <Input
                id="login-password"
                type="password"
                autoComplete="current-password"
                placeholder="Enter your password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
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
                  Signing in...
                </>
              ) : (
                "Sign in"
              )}
            </Button>
          </form>

          <p className="mt-5 text-center text-xs text-[#737373]">
            New to StockSync?{" "}
            <Link
              href="/signup"
              className="font-medium text-[#AA0003] hover:underline"
            >
              Create a wholesaler account
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
