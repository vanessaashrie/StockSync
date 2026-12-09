"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  ArrowDownUp,
  ArrowRight,
  ArrowUpDown,
  Search,
  Truck,
} from "lucide-react";
import { DeliveryStatusBadge } from "@/components/deliveries/delivery-status-badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { listDeliveries } from "@/lib/delivery-api";
import { ApiError } from "@/lib/inventory-api";
import type {
  DeliveryListResponse,
  DeliverySortField,
  DeliveryStatus,
  SortOrder,
} from "@/types/delivery";

export default function DeliveriesPage() {
  const [searchInput, setSearchInput] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<DeliveryStatus | "">("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [sortBy, setSortBy] = useState<DeliverySortField>("scheduled_date");
  const [sortOrder, setSortOrder] = useState<SortOrder>("desc");
  const [page, setPage] = useState(1);
  const pageSize = 10;

  const [data, setData] = useState<DeliveryListResponse | null>(null);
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

  const refreshDeliveries = useCallback(() => {
    setLoading(true);
    setReloadTick((prev) => prev + 1);
  }, []);

  useEffect(() => {
    const controller = new AbortController();

    listDeliveries(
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

  function handleSort(field: DeliverySortField) {
    setLoading(true);
    if (sortBy === field) {
      setSortOrder((prev) => (prev === "asc" ? "desc" : "asc"));
    } else {
      setSortBy(field);
      setSortOrder("desc");
    }
    setPage(1);
  }

  function renderSortIcon(field: DeliverySortField) {
    if (sortBy !== field) {
      return <ArrowUpDown className="h-3.5 w-3.5 text-[#737373]" />;
    }
    return <ArrowDownUp className="h-3.5 w-3.5 text-[#AA0003]" />;
  }

  const summary = data?.summary ?? {
    total_deliveries: 0,
    scheduled_count: 0,
    dispatched_count: 0,
    delivered_count: 0,
    failed_count: 0,
  };

  return (
    <div className="mx-auto max-w-7xl space-y-5">
      {/* Header */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-lg font-semibold tracking-tight text-[#242424]">
            Deliveries
          </h2>
          <p className="text-xs text-[#737373]">
            Deliveries are created automatically upon order approval and tracked through dispatch and completion.
          </p>
        </div>
        <Link href="/approvals">
          <Button variant="outline" size="sm">
            Go to Approvals
          </Button>
        </Link>
      </div>

      {/* 5-Column KPI Strip */}
      <div className="grid grid-cols-2 divide-y divide-[#EAEAEA] rounded-lg border border-[#EAEAEA] bg-white sm:grid-cols-5 sm:divide-y-0 sm:divide-x">
        <div className="p-4">
          <p className="text-xs font-medium text-[#737373]">Total Deliveries</p>
          <p className="mt-1.5 font-mono text-2xl font-semibold text-[#242424]">
            {summary.total_deliveries}
          </p>
        </div>
        <div className="p-4">
          <p className="text-xs font-medium text-[#737373]">Scheduled</p>
          <p className="mt-1.5 font-mono text-2xl font-semibold text-amber-700">
            {summary.scheduled_count}
          </p>
        </div>
        <div className="p-4">
          <p className="text-xs font-medium text-[#737373]">Dispatched</p>
          <p className="mt-1.5 font-mono text-2xl font-semibold text-[#AA0003]">
            {summary.dispatched_count}
          </p>
        </div>
        <div className="p-4">
          <p className="text-xs font-medium text-[#737373]">Delivered</p>
          <p className="mt-1.5 font-mono text-2xl font-semibold text-emerald-700">
            {summary.delivered_count}
          </p>
        </div>
        <div className="p-4">
          <p className="text-xs font-medium text-[#737373]">Failed</p>
          <p className="mt-1.5 font-mono text-2xl font-semibold text-[#FF6B6B]">
            {summary.failed_count}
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
                placeholder="Search delivery ref, order #, or retailer..."
                className="pl-8"
              />
            </div>

            <div className="md:col-span-3">
              <Select
                value={statusFilter}
                onChange={(e) => {
                  setLoading(true);
                  setStatusFilter(e.target.value as DeliveryStatus | "");
                  setPage(1);
                }}
                aria-label="Filter by delivery status"
              >
                <option value="">All Statuses</option>
                <option value="scheduled">Scheduled</option>
                <option value="dispatched">Dispatched</option>
                <option value="delivered">Delivered</option>
                <option value="failed">Failed</option>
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
                title="Scheduled from"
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
                title="Scheduled to"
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
                  setStatusFilter("");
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

      {/* Deliveries Table */}
      <Card className="overflow-hidden">
        {loading ? (
          <div className="p-10 text-center text-xs text-[#737373]">
            Loading deliveries...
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
                    : "Unable to Load Deliveries"}
              </p>
              <p className="mt-1 max-w-lg text-xs text-[#737373]">{error.message}</p>
            </div>
            <Button type="button" variant="outline" size="sm" onClick={refreshDeliveries}>
              Retry
            </Button>
          </div>
        ) : !data || data.items.length === 0 ? (
          <div className="flex flex-col items-center gap-3 p-12 text-center">
            <div className="flex h-10 w-10 items-center justify-center rounded-md border border-[#EAEAEA] bg-[#F8F8F8] text-[#AA0003]">
              <Truck className="h-5 w-5" />
            </div>
            <div>
              <p className="text-sm font-semibold text-[#242424]">No deliveries found</p>
              <p className="mt-1 text-xs text-[#737373]">
                {debouncedSearch || statusFilter || dateFrom || dateTo
                  ? "Try clearing your search or filters."
                  : "Approve a pending order in Approvals to schedule its delivery automatically."}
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
                        onClick={() => handleSort("delivery_reference")}
                        className="inline-flex items-center gap-1.5 hover:text-[#242424]"
                      >
                        Delivery Ref {renderSortIcon("delivery_reference")}
                      </button>
                    </th>
                    <th className="px-4 py-2.5">Order Ref</th>
                    <th className="px-4 py-2.5">Retailer / Shop</th>
                    <th className="px-4 py-2.5">Delivery Address</th>
                    <th className="px-4 py-2.5">
                      <button
                        type="button"
                        onClick={() => handleSort("scheduled_date")}
                        className="inline-flex items-center gap-1.5 hover:text-[#242424]"
                      >
                        Scheduled {renderSortIcon("scheduled_date")}
                      </button>
                    </th>
                    <th className="px-4 py-2.5">
                      <button
                        type="button"
                        onClick={() => handleSort("status")}
                        className="inline-flex items-center gap-1.5 hover:text-[#242424]"
                      >
                        Status {renderSortIcon("status")}
                      </button>
                    </th>
                    <th className="px-4 py-2.5 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#EAEAEA] bg-white">
                  {data.items.map((d) => (
                    <tr key={d.id} className="transition-colors hover:bg-[#F8F8F8]">
                      <td className="px-4 py-2.5 font-mono text-xs font-medium text-[#242424]">
                        <Link
                          href={`/deliveries/${d.id}`}
                          className="hover:text-[#AA0003] hover:underline"
                        >
                          {d.delivery_reference}
                        </Link>
                      </td>
                      <td className="px-4 py-2.5 font-mono text-xs text-[#737373]">
                        <Link
                          href={`/orders/${d.order_id}`}
                          className="hover:text-[#AA0003] hover:underline"
                        >
                          {d.order_number}
                        </Link>
                      </td>
                      <td className="px-4 py-2.5">
                        <p className="font-medium text-[#242424]">
                          {d.retailer_name_snapshot}
                        </p>
                        <p className="font-mono text-[11px] text-[#737373]">
                          {d.retailer_phone_snapshot}
                        </p>
                      </td>
                      <td className="max-w-xs truncate px-4 py-2.5 text-xs text-[#737373]">
                        {d.delivery_address_snapshot || "—"}
                      </td>
                      <td className="px-4 py-2.5 text-xs text-[#737373] whitespace-nowrap">
                        {d.scheduled_date
                          ? new Date(d.scheduled_date).toLocaleDateString("en-IN", {
                              day: "2-digit",
                              month: "short",
                              year: "numeric",
                            })
                          : "—"}
                      </td>
                      <td className="px-4 py-2.5">
                        <DeliveryStatusBadge status={d.status} />
                      </td>
                      <td className="px-4 py-2.5 text-right">
                        <Link href={`/deliveries/${d.id}`}>
                          <Button type="button" variant="outline" size="sm">
                            Manage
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
                {data.total} deliveries)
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
