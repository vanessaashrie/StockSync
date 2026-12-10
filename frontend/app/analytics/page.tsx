"use client";

import { useCallback, useEffect, useState } from "react";
import { AlertCircle } from "lucide-react";
import { PaymentDeliveryPanels } from "@/components/analytics/payment-delivery-panels";
import { SalesCharts } from "@/components/analytics/sales-charts";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  getAnalyticsOverview,
  getDeliveryAnalytics,
  getPaymentAnalytics,
  getProductAnalytics,
  getRetailerAnalytics,
  getSalesAnalytics,
} from "@/lib/analytics-api";
import { ApiError } from "@/lib/inventory-api";
import type {
  AnalyticsOverview,
  DatePreset,
  DeliveryAnalytics,
  PaymentAnalytics,
  ProductAnalytics,
  RetailerAnalytics,
  SalesAnalytics,
  SalesGranularity,
} from "@/types/analytics";

const CURRENCY_FORMATTER = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  minimumFractionDigits: 2,
});

function formatCurrency(value: string | number): string {
  const num = Number(value);
  return Number.isFinite(num) ? CURRENCY_FORMATTER.format(num) : String(value);
}

const PRESET_OPTIONS: { key: DatePreset; label: string }[] = [
  { key: "today", label: "Today" },
  { key: "7d", label: "Last 7 Days" },
  { key: "30d", label: "Last 30 Days" },
  { key: "this_month", label: "This Month" },
  { key: "custom", label: "Custom" },
];

export default function AnalyticsPage() {
  const [preset, setPreset] = useState<DatePreset>("30d");
  const [customFrom, setCustomFrom] = useState("");
  const [customTo, setCustomTo] = useState("");
  const [granularity, setGranularity] = useState<SalesGranularity>("daily");
  const [productPage, setProductPage] = useState(1);
  const [retailerPage, setRetailerPage] = useState(1);

  const [overview, setOverview] = useState<AnalyticsOverview | null>(null);
  const [sales, setSales] = useState<SalesAnalytics | null>(null);
  const [products, setProducts] = useState<ProductAnalytics | null>(null);
  const [retailers, setRetailers] = useState<RetailerAnalytics | null>(null);
  const [payments, setPayments] = useState<PaymentAnalytics | null>(null);
  const [deliveries, setDeliveries] = useState<DeliveryAnalytics | null>(null);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; status?: number } | null>(
    null
  );
  const [reloadTick, setReloadTick] = useState(0);

  const refreshAll = useCallback(() => {
    setLoading(true);
    setReloadTick((prev) => prev + 1);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    const range = {
      preset,
      date_from: preset === "custom" ? customFrom || undefined : undefined,
      date_to: preset === "custom" ? customTo || undefined : undefined,
    };

    Promise.all([
      getAnalyticsOverview(range, controller.signal),
      getSalesAnalytics({ ...range, granularity }, controller.signal),
      getProductAnalytics({ ...range, page: productPage, page_size: 8 }, controller.signal),
      getRetailerAnalytics({ ...range, page: retailerPage, page_size: 8 }, controller.signal),
      getPaymentAnalytics(range, controller.signal),
      getDeliveryAnalytics(range, controller.signal),
    ])
      .then(([ov, sl, pr, rt, py, dl]) => {
        setOverview(ov);
        setSales(sl);
        setProducts(pr);
        setRetailers(rt);
        setPayments(py);
        setDeliveries(dl);
        setError(null);
        setLoading(false);
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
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
  }, [preset, customFrom, customTo, granularity, productPage, retailerPage, reloadTick]);

  return (
    <div className="mx-auto max-w-7xl space-y-5">
      {/* Header & Date Filters */}
      <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h2 className="text-lg font-semibold tracking-tight text-[#242424]">
            Analytics & Reports
          </h2>
          <p className="text-xs text-[#737373]">
            Confirmed sales revenue, collections, dues, product velocity, and delivery performance.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          {PRESET_OPTIONS.map((opt) => (
            <Button
              key={opt.key}
              type="button"
              size="sm"
              variant={preset === opt.key ? "default" : "outline"}
              onClick={() => {
                setLoading(true);
                setPreset(opt.key);
                setProductPage(1);
                setRetailerPage(1);
              }}
            >
              {opt.label}
            </Button>
          ))}
        </div>
      </div>

      {preset === "custom" ? (
        <Card>
          <CardContent className="flex flex-wrap items-center gap-3 pt-4">
            <div className="flex items-center gap-2">
              <span className="text-xs text-[#737373]">From</span>
              <Input
                type="date"
                value={customFrom}
                onChange={(e) => {
                  setLoading(true);
                  setCustomFrom(e.target.value);
                }}
                className="w-40"
              />
            </div>
            <div className="flex items-center gap-2">
              <span className="text-xs text-[#737373]">To</span>
              <Input
                type="date"
                value={customTo}
                onChange={(e) => {
                  setLoading(true);
                  setCustomTo(e.target.value);
                }}
                className="w-40"
              />
            </div>
          </CardContent>
        </Card>
      ) : null}

      {loading ? (
        <Card className="p-10 text-center text-xs text-[#737373]">
          Computing analytics from database records...
        </Card>
      ) : error ? (
        <Card className="flex flex-col items-center gap-3 p-10 text-center">
          <div className="flex h-10 w-10 items-center justify-center rounded-full bg-[#FF6B6B]/10 text-[#AA0003]">
            <AlertCircle className="h-5 w-5" />
          </div>
          <div>
            <p className="text-sm font-semibold text-[#242424]">
              {error.status === 401 || error.status === 403
                ? "Authentication Required"
                : "Unable to Load Analytics"}
            </p>
            <p className="mt-1 max-w-lg text-xs text-[#737373]">{error.message}</p>
          </div>
          <Button type="button" variant="outline" size="sm" onClick={refreshAll}>
            Retry
          </Button>
        </Card>
      ) : (
        <>
          {/* 5-Column KPI Strip */}
          <div className="grid grid-cols-1 divide-y divide-[#EAEAEA] rounded-lg border border-[#EAEAEA] bg-white sm:grid-cols-2 sm:divide-y-0 sm:divide-x lg:grid-cols-5">
            <div className="p-4">
              <p className="text-xs font-medium text-[#737373]">Confirmed Sales Revenue</p>
              <p className="mt-1.5 font-mono text-xl font-semibold text-[#242424]">
                {formatCurrency(overview?.total_sales_revenue ?? "0.00")}
              </p>
              <p className="mt-1 text-[11px] text-[#737373]">
                {overview?.revenue_change_pct !== null &&
                overview?.revenue_change_pct !== undefined
                  ? `${overview.revenue_change_pct >= 0 ? "+" : ""}${overview.revenue_change_pct}% vs prior period`
                  : "By order date"}
              </p>
            </div>
            <div className="p-4">
              <p className="text-xs font-medium text-[#737373]">Confirmed Orders</p>
              <p className="mt-1.5 font-mono text-xl font-semibold text-[#242424]">
                {overview?.confirmed_orders_count ?? 0}
              </p>
              <p className="mt-1 text-[11px] text-[#737373]">
                {overview?.orders_change_pct !== null &&
                overview?.orders_change_pct !== undefined
                  ? `${overview.orders_change_pct >= 0 ? "+" : ""}${overview.orders_change_pct}% vs prior period`
                  : "Excludes pending/rejected"}
              </p>
            </div>
            <div className="p-4">
              <p className="text-xs font-medium text-[#737373]">Average Order Value</p>
              <p className="mt-1.5 font-mono text-xl font-semibold text-[#242424]">
                {formatCurrency(overview?.average_order_value ?? "0.00")}
              </p>
              <p className="mt-1 text-[11px] text-[#737373]">Confirmed revenue / orders</p>
            </div>
            <div className="p-4">
              <p className="text-xs font-medium text-[#737373]">Payments Collected</p>
              <p className="mt-1.5 font-mono text-xl font-semibold text-emerald-700">
                {formatCurrency(overview?.payments_collected ?? "0.00")}
              </p>
              <p className="mt-1 text-[11px] text-[#737373]">By payment date</p>
            </div>
            <div className="p-4">
              <p className="text-xs font-medium text-[#737373]">Outstanding Dues</p>
              <p className="mt-1.5 font-mono text-xl font-semibold text-[#AA0003]">
                {formatCurrency(overview?.outstanding_dues ?? "0.00")}
              </p>
              <p className="mt-1 text-[11px] text-[#737373]">All-time confirmed − paid</p>
            </div>
          </div>

          {/* Sales Charts */}
          <SalesCharts
            sales={sales}
            granularity={granularity}
            onGranularityChange={(g) => {
              setLoading(true);
              setGranularity(g);
            }}
          />

          {/* Payments & Deliveries */}
          <PaymentDeliveryPanels payments={payments} deliveries={deliveries} />

          {/* Product Analytics */}
          <Card className="overflow-hidden">
            <CardHeader className="flex flex-col gap-2 border-b border-[#EAEAEA] pb-3.5 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <CardTitle>Product Sales Breakdown</CardTitle>
                <CardDescription>
                  Ranked from confirmed order item snapshots
                </CardDescription>
              </div>
              <div className="flex items-center gap-2">
                <Badge variant="warning">
                  {products?.low_stock_count ?? 0} Low Stock
                </Badge>
                <Badge variant="accent">
                  {products?.out_of_stock_count ?? 0} Out of Stock
                </Badge>
              </div>
            </CardHeader>

            {!products || products.items.length === 0 ? (
              <CardContent className="py-8 text-center text-xs text-[#737373]">
                No product sales recorded for confirmed orders in this date range.
              </CardContent>
            ) : (
              <>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-[13px]">
                    <thead className="border-b border-[#EAEAEA] bg-[#F8F8F8] text-[11px] font-medium uppercase tracking-wider text-[#737373]">
                      <tr>
                        <th className="px-4 py-2.5">Product</th>
                        <th className="px-4 py-2.5">SKU</th>
                        <th className="px-4 py-2.5 text-right">Qty Sold</th>
                        <th className="px-4 py-2.5 text-right">Orders</th>
                        <th className="px-4 py-2.5 text-right">Sales Revenue</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#EAEAEA] bg-white">
                      {products.items.map((item) => (
                        <tr key={item.product_id}>
                          <td className="px-4 py-2.5 font-medium text-[#242424]">
                            {item.product_name}
                          </td>
                          <td className="px-4 py-2.5 font-mono text-xs text-[#737373]">
                            {item.sku}
                          </td>
                          <td className="px-4 py-2.5 text-right font-mono text-xs text-[#242424]">
                            {item.quantity_sold}
                          </td>
                          <td className="px-4 py-2.5 text-right font-mono text-xs text-[#737373]">
                            {item.order_count}
                          </td>
                          <td className="px-4 py-2.5 text-right font-mono text-xs font-semibold text-[#242424]">
                            {formatCurrency(item.sales_revenue)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div className="flex items-center justify-between border-t border-[#EAEAEA] px-4 py-2.5 text-xs text-[#737373]">
                  <span>
                    Page {products.page} of {products.total_pages}
                  </span>
                  <div className="flex gap-2">
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      disabled={productPage <= 1}
                      onClick={() => {
                        setLoading(true);
                        setProductPage((p) => Math.max(1, p - 1));
                      }}
                    >
                      Previous
                    </Button>
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      disabled={productPage >= products.total_pages}
                      onClick={() => {
                        setLoading(true);
                        setProductPage((p) => p + 1);
                      }}
                    >
                      Next
                    </Button>
                  </div>
                </div>
              </>
            )}
          </Card>

          {/* Retailer Analytics */}
          <Card className="overflow-hidden">
            <CardHeader className="border-b border-[#EAEAEA] pb-3.5">
              <CardTitle>Retailer Purchases & Outstanding Dues</CardTitle>
              <CardDescription>
                Period purchases vs. real all-time outstanding dues after recorded payments
              </CardDescription>
            </CardHeader>

            {!retailers || retailers.items.length === 0 ? (
              <CardContent className="py-8 text-center text-xs text-[#737373]">
                No active retailers found.
              </CardContent>
            ) : (
              <>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-[13px]">
                    <thead className="border-b border-[#EAEAEA] bg-[#F8F8F8] text-[11px] font-medium uppercase tracking-wider text-[#737373]">
                      <tr>
                        <th className="px-4 py-2.5">Retailer</th>
                        <th className="px-4 py-2.5 text-right">Period Orders</th>
                        <th className="px-4 py-2.5 text-right">Period Purchases</th>
                        <th className="px-4 py-2.5 text-right">All-Time Paid</th>
                        <th className="px-4 py-2.5 text-right">Outstanding Dues</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#EAEAEA] bg-white">
                      {retailers.items.map((r) => (
                        <tr key={r.retailer_id}>
                          <td className="px-4 py-2.5 font-medium text-[#242424]">
                            {r.shop_name}
                          </td>
                          <td className="px-4 py-2.5 text-right font-mono text-xs text-[#737373]">
                            {r.period_order_count}
                          </td>
                          <td className="px-4 py-2.5 text-right font-mono text-xs text-[#242424]">
                            {formatCurrency(r.period_purchases)}
                          </td>
                          <td className="px-4 py-2.5 text-right font-mono text-xs text-emerald-700">
                            {formatCurrency(r.all_time_payments)}
                          </td>
                          <td className="px-4 py-2.5 text-right font-mono text-xs font-semibold text-[#AA0003]">
                            {formatCurrency(r.outstanding_dues)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div className="flex items-center justify-between border-t border-[#EAEAEA] px-4 py-2.5 text-xs text-[#737373]">
                  <span>
                    Page {retailers.page} of {retailers.total_pages}
                  </span>
                  <div className="flex gap-2">
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      disabled={retailerPage <= 1}
                      onClick={() => {
                        setLoading(true);
                        setRetailerPage((p) => Math.max(1, p - 1));
                      }}
                    >
                      Previous
                    </Button>
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      disabled={retailerPage >= retailers.total_pages}
                      onClick={() => {
                        setLoading(true);
                        setRetailerPage((p) => p + 1);
                      }}
                    >
                      Next
                    </Button>
                  </div>
                </div>
              </>
            )}
          </Card>
        </>
      )}
    </div>
  );
}
