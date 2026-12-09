"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  ArrowDownUp,
  ArrowUpDown,
  Eye,
  Pencil,
  Plus,
  Search,
  Store,
  Trash2,
} from "lucide-react";
import { DeleteRetailerModal } from "@/components/retailers/delete-retailer-modal";
import { RetailerFormModal } from "@/components/retailers/retailer-form-modal";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { ApiError } from "@/lib/inventory-api";
import { listRetailers } from "@/lib/retailer-api";
import type {
  BalanceStatusFilter,
  Retailer,
  RetailerListResponse,
  RetailerSortField,
  SortOrder,
} from "@/types/retailer";

const CURRENCY_FORMATTER = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  minimumFractionDigits: 2,
});

function formatCurrency(value: string): string {
  const num = Number(value);
  return Number.isFinite(num) ? CURRENCY_FORMATTER.format(num) : value;
}

function formatDate(value: string | null): string {
  if (!value) return "—";
  return new Date(value).toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

export default function RetailersPage() {
  const [searchInput, setSearchInput] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [balanceFilter, setBalanceFilter] = useState<BalanceStatusFilter>("all");
  const [sortBy, setSortBy] = useState<RetailerSortField>("shop_name");
  const [sortOrder, setSortOrder] = useState<SortOrder>("asc");
  const [page, setPage] = useState(1);
  const pageSize = 10;

  const [data, setData] = useState<RetailerListResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; status?: number } | null>(null);
  const [reloadTick, setReloadTick] = useState(0);

  const [formState, setFormState] = useState<{
    open: boolean;
    retailer: Retailer | null;
  }>({ open: false, retailer: null });
  const [deleteTarget, setDeleteTarget] = useState<Retailer | null>(null);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setDebouncedSearch(searchInput);
      setPage(1);
    }, 250);
    return () => window.clearTimeout(timer);
  }, [searchInput]);

  const refreshRetailers = useCallback(() => {
    setLoading(true);
    setReloadTick((prev) => prev + 1);
  }, []);

  useEffect(() => {
    const controller = new AbortController();

    listRetailers(
      {
        search: debouncedSearch,
        balance_status: balanceFilter,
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
  }, [debouncedSearch, balanceFilter, sortBy, sortOrder, page, reloadTick]);

  function handleSort(field: RetailerSortField) {
    setLoading(true);
    if (sortBy === field) {
      setSortOrder((prev) => (prev === "asc" ? "desc" : "asc"));
    } else {
      setSortBy(field);
      setSortOrder("asc");
    }
    setPage(1);
  }

  function renderSortIcon(field: RetailerSortField) {
    if (sortBy !== field) {
      return <ArrowUpDown className="h-3.5 w-3.5 text-[#737373]" />;
    }
    return <ArrowDownUp className="h-3.5 w-3.5 text-[#AA0003]" />;
  }

  const summary = data?.summary ?? {
    total_retailers: 0,
    retailers_with_balance: 0,
    total_purchases: "0.00",
    total_outstanding: "0.00",
  };

  return (
    <div className="mx-auto max-w-7xl space-y-5">
      {/* Header */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-lg font-semibold tracking-tight text-[#242424]">
            Retailer Directory
          </h2>
          <p className="text-xs text-[#737373]">
            Manage kirana stores, contact details, purchase history, and outstanding balances.
          </p>
        </div>

        <Button
          type="button"
          size="sm"
          onClick={() => setFormState({ open: true, retailer: null })}
        >
          <Plus className="h-3.5 w-3.5" />
          Add Retailer
        </Button>
      </div>

      {/* Summary Strip */}
      <div className="grid grid-cols-2 divide-y divide-[#EAEAEA] rounded-lg border border-[#EAEAEA] bg-white sm:grid-cols-4 sm:divide-y-0 sm:divide-x">
        <div className="p-4">
          <p className="text-xs font-medium text-[#737373]">Total Retailers</p>
          <p className="mt-1.5 font-mono text-2xl font-semibold text-[#242424]">
            {summary.total_retailers}
          </p>
        </div>
        <div className="p-4">
          <p className="text-xs font-medium text-[#737373]">With Balance</p>
          <p className="mt-1.5 font-mono text-2xl font-semibold text-[#AA0003]">
            {summary.retailers_with_balance}
          </p>
        </div>
        <div className="p-4">
          <p className="text-xs font-medium text-[#737373]">Confirmed Purchases</p>
          <p className="mt-1.5 font-mono text-xl font-semibold text-[#242424]">
            {formatCurrency(summary.total_purchases)}
          </p>
        </div>
        <div className="p-4">
          <p className="text-xs font-medium text-[#737373]">Total Outstanding</p>
          <p className="mt-1.5 font-mono text-xl font-semibold text-[#AA0003]">
            {formatCurrency(summary.total_outstanding)}
          </p>
        </div>
      </div>

      {/* Search & Filters */}
      <Card>
        <CardContent className="pt-4">
          <div className="grid gap-3 md:grid-cols-12">
            <div className="relative md:col-span-7">
              <Search className="pointer-events-none absolute top-2.5 left-3 h-3.5 w-3.5 text-[#737373]" />
              <Input
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
                placeholder="Search by shop name, owner, phone, or address..."
                className="pl-8"
              />
            </div>

            <div className="md:col-span-3">
              <Select
                value={balanceFilter}
                onChange={(e) => {
                  setLoading(true);
                  setBalanceFilter(e.target.value as BalanceStatusFilter);
                  setPage(1);
                }}
                aria-label="Filter by balance status"
              >
                <option value="all">All Balances</option>
                <option value="with_balance">Outstanding Balance</option>
                <option value="settled">Settled (Zero Balance)</option>
              </Select>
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
                  setBalanceFilter("all");
                  setPage(1);
                }}
              >
                Reset
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Directory Table */}
      <Card className="overflow-hidden">
        {loading ? (
          <div className="p-10 text-center text-xs text-[#737373]">
            Loading retailer directory...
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
                    : "Unable to Load Retailers"}
              </p>
              <p className="mt-1 max-w-lg text-xs text-[#737373]">{error.message}</p>
            </div>
            <Button type="button" variant="outline" size="sm" onClick={refreshRetailers}>
              Retry
            </Button>
          </div>
        ) : !data || data.items.length === 0 ? (
          <div className="flex flex-col items-center gap-3 p-12 text-center">
            <div className="flex h-10 w-10 items-center justify-center rounded-md border border-[#EAEAEA] bg-[#F8F8F8] text-[#AA0003]">
              <Store className="h-5 w-5" />
            </div>
            <div>
              <p className="text-sm font-semibold text-[#242424]">No retailers found</p>
              <p className="mt-1 text-xs text-[#737373]">
                {debouncedSearch || balanceFilter !== "all"
                  ? "Try clearing your search or filter criteria."
                  : "Add your first retailer to track purchases and balances."}
              </p>
            </div>
            <Button
              type="button"
              size="sm"
              onClick={() => setFormState({ open: true, retailer: null })}
            >
              <Plus className="h-3.5 w-3.5" />
              Add Retailer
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
                        onClick={() => handleSort("shop_name")}
                        className="inline-flex items-center gap-1.5 hover:text-[#242424]"
                      >
                        Shop Name {renderSortIcon("shop_name")}
                      </button>
                    </th>
                    <th className="px-4 py-2.5">
                      <button
                        type="button"
                        onClick={() => handleSort("owner_name")}
                        className="inline-flex items-center gap-1.5 hover:text-[#242424]"
                      >
                        Owner {renderSortIcon("owner_name")}
                      </button>
                    </th>
                    <th className="px-4 py-2.5">Phone</th>
                    <th className="px-4 py-2.5">Address</th>
                    <th className="px-4 py-2.5 text-right">
                      <button
                        type="button"
                        onClick={() => handleSort("total_purchases")}
                        className="inline-flex items-center gap-1.5 hover:text-[#242424]"
                      >
                        Total Purchases {renderSortIcon("total_purchases")}
                      </button>
                    </th>
                    <th className="px-4 py-2.5 text-right">
                      <button
                        type="button"
                        onClick={() => handleSort("outstanding_balance")}
                        className="inline-flex items-center gap-1.5 hover:text-[#242424]"
                      >
                        Outstanding {renderSortIcon("outstanding_balance")}
                      </button>
                    </th>
                    <th className="px-4 py-2.5">
                      <button
                        type="button"
                        onClick={() => handleSort("last_order_date")}
                        className="inline-flex items-center gap-1.5 hover:text-[#242424]"
                      >
                        Last Order {renderSortIcon("last_order_date")}
                      </button>
                    </th>
                    <th className="px-4 py-2.5 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#EAEAEA] bg-white">
                  {data.items.map((retailer) => {
                    const hasBalance = Number(retailer.outstanding_balance) > 0;
                    return (
                      <tr key={retailer.id} className="transition-colors hover:bg-[#F8F8F8]">
                        <td className="px-4 py-2.5 font-medium text-[#242424]">
                          <Link
                            href={`/retailers/${retailer.id}`}
                            className="hover:text-[#AA0003] hover:underline"
                          >
                            {retailer.shop_name}
                          </Link>
                        </td>
                        <td className="px-4 py-2.5 text-[#242424]">
                          {retailer.owner_name || <span className="text-[#737373]">—</span>}
                        </td>
                        <td className="px-4 py-2.5 font-mono text-xs text-[#737373]">
                          {retailer.phone_number}
                        </td>
                        <td className="max-w-xs truncate px-4 py-2.5 text-xs text-[#737373]">
                          {retailer.address || "—"}
                        </td>
                        <td className="px-4 py-2.5 text-right font-mono text-xs text-[#242424]">
                          {formatCurrency(retailer.total_purchases)}
                        </td>
                        <td className="px-4 py-2.5 text-right">
                          <Badge variant={hasBalance ? "accent" : "success"}>
                            {formatCurrency(retailer.outstanding_balance)}
                          </Badge>
                        </td>
                        <td className="px-4 py-2.5 text-xs text-[#737373] whitespace-nowrap">
                          {formatDate(retailer.last_order_date)}
                        </td>
                        <td className="px-4 py-2.5">
                          <div className="flex items-center justify-end gap-0.5">
                            <Link href={`/retailers/${retailer.id}`}>
                              <Button type="button" variant="ghost" size="icon" title="View profile">
                                <Eye className="h-3.5 w-3.5" />
                              </Button>
                            </Link>
                            <Button
                              type="button"
                              variant="ghost"
                              size="icon"
                              title="Edit retailer"
                              onClick={() => setFormState({ open: true, retailer })}
                            >
                              <Pencil className="h-3.5 w-3.5" />
                            </Button>
                            <Button
                              type="button"
                              variant="ghost"
                              size="icon"
                              title="Delete retailer"
                              onClick={() => setDeleteTarget(retailer)}
                            >
                              <Trash2 className="h-3.5 w-3.5 text-[#FF6B6B]" />
                            </Button>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            <div className="flex flex-col gap-3 border-t border-[#EAEAEA] bg-white px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
              <p className="text-xs text-[#737373]">
                Showing page <span className="font-medium text-[#242424]">{data.page}</span> of{" "}
                <span className="font-medium text-[#242424]">{data.total_pages}</span> (
                {data.total} retailers)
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

      {formState.open ? (
        <RetailerFormModal
          key={formState.retailer?.id ?? "new-retailer"}
          open={formState.open}
          retailer={formState.retailer}
          onClose={() => setFormState({ open: false, retailer: null })}
          onSaved={refreshRetailers}
        />
      ) : null}

      {deleteTarget ? (
        <DeleteRetailerModal
          key={`delete-retailer-${deleteTarget.id}`}
          open={true}
          retailer={deleteTarget}
          onClose={() => setDeleteTarget(null)}
          onDeleted={refreshRetailers}
        />
      ) : null}
    </div>
  );
}
