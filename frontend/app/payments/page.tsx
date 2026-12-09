"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  ArrowDownUp,
  ArrowUpDown,
  IndianRupee,
  Plus,
  Search,
} from "lucide-react";
import { RecordPaymentModal } from "@/components/payments/record-payment-modal";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { ApiError } from "@/lib/inventory-api";
import { listPayments } from "@/lib/payment-api";
import { listRetailers } from "@/lib/retailer-api";
import type {
  PaymentListResponse,
  PaymentMethod,
  PaymentSortField,
  SortOrder,
} from "@/types/payment";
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

function formatMethod(method: PaymentMethod): string {
  if (method === "upi") return "UPI";
  if (method === "bank_transfer") return "Bank Transfer";
  return "Cash";
}

export default function PaymentsPage() {
  const [searchInput, setSearchInput] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [methodFilter, setMethodFilter] = useState<PaymentMethod | "">("");
  const [retailerFilter, setRetailerFilter] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [sortBy, setSortBy] = useState<PaymentSortField>("payment_date");
  const [sortOrder, setSortOrder] = useState<SortOrder>("desc");
  const [page, setPage] = useState(1);
  const pageSize = 10;

  const [retailers, setRetailers] = useState<Retailer[]>([]);
  const [data, setData] = useState<PaymentListResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; status?: number } | null>(
    null
  );
  const [reloadTick, setReloadTick] = useState(0);
  const [recordOpen, setRecordOpen] = useState(false);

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
        /* Main payments fetch surfaces auth/API errors cleanly */
      });
    return () => controller.abort();
  }, []);

  const refreshPayments = useCallback(() => {
    setLoading(true);
    setReloadTick((prev) => prev + 1);
  }, []);

  useEffect(() => {
    const controller = new AbortController();

    listPayments(
      {
        search: debouncedSearch,
        payment_method: methodFilter,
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
    methodFilter,
    retailerFilter,
    dateFrom,
    dateTo,
    sortBy,
    sortOrder,
    page,
    reloadTick,
  ]);

  function handleSort(field: PaymentSortField) {
    setLoading(true);
    if (sortBy === field) {
      setSortOrder((prev) => (prev === "asc" ? "desc" : "asc"));
    } else {
      setSortBy(field);
      setSortOrder("desc");
    }
    setPage(1);
  }

  function renderSortIcon(field: PaymentSortField) {
    if (sortBy !== field) {
      return <ArrowUpDown className="h-3.5 w-3.5 text-[#737373]" />;
    }
    return <ArrowDownUp className="h-3.5 w-3.5 text-[#AA0003]" />;
  }

  const summary = data?.summary ?? {
    total_collected: "0.00",
    total_outstanding: "0.00",
    collected_today: "0.00",
    payment_count: 0,
  };

  return (
    <div className="mx-auto max-w-7xl space-y-5">
      {/* Header */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-lg font-semibold tracking-tight text-[#242424]">
            Payments & Dues
          </h2>
          <p className="text-xs text-[#737373]">
            Record partial or full settlements and monitor outstanding retailer receivables.
          </p>
        </div>

        <Button type="button" size="sm" onClick={() => setRecordOpen(true)}>
          <Plus className="h-3.5 w-3.5" />
          Record Payment
        </Button>
      </div>

      {/* Summary Strip */}
      <div className="grid grid-cols-2 divide-y divide-[#EAEAEA] rounded-lg border border-[#EAEAEA] bg-white sm:grid-cols-4 sm:divide-y-0 sm:divide-x">
        <div className="p-4">
          <p className="text-xs font-medium text-[#737373]">Total Collected</p>
          <p className="mt-1.5 font-mono text-xl font-semibold text-emerald-700">
            {formatCurrency(summary.total_collected)}
          </p>
        </div>
        <div className="p-4">
          <p className="text-xs font-medium text-[#737373]">Total Outstanding Dues</p>
          <p className="mt-1.5 font-mono text-xl font-semibold text-[#AA0003]">
            {formatCurrency(summary.total_outstanding)}
          </p>
        </div>
        <div className="p-4">
          <p className="text-xs font-medium text-[#737373]">Received Today</p>
          <p className="mt-1.5 font-mono text-xl font-semibold text-[#242424]">
            {formatCurrency(summary.collected_today)}
          </p>
        </div>
        <div className="p-4">
          <p className="text-xs font-medium text-[#737373]">Payment Records</p>
          <p className="mt-1.5 font-mono text-2xl font-semibold text-[#242424]">
            {summary.payment_count}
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
                placeholder="Search retailer, order #, or reference ID..."
                className="pl-8"
              />
            </div>

            <div className="md:col-span-2">
              <Select
                value={methodFilter}
                onChange={(e) => {
                  setLoading(true);
                  setMethodFilter(e.target.value as PaymentMethod | "");
                  setPage(1);
                }}
                aria-label="Filter by payment method"
              >
                <option value="">All Methods</option>
                <option value="cash">Cash</option>
                <option value="upi">UPI</option>
                <option value="bank_transfer">Bank Transfer</option>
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
                  setMethodFilter("");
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

      {/* Payments Table */}
      <Card className="overflow-hidden">
        {loading ? (
          <div className="p-10 text-center text-xs text-[#737373]">
            Loading payment records...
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
                    : "Unable to Load Payments"}
              </p>
              <p className="mt-1 max-w-lg text-xs text-[#737373]">{error.message}</p>
            </div>
            <Button type="button" variant="outline" size="sm" onClick={refreshPayments}>
              Retry
            </Button>
          </div>
        ) : !data || data.items.length === 0 ? (
          <div className="flex flex-col items-center gap-3 p-12 text-center">
            <div className="flex h-10 w-10 items-center justify-center rounded-md border border-[#EAEAEA] bg-[#F8F8F8] text-[#AA0003]">
              <IndianRupee className="h-5 w-5" />
            </div>
            <div>
              <p className="text-sm font-semibold text-[#242424]">
                No payments recorded yet
              </p>
              <p className="mt-1 text-xs text-[#737373]">
                {debouncedSearch || methodFilter || retailerFilter || dateFrom || dateTo
                  ? "Try clearing your search or filters."
                  : "Record a Cash, UPI, or Bank Transfer payment against confirmed retailer dues."}
              </p>
            </div>
            <Button type="button" size="sm" onClick={() => setRecordOpen(true)}>
              <Plus className="h-3.5 w-3.5" />
              Record Payment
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
                        onClick={() => handleSort("payment_date")}
                        className="inline-flex items-center gap-1.5 hover:text-[#242424]"
                      >
                        Payment Date {renderSortIcon("payment_date")}
                      </button>
                    </th>
                    <th className="px-4 py-2.5">Retailer</th>
                    <th className="px-4 py-2.5">Order Allocation</th>
                    <th className="px-4 py-2.5">Method</th>
                    <th className="px-4 py-2.5">Reference ID</th>
                    <th className="px-4 py-2.5 text-right">
                      <button
                        type="button"
                        onClick={() => handleSort("amount")}
                        className="inline-flex items-center gap-1.5 hover:text-[#242424]"
                      >
                        Amount {renderSortIcon("amount")}
                      </button>
                    </th>
                    <th className="px-4 py-2.5">Notes</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#EAEAEA] bg-white">
                  {data.items.map((p) => (
                    <tr key={p.id} className="transition-colors hover:bg-[#F8F8F8]">
                      <td className="px-4 py-2.5 text-xs text-[#737373] whitespace-nowrap">
                        {new Date(p.payment_date).toLocaleDateString("en-IN", {
                          day: "2-digit",
                          month: "short",
                          year: "numeric",
                        })}
                      </td>
                      <td className="px-4 py-2.5 font-medium text-[#242424]">
                        <Link
                          href={`/retailers/${p.retailer_id}`}
                          className="hover:text-[#AA0003] hover:underline"
                        >
                          {p.retailer_shop_name}
                        </Link>
                      </td>
                      <td className="px-4 py-2.5 font-mono text-xs text-[#737373]">
                        {p.order_id && p.order_number ? (
                          <Link
                            href={`/orders/${p.order_id}`}
                            className="text-[#242424] hover:text-[#AA0003] hover:underline"
                          >
                            {p.order_number}
                          </Link>
                        ) : (
                          "General Account"
                        )}
                      </td>
                      <td className="px-4 py-2.5">
                        <Badge variant="neutral">{formatMethod(p.payment_method)}</Badge>
                      </td>
                      <td className="px-4 py-2.5 font-mono text-xs text-[#737373]">
                        {p.reference_id || "—"}
                      </td>
                      <td className="px-4 py-2.5 text-right font-mono text-xs font-semibold text-emerald-700">
                        {formatCurrency(p.amount)}
                      </td>
                      <td className="max-w-xs truncate px-4 py-2.5 text-xs text-[#737373]">
                        {p.notes || "—"}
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
                {data.total} records)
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

      {recordOpen ? (
        <RecordPaymentModal
          key="record-payment-modal"
          open={recordOpen}
          onClose={() => setRecordOpen(false)}
          onRecorded={refreshPayments}
        />
      ) : null}
    </div>
  );
}
