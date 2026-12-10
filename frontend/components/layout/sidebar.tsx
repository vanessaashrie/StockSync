"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Building2, Layers3, LogOut, X } from "lucide-react";
import { useAuth } from "@/components/auth/auth-provider";
import { NAV_ITEMS } from "@/lib/navigation";
import { cn } from "@/lib/utils";

interface SidebarProps {
  mobileOpen: boolean;
  onClose: () => void;
}

export function Sidebar({ mobileOpen, onClose }: SidebarProps) {
  const pathname = usePathname();
  const { profile, user, signOut } = useAuth();

  const navContent = (
    <div className="flex h-full flex-col border-r border-[#EAEAEA] bg-white">
      {/* Compact Brand Header */}
      <div className="flex h-14 items-center justify-between border-b border-[#EAEAEA] px-4">
        <Link
          href="/"
          onClick={onClose}
          className="flex items-center gap-2.5 rounded-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#AA0003]/25"
        >
          <div className="flex h-7 w-7 items-center justify-center rounded-md bg-[#AA0003] text-white">
            <Layers3 className="h-4 w-4" />
          </div>
          <span className="text-sm font-semibold tracking-tight text-[#242424]">
            StockSync
          </span>
        </Link>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close navigation menu"
          className="rounded-md p-1 text-[#737373] hover:bg-[#F8F8F8] hover:text-[#242424] lg:hidden"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {/* Primary Navigation */}
      <nav
        aria-label="Primary navigation"
        className="flex-1 space-y-0.5 overflow-y-auto px-2.5 py-3"
      >
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const isActive =
            item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);

          return (
            <Link
              key={item.key}
              href={item.href}
              onClick={onClose}
              className={cn(
                "group relative flex items-center gap-2.5 rounded-md px-2.5 py-2 text-[13px] font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#AA0003]/25",
                isActive
                  ? "bg-[#FFEDD5]/60 text-[#AA0003]"
                  : "text-[#525252] hover:bg-[#F8F8F8] hover:text-[#242424]"
              )}
            >
              {isActive ? (
                <span
                  aria-hidden="true"
                  className="absolute left-0 top-1.5 bottom-1.5 w-0.5 rounded-r bg-[#AA0003]"
                />
              ) : null}
              <Icon
                className={cn(
                  "h-4 w-4 shrink-0 transition-colors",
                  isActive
                    ? "text-[#AA0003]"
                    : "text-[#737373] group-hover:text-[#242424]"
                )}
              />
              <span>{item.label}</span>
            </Link>
          );
        })}
      </nav>

      {/* Business / User Profile Footer */}
      <div className="border-t border-[#EAEAEA] p-3">
        <div className="flex items-center gap-2 rounded-md px-2 py-1.5">
          <Link
            href="/settings"
            onClick={onClose}
            className="flex min-w-0 flex-1 items-center gap-2.5 rounded-md transition-colors hover:bg-[#F8F8F8] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#AA0003]/25"
          >
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md border border-[#EAEAEA] bg-[#F8F8F8] text-[#242424]">
              <Building2 className="h-4 w-4 text-[#737373]" />
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-xs font-medium text-[#242424]">
                {profile?.business_name || "Wholesale Workspace"}
              </p>
              <p className="truncate text-[11px] text-[#737373]">
                {profile?.full_name || user?.email || "Authenticated"}
              </p>
            </div>
          </Link>
          <button
            type="button"
            onClick={() => void signOut()}
            title="Sign out"
            aria-label="Sign out"
            className="shrink-0 rounded-md p-1.5 text-[#737373] transition-colors hover:bg-[#F8F8F8] hover:text-[#AA0003] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#AA0003]/25"
          >
            <LogOut className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <>
      <aside className="hidden w-60 shrink-0 lg:block">{navContent}</aside>

      {mobileOpen ? (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-[#242424]/30 backdrop-blur-[1px]"
            onClick={onClose}
            aria-hidden="true"
          />
          <aside className="relative z-10 w-64 max-w-[85vw]">{navContent}</aside>
        </div>
      ) : null}
    </>
  );
}
