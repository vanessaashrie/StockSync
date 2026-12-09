"use client";

import { useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  ArrowDownUp,
  ArrowUpDown,
  Boxes,
  History,
  Pencil,
  Plus,
  Search,
  SlidersHorizontal,
  Trash2,
} from "lucide-react";
import { DeleteProductModal } from "@/components/inventory/delete-product-modal";
import { MovementsModal } from "@/components/inventory/movements-modal";
import { ProductFormModal } from "@/components/inventory/product-form-modal";
import { StockAdjustmentModal } from "@/components/inventory/stock-adjustment-modal";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { ApiError, listProducts } from "@/lib/inventory-api";
import type {
  Product,
  ProductListResponse,
  ProductSortField,
  SortOrder,
  StockStatus,
} from "@/types/inventory";

const CURRENCY_FORMATTER = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  minimumFractionDigits: 2,
});

function formatCurrency(value: string): string {
  const num = Number(value);
  return Number.isFinite(num) ? CURRENCY_FORMATTER.format(num) : value;
}

function StockStatusBadge({ status }: { status: StockStatus }) {
  if (status === "in_stock") {
    return <Badge variant="success">In Stock</Badge>;
  }
  if (status === "low_stock") {
    return <Badge variant="warning">Low Stock</Badge>;
  }
  return <Badge variant="accent">Out of Stock</Badge>;
}

export default function InventoryPage() {
  const [searchInput, setSearchInput] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState<StockStatus | "">("");
  const [sortBy, setSortBy] = useState<ProductSortField>("updated_at");
  const [sortOrder, setSortOrder] = useState<SortOrder>("desc");
  const [page, setPage] = useState(1);
  const pageSize = 10;

  const [data, setData] = useState<ProductListResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; status?: number } | null>(null);
  const [reloadTick, setReloadTick] = useState(0);

  const [formModalState, setFormModalState] = useState<{
    open: boolean;
    product: Product | null;
  }>({ open: false, product: null });
  const [adjustProduct, setAdjustProduct] = useState<Product | null>(null);
  const [historyProduct, setHistoryProduct] = useState<Product | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<Product | null>(null);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setDebouncedSearch(searchInput);
      setPage(1);
    }, 250);
    return () => window.clearTimeout(timer);
  }, [searchInput]);

  const refreshProducts = useCallback(() => {
    setLoading(true);
    setReloadTick((prev) => prev + 1);
  }, []);

  useEffect(() => {
    const controller = new AbortController();

    listProducts(
      {
        search: debouncedSearch,
        category: categoryFilter,
        stock_status: statusFilter,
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
  }, [debouncedSearch, categoryFilter, statusFilter, sortBy, sortOrder, page, reloadTick]);

  function handleSort(field: ProductSortField) {
    setLoading(true);
    if (sortBy === field) {
      setSortOrder((prev) => (prev === "asc" ? "desc" : "asc"));
    } else {
      setSortBy(field);
      setSortOrder("asc");
    }
    setPage(1);
  }

  function renderSortIcon(field: ProductSortField) {
    if (sortBy !== field) {
      return <ArrowUpDown className="h-3.5 w-3.5 text-[#9A7E6E]" />;
    }
    return <ArrowDownUp className="h-3.5 w-3.5 text-[#AA0003]" />;
  }

  const summary = data?.summary ?? {
    total_products: 0,
    in_stock_count: 0,
    low_stock_count: 0,
    out_of_stock_count: 0,
  };

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-lg font-semibold tracking-tight text-[#242424]">
            Inventory & Catalog
          </h2>
          <p className="text-xs text-[#737373]">
            Manage wholesale SKUs, pricing margins, stock thresholds, and movement history.
          </p>
        </div>

        <Button
          type="button"
          size="sm"
          onClick={() => setFormModalState({ open: true, product: null })}
        >
          <Plus className="h-3.5 w-3.5" />
          Add Product
        </Button>
      </div>

      {/* Summary Strip */}
      <div className="grid grid-cols-2 divide-y divide-[#EAEAEA] rounded-lg border border-[#EAEAEA] bg-white sm:grid-cols-4 sm:divide-y-0 sm:divide-x">
        <div className="p-4">
          <p className="text-xs font-medium text-[#737373]">Total Active SKUs</p>
          <p className="mt-1.5 font-mono text-2xl font-semibold text-[#242424]">
            {summary.total_products}
          </p>
        </div>
        <div className="p-4">
          <p className="text-xs font-medium text-[#737373]">In Stock</p>
          <p className="mt-1.5 font-mono text-2xl font-semibold text-emerald-700">
            {summary.in_stock_count}
          </p>
        </div>
        <div className="p-4">
          <p className="text-xs font-medium text-[#737373]">Low Stock</p>
          <p className="mt-1.5 font-mono text-2xl font-semibold text-amber-700">
            {summary.low_stock_count}
          </p>
        </div>
        <div className="p-4">
          <p className="text-xs font-medium text-[#737373]">Out of Stock</p>
          <p className="mt-1.5 font-mono text-2xl font-semibold text-[#AA0003]">
            {summary.out_of_stock_count}
          </p>
        </div>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="pt-5">
          <div className="grid gap-3 md:grid-cols-12">
            <div className="relative md:col-span-5">
              <Search className="pointer-events-none absolute top-2.5 left-3 h-3.5 w-3.5 text-[#737373]" />
              <Input
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
                placeholder="Search by product name or SKU..."
                className="pl-8"
              />
            </div>

            <div className="md:col-span-3">
              <Select
                value={categoryFilter}
                onChange={(e) => {
                  setLoading(true);
                  setCategoryFilter(e.target.value);
                  setPage(1);
                }}
                aria-label="Filter by category"
              >
                <option value="">All Categories</option>
                {(data?.categories ?? []).map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </Select>
            </div>

            <div className="md:col-span-3">
              <Select
                value={statusFilter}
                onChange={(e) => {
                  setLoading(true);
                  setStatusFilter(e.target.value as StockStatus | "");
                  setPage(1);
                }}
                aria-label="Filter by stock status"
              >
                <option value="">All Stock Statuses</option>
                <option value="in_stock">In Stock</option>
                <option value="low_stock">Low Stock</option>
                <option value="out_of_stock">Out of Stock</option>
              </Select>
            </div>

            <div className="md:col-span-1">
              <Button
                type="button"
                variant="outline"
                className="w-full"
                onClick={() => {
                  setLoading(true);
                  setSearchInput("");
                  setDebouncedSearch("");
                  setCategoryFilter("");
                  setStatusFilter("");
                  setPage(1);
                }}
                title="Reset filters"
              >
                Reset
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Main Table / States */}
      <Card className="overflow-hidden">
        {loading ? (
          <div className="p-10 text-center text-xs text-[#737373]">
            Loading inventory catalog...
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
                    : "Unable to Load Inventory"}
              </p>
              <p className="mt-1 max-w-lg text-xs text-[#737373]">{error.message}</p>
            </div>
            <Button type="button" variant="outline" size="sm" onClick={refreshProducts}>
              Retry
            </Button>
          </div>
        ) : !data || data.items.length === 0 ? (
          <div className="flex flex-col items-center gap-3 p-12 text-center">
            <div className="flex h-10 w-10 items-center justify-center rounded-md border border-[#EAEAEA] bg-[#F8F8F8] text-[#AA0003]">
              <Boxes className="h-5 w-5" />
            </div>
            <div>
              <p className="text-sm font-semibold text-[#242424]">No products found</p>
              <p className="mt-1 text-xs text-[#737373]">
                {debouncedSearch || categoryFilter || statusFilter
                  ? "Try clearing your search or filters to view all products."
                  : "Add your first wholesale SKU to start tracking stock and pricing."}
              </p>
            </div>
            <Button
              type="button"
              size="sm"
              onClick={() => setFormModalState({ open: true, product: null })}
            >
              <Plus className="h-3.5 w-3.5" />
              Add Product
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
                        onClick={() => handleSort("name")}
                        className="inline-flex items-center gap-1.5 hover:text-[#242424]"
                      >
                        Product {renderSortIcon("name")}
                      </button>
                    </th>
                    <th className="px-4 py-2.5">
                      <button
                        type="button"
                        onClick={() => handleSort("sku")}
                        className="inline-flex items-center gap-1.5 hover:text-[#242424]"
                      >
                        SKU {renderSortIcon("sku")}
                      </button>
                    </th>
                    <th className="px-4 py-2.5">
                      <button
                        type="button"
                        onClick={() => handleSort("category")}
                        className="inline-flex items-center gap-1.5 hover:text-[#242424]"
                      >
                        Category {renderSortIcon("category")}
                      </button>
                    </th>
                    <th className="px-4 py-2.5">Unit</th>
                    <th className="px-4 py-2.5 text-right">
                      <button
                        type="button"
                        onClick={() => handleSort("purchase_price")}
                        className="inline-flex items-center gap-1.5 hover:text-[#242424]"
                      >
                        Purchase {renderSortIcon("purchase_price")}
                      </button>
                    </th>
                    <th className="px-4 py-2.5 text-right">
                      <button
                        type="button"
                        onClick={() => handleSort("selling_price")}
                        className="inline-flex items-center gap-1.5 hover:text-[#242424]"
                      >
                        Selling {renderSortIcon("selling_price")}
                      </button>
                    </th>
                    <th className="px-4 py-2.5 text-right">
                      <button
                        type="button"
                        onClick={() => handleSort("stock_quantity")}
                        className="inline-flex items-center gap-1.5 hover:text-[#242424]"
                      >
                        Stock {renderSortIcon("stock_quantity")}
                      </button>
                    </th>
                    <th className="px-4 py-2.5">Status</th>
                    <th className="px-4 py-2.5 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#EAEAEA] bg-white">
                  {data.items.map((product) => (
                    <tr key={product.id} className="transition-colors hover:bg-[#F8F8F8]">
                      <td className="px-4 py-2.5 font-medium text-[#242424]">{product.name}</td>
                      <td className="px-4 py-2.5 font-mono text-xs text-[#737373]">
                        {product.sku}
                      </td>
                      <td className="px-4 py-2.5 text-[#242424]">
                        {product.category || <span className="text-[#737373]">Uncategorized</span>}
                      </td>
                      <td className="px-4 py-2.5 text-[#242424]">{product.unit}</td>
                      <td className="px-4 py-2.5 text-right font-mono text-xs text-[#737373]">
                        {formatCurrency(product.purchase_price)}
                      </td>
                      <td className="px-4 py-2.5 text-right font-mono text-xs font-medium text-[#242424]">
                        {formatCurrency(product.selling_price)}
                      </td>
                      <td className="px-4 py-2.5 text-right">
                        <span className="font-mono font-medium text-[#242424]">
                          {product.stock_quantity}
                        </span>
                        <span className="ml-1 text-xs text-[#737373]">
                          / min {product.minimum_stock_level}
                        </span>
                      </td>
                      <td className="px-4 py-2.5">
                        <StockStatusBadge status={product.stock_status} />
                      </td>
                      <td className="px-4 py-2.5">
                        <div className="flex items-center justify-end gap-0.5">
                          <Button
                            type="button"
                            variant="ghost"
                            size="icon"
                            title="Adjust stock"
                            onClick={() => setAdjustProduct(product)}
                          >
                            <SlidersHorizontal className="h-3.5 w-3.5 text-[#AA0003]" />
                          </Button>
                          <Button
                            type="button"
                            variant="ghost"
                            size="icon"
                            title="Movement history"
                            onClick={() => setHistoryProduct(product)}
                          >
                            <History className="h-3.5 w-3.5" />
                          </Button>
                          <Button
                            type="button"
                            variant="ghost"
                            size="icon"
                            title="Edit product"
                            onClick={() =>
                              setFormModalState({ open: true, product })
                            }
                          >
                            <Pencil className="h-3.5 w-3.5" />
                          </Button>
                          <Button
                            type="button"
                            variant="ghost"
                            size="icon"
                            title="Delete product"
                            onClick={() => setDeleteTarget(product)}
                          >
                            <Trash2 className="h-3.5 w-3.5 text-[#FF6B6B]" />
                          </Button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Pagination */}
            <div className="flex flex-col gap-3 border-t border-[#EAEAEA] bg-white px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
              <p className="text-xs text-[#737373]">
                Showing page <span className="font-medium text-[#242424]">{data.page}</span> of{" "}
                <span className="font-medium text-[#242424]">{data.total_pages}</span> (
                {data.total} products)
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

      {/* Modals */}
      {formModalState.open ? (
        <ProductFormModal
          key={formModalState.product?.id ?? "new-product"}
          open={formModalState.open}
          product={formModalState.product}
          onClose={() => setFormModalState({ open: false, product: null })}
          onSaved={refreshProducts}
        />
      ) : null}

      {adjustProduct ? (
        <StockAdjustmentModal
          key={`adjust-${adjustProduct.id}`}
          open={true}
          product={adjustProduct}
          onClose={() => setAdjustProduct(null)}
          onAdjusted={refreshProducts}
        />
      ) : null}

      {historyProduct ? (
        <MovementsModal
          key={`history-${historyProduct.id}`}
          open={true}
          product={historyProduct}
          onClose={() => setHistoryProduct(null)}
        />
      ) : null}

      {deleteTarget ? (
        <DeleteProductModal
          key={`delete-${deleteTarget.id}`}
          open={true}
          product={deleteTarget}
          onClose={() => setDeleteTarget(null)}
          onDeleted={refreshProducts}
        />
      ) : null}
    </div>
  );
}
