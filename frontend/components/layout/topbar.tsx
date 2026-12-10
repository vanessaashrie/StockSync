"use client";

import { usePathname } from "next/navigation";
import { Menu, RefreshCw } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useBackendHealth } from "@/hooks/use-backend-health";
import { NAV_ITEMS } from "@/lib/navigation";
import { OVERVIEW_REFRESH_EVENT } from "@/lib/overview-events";

interface TopbarProps {
  onMenuOpen: () => void;
}

export function Topbar({ onMenuOpen }: TopbarProps) {
  const pathname = usePathname();
  const currentNav =
    NAV_ITEMS.find((item) =>
      item.href === "/" ? pathname === "/" : pathname.startsWith(item.href)
    ) ?? NAV_ITEMS[0];

  const { data, loading, error, refresh } = useBackendHealth();
  const refreshPageData = () => {
    refresh();
    if (pathname === "/") {
      window.dispatchEvent(new Event(OVERVIEW_REFRESH_EVENT));
    }
  };

  return (
    <header className="sticky top-0 z-30 flex h-14 items-center justify-between gap-4 border-b border-[#EAEAEA] bg-white/95 px-4 backdrop-blur-xs sm:px-6">
      <div className="flex min-w-0 items-center gap-3">
        <button
          type="button"
          onClick={onMenuOpen}
          aria-label="Open navigation menu"
          className="rounded-md border border-[#EAEAEA] bg-white p-1.5 text-[#242424] hover:bg-[#F8F8F8] lg:hidden"
        >
          <Menu className="h-4 w-4" />
        </button>
        <div className="flex min-w-0 items-baseline gap-3">
          <h1 className="truncate text-sm font-semibold text-[#242424] sm:text-base">
            {currentNav.label}
          </h1>
          <span className="hidden truncate text-xs text-[#737373] md:inline">
            {currentNav.description}
          </span>
        </div>
      </div>

      <div className="flex shrink-0 items-center gap-2">
        {loading ? (
          <Badge variant="neutral">API: Checking</Badge>
        ) : error ? (
          <Badge variant="accent">API: Offline</Badge>
        ) : data?.database === "connected" ? (
          <Badge variant="success">API + DB Connected</Badge>
        ) : (
          <Badge variant="warning">DB Pending</Badge>
        )}

        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={refreshPageData}
          title={
            pathname === "/"
              ? "Refresh backend health and overview data"
              : "Refresh backend health check"
          }
        >
          <RefreshCw className="h-3.5 w-3.5 text-[#737373]" />
          <span className="hidden sm:inline">Refresh</span>
        </Button>
      </div>
    </header>
  );
}
