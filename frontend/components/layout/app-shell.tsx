"use client";

import { Suspense, useState, type ReactNode } from "react";
import { usePathname } from "next/navigation";
import { Loader2 } from "lucide-react";
import { AuthProvider, useAuth } from "@/components/auth/auth-provider";
import { BusinessOnboardingGate } from "@/components/auth/business-onboarding-gate";
import { Sidebar } from "@/components/layout/sidebar";
import { Topbar } from "@/components/layout/topbar";

const PUBLIC_AUTH_ROUTES = ["/login", "/signup"];

interface AppShellProps {
  children: ReactNode;
}

function AppShellInner({ children }: AppShellProps) {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);
  const { loading, session, hasMembership } = useAuth();

  const isPublicAuth = PUBLIC_AUTH_ROUTES.some((route) =>
    pathname.startsWith(route)
  );

  if (isPublicAuth) {
    return <>{children}</>;
  }

  if (loading || !session) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#F8F8F8] text-[#737373]">
        <div className="flex items-center gap-2.5 text-sm">
          <Loader2 className="h-4 w-4 animate-spin text-[#AA0003]" />
          <span>Verifying session...</span>
        </div>
      </div>
    );
  }

  if (!hasMembership) {
    return <BusinessOnboardingGate />;
  }

  return (
    <div className="flex min-h-screen bg-[#F8F8F8] text-[#242424]">
      <Suspense fallback={null}>
        <Sidebar mobileOpen={mobileOpen} onClose={() => setMobileOpen(false)} />
      </Suspense>
      <div className="flex min-w-0 flex-1 flex-col">
        <Suspense fallback={<div className="h-14 border-b border-[#EAEAEA] bg-white" />}>
          <Topbar onMenuOpen={() => setMobileOpen(true)} />
        </Suspense>
        <main className="flex-1 p-4 sm:p-6">
          <Suspense fallback={null}>{children}</Suspense>
        </main>
      </div>
    </div>
  );
}

export function AppShell({ children }: AppShellProps) {
  return (
    <Suspense fallback={null}>
      <AuthProvider>
        <AppShellInner>{children}</AppShellInner>
      </AuthProvider>
    </Suspense>
  );
}
