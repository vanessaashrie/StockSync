"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  ArrowDownUp,
  ArrowRight,
  ArrowUpDown,
  Search,
  ShieldCheck,
} from "lucide-react";
import { OrderStatusBadge } from "@/components/orders/order-status-badge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { listApprovalQueue } from "@/lib/approval-api";
import { ApiError } from "@/lib/inventory-api";
import type {
  ApprovalQueueListResponse,
  ApprovalSortField,
  ApprovalStatusFilter,
  SortOrder,
} from "@/types/approval";

const CURRENCY_FORMATTER = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  minimumFractionDigits: 2,
});

function formatCurrency(value: string): string {
  const num = Number(value);
  return Number.isFinite(num) ? CURRENCY_FORMATTER.format(num) : value;
}

export default function ApprovalsPage() {
  const [searchInput, setSearchInput] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [statusFilter, setStatusFilter] =
    useState<ApprovalStatusFilter>("pending_approval");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [sortBy, setSortBy] = useState<ApprovalSortField>("created_at");
  const [sortOrder, setSortOrder] = useState<SortOrder>("desc");
  const [page, setPage] = useState(1);
  const pageSize = 10;

  const [data, setData] = useState<ApprovalQueueListResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; status?: number } | null>(
    null
  );
  const [reloadTick, setReloadTick] = useState(0);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setDebouncedSearch(searchInput);
      setPage(1);
    }, 250);
    return () => window.clearTimeout(timer);
  }, [searchInput]);

  const refreshQueue = useCallback(() => {
    setLoading(true);
    setReloadTick((prev) => prev + 1);
  }, []);

  useEffect(() => {
    const controller = new AbortController();

    listApprovalQueue(
      {
        search: debouncedSearch,
        status: statusFilter,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
        sort_by: sortBy,
        sort_order: sortOrder,
        page,
        page_size: pageSize,
      },
      controller.signal
    )
      .then((res) => {
        setData(res);
        setError(null);
        setLoading(false);
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        setData(null);
        if (err instanceof ApiError) {
          setError({ message: err.message, status: err.status });
        } else {
          setError({
            message:
              "Unable to reach the StockSync API. Verify the backend server is running.",
          });
        }
        setLoading(false);
      });

    return () => controller.abort();
  }, [
    debouncedSearch,
    statusFilter,
    dateFrom,
    dateTo,
    sortBy,
    sortOrder,
    page,
    reloadTick,
  ]);

  function handleSort(field: ApprovalSortField) {
    setLoading(true);
    if (sortBy === field) {
      setSortOrder((prev) => (prev === "asc" ? "desc" : "asc"));
    } else {
      setSortBy(field);
      setSortOrder("desc");
    }
    setPage(1);
  }

  function renderSortIcon(field: ApprovalSortField) {
    if (sortBy !== field) {
      return <ArrowUpDown className="h-3.5 w-3.5 text-[#737373]" />;
    }
    return <ArrowDownUp className="h-3.5 w-3.5 text-[#AA0003]" />;
  }

  const summary = data?.summary ?? {
    pending_approval_count: 0,
    total_pending_value: "0.00",
    ready_to_approve_count: 0,
    stock_issue_count: 0,
  };

  return (
    <div className="mx-auto max-w-7xl space-y-5">
      {/* Header */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-lg font-semibold tracking-tight text-[#242424]">
            Order Approvals
          </h2>
          <p className="text-xs text-[#737373]">
            Review pending orders, verify live stock availability, and confirm before inventory deduction.
          </p>
        </div>

        <Link href="/orders">
          <Button variant="outline" size="sm">
            View All Orders
          </Button>
        </Link>
      </div>

      {/* Summary Strip */}
      <div className="grid grid-cols-2 divide-y divide-[#EAEAEA] rounded-lg border border-[#EAEAEA] bg-white sm:grid-cols-4 sm:divide-y-0 sm:divide-x">
        <div className="p-4">
          <p className="text-xs font-medium text-[#737373]">Pending Approval</p>
          <p className="mt-1.5 font-mono text-2xl font-semibold text-[#242424]">
            {summary.pending_approval_count}
          </p>
        </div>
        <div className="p-4">
          <p className="text-xs font-medium text-[#737373]">Pending Value</p>
          <p className="mt-1.5 font-mono text-xl font-semibold text-[#AA0003]">
            {formatCurrency(summary.total_pending_value)}
          </p>
        </div>
        <div className="p-4">
          <p className="text-xs font-medium text-[#737373]">Stock Ready</p>
          <p className="mt-1.5 font-mono text-2xl font-semibold text-emerald-700">
            {summary.ready_to_approve_count}
          </p>
        </div>
        <div className="p-4">
          <p className="text-xs font-medium text-[#737373]">Stock Warnings</p>
          <p className="mt-1.5 font-mono text-2xl font-semibold text-[#FF6B6B]">
            {summary.stock_issue_count}
          </p>
        </div>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="pt-4">
          <div className="grid gap-3 md:grid-cols-12">
            <div className="relative md:col-span-5">
              <Search className="pointer-events-none absolute top-2.5 left-3 h-3.5 w-3.5 text-[#737373]" />
              <Input
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
                placeholder="Search by order reference or retailer..."
                className="pl-8"
              />
            </div>

            <div className="md:col-span-3">
              <Select
                value={statusFilter}
                onChange={(e) => {
                  setLoading(true);
                  setStatusFilter(e.target.value as ApprovalStatusFilter);
                  setPage(1);
                }}
                aria-label="Filter by approval status"
              >
                <option value="pending_approval">Pending Approval</option>
                <option value="confirmed">Confirmed</option>
                <option value="rejected">Rejected</option>
                <option value="all">All Review Decisions</option>
              </Select>
            </div>

            <div className="md:col-span-1">
              <Input
                type="date"
                value={dateFrom}
                onChange={(e) => {
                  setLoading(true);
                  setDateFrom(e.target.value);
                  setPage(1);
                }}
                title="From date"
              />
            </div>

            <div className="md:col-span-1">
              <Input
                type="date"
                value={dateTo}
                onChange={(e) => {
                  setLoading(true);
                  setDateTo(e.target.value);
                  setPage(1);
                }}
                title="To date"
              />
            </div>

            <div className="md:col-span-2">
              <Button
                type="button"
                variant="outline"
                className="w-full"
                onClick={() => {
                  setLoading(true);
                  setSearchInput("");
                  setDebouncedSearch("");
                  setStatusFilter("pending_approval");
                  setDateFrom("");
                  setDateTo("");
                  setPage(1);
                }}
              >
                Reset
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Queue Table */}
      <Card className="overflow-hidden">
        {loading ? (
          <div className="p-10 text-center text-xs text-[#737373]">
            Loading approvals queue...
          </div>
        ) : error ? (
          <div className="flex flex-col items-center gap-3 p-10 text-center">
            <div className="flex h-10 w-10 items-center justify-center rounded-full bg-[#FF6B6B]/10 text-[#AA0003]">
              <AlertCircle className="h-5 w-5" />
            </div>
            <div>
              <p className="text-sm font-semibold text-[#242424]">
                {error.status === 401 || error.status === 403
                  ? "Authentication Required"
                  : error.status === 503
                    ? "Backend Configuration Needed"
                    : "Unable to Load Approvals"}
              </p>
              <p className="mt-1 max-w-lg text-xs text-[#737373]">{error.message}</p>
            </div>
            <Button type="button" variant="outline" size="sm" onClick={refreshQueue}>
              Retry
            </Button>
          </div>
        ) : !data || data.items.length === 0 ? (
          <div className="flex flex-col items-center gap-3 p-12 text-center">
            <div className="flex h-10 w-10 items-center justify-center rounded-md border border-[#EAEAEA] bg-[#F8F8F8] text-[#AA0003]">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div>
              <p className="text-sm font-semibold text-[#242424]">
                No orders matching this view
              </p>
              <p className="mt-1 text-xs text-[#737373]">
                {statusFilter === "pending_approval"
                  ? "All pending orders have been reviewed."
                  : "Try clearing your search or date filters."}
              </p>
            </div>
          </div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-[13px]">
                <thead className="border-b border-[#EAEAEA] bg-[#F8F8F8] text-[11px] font-medium uppercase tracking-wider text-[#737373]">
                  <tr>
                    <th className="px-4 py-2.5">
                      <button
                        type="button"
                        onClick={() => handleSort("order_number")}
                        className="inline-flex items-center gap-1.5 hover:text-[#242424]"
                      >
                        Order Ref {renderSortIcon("order_number")}
                      </button>
                    </th>
                    <th className="px-4 py-2.5">Retailer</th>
                    <th className="px-4 py-2.5">
                      <button
                        type="button"
                        onClick={() => handleSort("created_at")}
                        className="inline-flex items-center gap-1.5 hover:text-[#242424]"
                      >
                        Order Date {renderSortIcon("created_at")}
                      </button>
                    </th>
                    <th className="px-4 py-2.5">
                      <button
                        type="button"
                        onClick={() => handleSort("requested_delivery_date")}
                        className="inline-flex items-center gap-1.5 hover:text-[#242424]"
                      >
                        Req. Delivery {renderSortIcon("requested_delivery_date")}
                      </button>
                    </th>
                    <th className="px-4 py-2.5 text-right">Items</th>
                    <th className="px-4 py-2.5 text-right">
                      <button
                        type="button"
                        onClick={() => handleSort("total_amount")}
                        className="inline-flex items-center gap-1.5 hover:text-[#242424]"
                      >
                        Total {renderSortIcon("total_amount")}
                      </button>
                    </th>
                    <th className="px-4 py-2.5">Stock Check</th>
                    <th className="px-4 py-2.5">Status</th>
                    <th className="px-4 py-2.5 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#EAEAEA] bg-white">
                  {data.items.map((item) => (
                    <tr key={item.id} className="transition-colors hover:bg-[#F8F8F8]">
                      <td className="px-4 py-2.5 font-mono text-xs font-medium text-[#242424]">
                        <Link
                          href={`/approvals/${item.id}`}
                          className="hover:text-[#AA0003] hover:underline"
                        >
                          {item.order_number}
                        </Link>
                      </td>
                      <td className="px-4 py-2.5 font-medium text-[#242424]">
                        {item.retailer_shop_name}
                      </td>
                      <td className="px-4 py-2.5 text-xs text-[#737373] whitespace-nowrap">
                        {new Date(item.created_at).toLocaleDateString("en-IN", {
                          day: "2-digit",
                          month: "short",
                          year: "numeric",
                        })}
                      </td>
                      <td className="px-4 py-2.5 text-xs text-[#737373] whitespace-nowrap">
                        {item.requested_delivery_date
                          ? new Date(item.requested_delivery_date).toLocaleDateString(
                              "en-IN",
                              { day: "2-digit", month: "short", year: "numeric" }
                            )
                          : "—"}
                      </td>
                      <td className="px-4 py-2.5 text-right font-mono text-xs text-[#242424]">
                        {item.item_count}
                      </td>
                      <td className="px-4 py-2.5 text-right font-mono text-xs font-medium text-[#242424]">
                        {formatCurrency(item.total_amount)}
                      </td>
                      <td className="px-4 py-2.5">
                        {item.stock_availability === "sufficient" ? (
                          <Badge variant="success">Stock Ready</Badge>
                        ) : (
                          <Badge variant="accent">
                            {item.insufficient_items_count} Shortage
                          </Badge>
                        )}
                      </td>
                      <td className="px-4 py-2.5">
                        <OrderStatusBadge status={item.status} />
                      </td>
                      <td className="px-4 py-2.5 text-right">
                        <Link href={`/approvals/${item.id}`}>
                          <Button type="button" variant="outline" size="sm">
                            Review
                            <ArrowRight className="h-3 w-3" />
                          </Button>
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="flex flex-col gap-3 border-t border-[#EAEAEA] bg-white px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
              <p className="text-xs text-[#737373]">
                Showing page <span className="font-medium text-[#242424]">{data.page}</span> of{" "}
                <span className="font-medium text-[#242424]">{data.total_pages}</span> (
                {data.total} orders)
              </p>
              <div className="flex items-center gap-2">
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  disabled={page <= 1}
                  onClick={() => {
                    setLoading(true);
                    setPage((p) => Math.max(1, p - 1));
                  }}
                >
                  Previous
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  disabled={page >= data.total_pages}
                  onClick={() => {
                    setLoading(true);
                    setPage((p) => p + 1);
                  }}
                >
                  Next
                </Button>
              </div>
            </div>
          </>
        )}
      </Card>
    </div>
  );
}
