"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  ArrowDownUp,
  ArrowUpDown,
  ClipboardList,
  Eye,
  Plus,
  Search,
} from "lucide-react";
import { OrderFormModal } from "@/components/orders/create-order-modal";
import {
  formatOrderSource,
  OrderStatusBadge,
} from "@/components/orders/order-status-badge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { ApiError } from "@/lib/inventory-api";
import { listOrders } from "@/lib/order-api";
import { listRetailers } from "@/lib/retailer-api";
import type {
  OrderListResponse,
  OrderSortField,
  OrderStatus,
  SortOrder,
} from "@/types/order";
import type { Retailer } from "@/types/retailer";

const CURRENCY_FORMATTER = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  minimumFractionDigits: 2,
});

function formatCurrency(value: string): string {
  const num = Number(value);
  return Number.isFinite(num) ? CURRENCY_FORMATTER.format(num) : value;
}

export default function OrdersPage() {
  const [searchInput, setSearchInput] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<OrderStatus | "">("");
  const [retailerFilter, setRetailerFilter] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [sortBy, setSortBy] = useState<OrderSortField>("created_at");
  const [sortOrder, setSortOrder] = useState<SortOrder>("desc");
  const [page, setPage] = useState(1);
  const pageSize = 10;

  const [retailers, setRetailers] = useState<Retailer[]>([]);
  const [data, setData] = useState<OrderListResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; status?: number } | null>(null);
  const [reloadTick, setReloadTick] = useState(0);
  const [createOpen, setCreateOpen] = useState(false);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setDebouncedSearch(searchInput);
      setPage(1);
    }, 250);
    return () => window.clearTimeout(timer);
  }, [searchInput]);

  useEffect(() => {
    const controller = new AbortController();
    listRetailers({ page: 1, page_size: 100 }, controller.signal)
      .then((res) => setRetailers(res.items))
      .catch(() => {
        /* Main orders fetch surfaces auth/API errors cleanly */
      });
    return () => controller.abort();
  }, []);

  const refreshOrders = useCallback(() => {
    setLoading(true);
    setReloadTick((prev) => prev + 1);
  }, []);

  useEffect(() => {
    const controller = new AbortController();

    listOrders(
      {
        search: debouncedSearch,
        status: statusFilter,
        retailer_id: retailerFilter || undefined,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
        sort_by: sortBy,
        sort_order: sortOrder,
        page,
        page_size: pageSize,
      },
      controller.signal
    )
      .then((response) => {
        setData(response);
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
            message: "Unable to reach the StockSync API. Verify the backend server is running.",
          });
        }
        setLoading(false);
      });

    return () => controller.abort();
  }, [
    debouncedSearch,
    statusFilter,
    retailerFilter,
    dateFrom,
    dateTo,
    sortBy,
    sortOrder,
    page,
    reloadTick,
  ]);

  function handleSort(field: OrderSortField) {
    setLoading(true);
    if (sortBy === field) {
      setSortOrder((prev) => (prev === "asc" ? "desc" : "asc"));
    } else {
      setSortBy(field);
      setSortOrder("desc");
    }
    setPage(1);
  }

  function renderSortIcon(field: OrderSortField) {
    if (sortBy !== field) {
      return <ArrowUpDown className="h-3.5 w-3.5 text-[#737373]" />;
    }
    return <ArrowDownUp className="h-3.5 w-3.5 text-[#AA0003]" />;
  }

  const summary = data?.summary ?? {
    total_orders: 0,
    pending_approval_count: 0,
    confirmed_count: 0,
    total_pending_value: "0.00",
  };

  return (
    <div className="mx-auto max-w-7xl space-y-5">
      {/* Header */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-lg font-semibold tracking-tight text-[#242424]">
            Orders
          </h2>
          <p className="text-xs text-[#737373]">
            Create manual orders and monitor WhatsApp and dashboard orders awaiting approval.
          </p>
        </div>

        <Button type="button" size="sm" onClick={() => setCreateOpen(true)}>
          <Plus className="h-3.5 w-3.5" />
          Create Order
        </Button>
      </div>

      {/* Summary Strip */}
      <div className="grid grid-cols-2 divide-y divide-[#EAEAEA] rounded-lg border border-[#EAEAEA] bg-white sm:grid-cols-4 sm:divide-y-0 sm:divide-x">
        <div className="p-4">
          <p className="text-xs font-medium text-[#737373]">Total Orders</p>
          <p className="mt-1.5 font-mono text-2xl font-semibold text-[#242424]">
            {summary.total_orders}
          </p>
        </div>
        <div className="p-4">
          <p className="text-xs font-medium text-[#737373]">Pending Approval</p>
          <p className="mt-1.5 font-mono text-2xl font-semibold text-amber-700">
            {summary.pending_approval_count}
          </p>
        </div>
        <div className="p-4">
          <p className="text-xs font-medium text-[#737373]">Confirmed / Active</p>
          <p className="mt-1.5 font-mono text-2xl font-semibold text-emerald-700">
            {summary.confirmed_count}
          </p>
        </div>
        <div className="p-4">
          <p className="text-xs font-medium text-[#737373]">Pending Order Value</p>
          <p className="mt-1.5 font-mono text-xl font-semibold text-[#AA0003]">
            {formatCurrency(summary.total_pending_value)}
          </p>
        </div>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="pt-4">
          <div className="grid gap-3 md:grid-cols-12">
            <div className="relative md:col-span-4">
              <Search className="pointer-events-none absolute top-2.5 left-3 h-3.5 w-3.5 text-[#737373]" />
              <Input
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
                placeholder="Search order ID or retailer..."
                className="pl-8"
              />
            </div>

            <div className="md:col-span-2">
              <Select
                value={statusFilter}
                onChange={(e) => {
                  setLoading(true);
                  setStatusFilter(e.target.value as OrderStatus | "");
                  setPage(1);
                }}
                aria-label="Filter by status"
              >
                <option value="">All Statuses</option>
                <option value="pending_approval">Pending Approval</option>
                <option value="confirmed">Confirmed</option>
                <option value="scheduled">Scheduled</option>
                <option value="dispatched">Dispatched</option>
                <option value="delivered">Delivered</option>
                <option value="needs_clarification">Needs Clarification</option>
                <option value="rejected">Rejected</option>
                <option value="cancelled">Cancelled</option>
              </Select>
            </div>

            <div className="md:col-span-2">
              <Select
                value={retailerFilter}
                onChange={(e) => {
                  setLoading(true);
                  setRetailerFilter(e.target.value);
                  setPage(1);
                }}
                aria-label="Filter by retailer"
              >
                <option value="">All Retailers</option>
                {retailers.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.shop_name}
                  </option>
                ))}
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
                  setStatusFilter("");
                  setRetailerFilter("");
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

      {/* Orders Table */}
      <Card className="overflow-hidden">
        {loading ? (
          <div className="p-10 text-center text-xs text-[#737373]">Loading orders...</div>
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
                    : "Unable to Load Orders"}
              </p>
              <p className="mt-1 max-w-lg text-xs text-[#737373]">{error.message}</p>
            </div>
            <Button type="button" variant="outline" size="sm" onClick={refreshOrders}>
              Retry
            </Button>
          </div>
        ) : !data || data.items.length === 0 ? (
          <div className="flex flex-col items-center gap-3 p-12 text-center">
            <div className="flex h-10 w-10 items-center justify-center rounded-md border border-[#EAEAEA] bg-[#F8F8F8] text-[#AA0003]">
              <ClipboardList className="h-5 w-5" />
            </div>
            <div>
              <p className="text-sm font-semibold text-[#242424]">No orders found</p>
              <p className="mt-1 text-xs text-[#737373]">
                {debouncedSearch || statusFilter || retailerFilter || dateFrom || dateTo
                  ? "Try clearing your search or filter criteria."
                  : "Create your first manual order to submit it for approval."}
              </p>
            </div>
            <Button type="button" size="sm" onClick={() => setCreateOpen(true)}>
              <Plus className="h-3.5 w-3.5" />
              Create Order
            </Button>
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
                        Order ID {renderSortIcon("order_number")}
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
                    <th className="px-4 py-2.5">
                      <button
                        type="button"
                        onClick={() => handleSort("status")}
                        className="inline-flex items-center gap-1.5 hover:text-[#242424]"
                      >
                        Status {renderSortIcon("status")}
                      </button>
                    </th>
                    <th className="px-4 py-2.5">Source</th>
                    <th className="px-4 py-2.5 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#EAEAEA] bg-white">
                  {data.items.map((order) => (
                    <tr key={order.id} className="transition-colors hover:bg-[#F8F8F8]">
                      <td className="px-4 py-2.5 font-mono text-xs font-medium text-[#242424]">
                        <Link
                          href={`/orders/${order.id}`}
                          className="hover:text-[#AA0003] hover:underline"
                        >
                          {order.order_number}
                        </Link>
                      </td>
                      <td className="px-4 py-2.5 font-medium text-[#242424]">
                        <Link
                          href={`/retailers/${order.retailer_id}`}
                          className="hover:text-[#AA0003] hover:underline"
                        >
                          {order.retailer_shop_name}
                        </Link>
                      </td>
                      <td className="px-4 py-2.5 text-xs text-[#737373] whitespace-nowrap">
                        {new Date(order.created_at).toLocaleDateString("en-IN", {
                          day: "2-digit",
                          month: "short",
                          year: "numeric",
                        })}
                      </td>
                      <td className="px-4 py-2.5 text-right font-mono text-xs text-[#242424]">
                        {order.item_count}
                      </td>
                      <td className="px-4 py-2.5 text-right font-mono text-xs font-medium text-[#242424]">
                        {formatCurrency(order.total_amount)}
                      </td>
                      <td className="px-4 py-2.5">
                        <OrderStatusBadge status={order.status} />
                      </td>
                      <td className="px-4 py-2.5">
                        <Badge variant="neutral">{formatOrderSource(order.source)}</Badge>
                      </td>
                      <td className="px-4 py-2.5 text-right">
                        <Link href={`/orders/${order.id}`}>
                          <Button type="button" variant="ghost" size="icon" title="View order">
                            <Eye className="h-3.5 w-3.5" />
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

      {createOpen ? (
        <OrderFormModal
          key="create-order-modal"
          open={createOpen}
          onClose={() => setCreateOpen(false)}
          onSaved={() => refreshOrders()}
        />
      ) : null}
    </div>
  );
}
