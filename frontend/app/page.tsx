"use client";

import Link from "next/link";
import {
  AlertCircle,
  AlertTriangle,
  ArrowRight,
  Bot,
  ClipboardList,
  Plus,
  ShieldCheck,
  Truck,
} from "lucide-react";
import { OverviewChart } from "@/components/overview/overview-chart";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { useOverviewData } from "@/hooks/use-overview-data";

const CURRENCY_FORMATTER = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  maximumFractionDigits: 2,
});

const DATE_FORMATTER = new Intl.DateTimeFormat("en-IN", {
  day: "numeric",
  month: "short",
});

function formatCurrency(value: string): string {
  const amount = Number(value);
  return Number.isFinite(amount) ? CURRENCY_FORMATTER.format(amount) : value;
}

function formatDate(value: string | null): string {
  if (!value) return "Not scheduled";
  const date = new Date(`${value.slice(0, 10)}T00:00:00`);
  return Number.isNaN(date.getTime()) ? value : DATE_FORMATTER.format(date);
}

function formatLabel(value: string): string {
  return value.replaceAll("_", " ");
}

export default function OverviewPage() {
  const { data, loading, error, refresh } = useOverviewData();

  const kpis = data
    ? [
        {
          label: "Pending Approvals",
          value: data.approvals.summary.pending_approval_count,
          hint: "Awaiting staff review",
          href: "/approvals",
        },
        {
          label: "Low-Stock Alerts",
          value: data.products.summary.low_stock_count,
          hint: "Below minimum threshold",
          href: "/inventory",
        },
        {
          label: "Scheduled Deliveries",
          value: data.deliveries.total,
          hint: "Today's dispatch queue",
          href: "/deliveries",
        },
        {
          label: "Active SKUs",
          value: data.products.summary.total_products,
          hint: "Active catalog products",
          href: "/inventory",
        },
      ]
    : [];

  return (
    <div className="mx-auto max-w-7xl space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-lg font-semibold tracking-tight text-[#242424]">
            Operations Overview
          </h2>
          <p className="text-xs text-[#737373]">
            Monitor incoming orders, stock health, and scheduled dispatches.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Link href="/inventory">
            <Button size="sm">
              <Plus className="h-3.5 w-3.5" />
              Add Product
            </Button>
          </Link>
          <Link href="/approvals">
            <Button variant="outline" size="sm">
              <ShieldCheck className="h-3.5 w-3.5 text-[#AA0003]" />
              Approvals
            </Button>
          </Link>
          <Link href="/orders">
            <Button variant="outline" size="sm">
              <ClipboardList className="h-3.5 w-3.5 text-[#737373]" />
              Orders
            </Button>
          </Link>
          <Link href="/ai-assistant">
            <Button variant="outline" size="sm">
              <Bot className="h-3.5 w-3.5 text-[#737373]" />
              AI Assistant
            </Button>
          </Link>
        </div>
      </div>

      {error ? (
        <Card>
          <CardContent className="flex flex-col gap-3 pt-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-start gap-2">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-[#AA0003]" />
              <div>
                <p className="text-sm font-medium text-[#242424]">
                  Could not load live overview data
                </p>
                <p className="mt-1 text-xs text-[#737373]">{error}</p>
              </div>
            </div>
            <Button type="button" size="sm" variant="outline" onClick={refresh}>
              Retry
            </Button>
          </CardContent>
        </Card>
      ) : loading || !data ? (
        <Card>
          <CardContent className="py-10 text-center text-sm text-[#737373]">
            Loading business overview...
          </CardContent>
        </Card>
      ) : (
        <>
          <div className="grid grid-cols-1 divide-y divide-[#EAEAEA] rounded-lg border border-[#EAEAEA] bg-white sm:grid-cols-2 sm:divide-y-0 sm:divide-x lg:grid-cols-4">
            {kpis.map((kpi) => (
              <Link
                key={kpi.label}
                href={kpi.href}
                className="group flex flex-col justify-between p-4 transition-colors hover:bg-[#F8F8F8]"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium text-[#737373]">
                    {kpi.label}
                  </span>
                  <ArrowRight className="h-3.5 w-3.5 text-[#737373] opacity-0 transition-opacity group-hover:opacity-100" />
                </div>
                <div className="mt-2 flex items-baseline justify-between gap-2">
                  <span className="font-mono text-2xl font-semibold tracking-tight text-[#242424]">
                    {kpi.value}
                  </span>
                  <span className="text-[11px] text-[#737373]">{kpi.hint}</span>
                </div>
              </Link>
            ))}
          </div>

          <div className="grid gap-5 lg:grid-cols-12">
            <div className="lg:col-span-7">
              <OverviewChart sales={data.sales} />
            </div>

            <div className="space-y-5 lg:col-span-5">
              <Card>
                <CardHeader className="flex flex-row items-center justify-between border-b border-[#EAEAEA] pb-3">
                  <div className="flex items-center gap-2">
                    <ShieldCheck className="h-4 w-4 text-[#AA0003]" />
                    <CardTitle>Pending Approvals</CardTitle>
                  </div>
                  <Link
                    href="/approvals"
                    className="text-xs font-medium text-[#AA0003] hover:underline"
                  >
                    View queue
                  </Link>
                </CardHeader>
                <CardContent className="pt-4">
                  {data.approvals.items.length === 0 ? (
                    <div className="rounded-md border border-dashed border-[#EAEAEA] bg-[#F8F8F8] px-4 py-5 text-center">
                      <p className="text-xs font-medium text-[#242424]">
                        No orders awaiting approval
                      </p>
                      <p className="mt-1 text-[11px] text-[#737373]">
                        New pending orders will appear here.
                      </p>
                    </div>
                  ) : (
                    <ul className="divide-y divide-[#EAEAEA]">
                      {data.approvals.items.map((order) => (
                        <li key={order.id}>
                          <Link
                            href={`/approvals/${order.id}`}
                            className="flex items-center justify-between gap-3 py-2.5 hover:text-[#AA0003]"
                          >
                            <span className="min-w-0">
                              <span className="block truncate text-xs font-medium">
                                {order.order_number} · {order.retailer_shop_name}
                              </span>
                              <span className="text-[11px] text-[#737373]">
                                {order.item_count} items · {order.stock_availability} stock
                              </span>
                            </span>
                            <span className="shrink-0 text-xs font-medium">
                              {formatCurrency(order.total_amount)}
                            </span>
                          </Link>
                        </li>
                      ))}
                    </ul>
                  )}
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="flex flex-row items-center justify-between border-b border-[#EAEAEA] pb-3">
                  <div className="flex items-center gap-2">
                    <AlertTriangle className="h-4 w-4 text-[#FF6B6B]" />
                    <CardTitle>Low-Stock Alerts</CardTitle>
                  </div>
                  <Link
                    href="/inventory"
                    className="text-xs font-medium text-[#AA0003] hover:underline"
                  >
                    Manage stock
                  </Link>
                </CardHeader>
                <CardContent className="pt-2">
                  {data.products.items.length === 0 ? (
                    <p className="py-4 text-center text-xs text-[#737373]">
                      No products are below their minimum stock level.
                    </p>
                  ) : (
                    <ul className="divide-y divide-[#EAEAEA]">
                      {data.products.items.map((product) => (
                        <li
                          key={product.id}
                          className="flex items-center justify-between gap-3 py-2.5"
                        >
                          <span className="min-w-0">
                            <span className="block truncate text-xs font-medium text-[#242424]">
                              {product.name}
                            </span>
                            <span className="text-[11px] text-[#737373]">
                              SKU {product.sku}
                            </span>
                          </span>
                          <span className="shrink-0 text-xs text-[#AA0003]">
                            {product.stock_quantity} / {product.minimum_stock_level}
                          </span>
                        </li>
                      ))}
                    </ul>
                  )}
                </CardContent>
              </Card>
            </div>
          </div>

          <div className="grid gap-5 lg:grid-cols-12">
            <Card className="lg:col-span-8">
              <CardHeader className="flex flex-row items-center justify-between border-b border-[#EAEAEA] pb-3.5">
                <div>
                  <CardTitle>Recent Orders</CardTitle>
                  <CardDescription>
                    Latest orders across WhatsApp and dashboard intake
                  </CardDescription>
                </div>
                <Link
                  href="/orders"
                  className="text-xs font-medium text-[#AA0003] hover:underline"
                >
                  All orders
                </Link>
              </CardHeader>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-[13px]">
                  <thead className="border-b border-[#EAEAEA] bg-[#F8F8F8] text-[11px] font-medium uppercase tracking-wider text-[#737373]">
                    <tr>
                      <th className="px-4 py-2.5">Order</th>
                      <th className="px-4 py-2.5">Retailer</th>
                      <th className="px-4 py-2.5">Source</th>
                      <th className="px-4 py-2.5">Status</th>
                      <th className="px-4 py-2.5 text-right">Total</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.orders.items.length === 0 ? (
                      <tr>
                        <td colSpan={5} className="px-4 py-8 text-center">
                          <p className="text-xs font-medium text-[#242424]">
                            No orders recorded yet
                          </p>
                          <p className="mt-1 text-[11px] text-[#737373]">
                            Orders will appear here when created.
                          </p>
                        </td>
                      </tr>
                    ) : (
                      data.orders.items.map((order) => (
                        <tr
                          key={order.id}
                          className="border-b border-[#EAEAEA] last:border-0"
                        >
                          <td className="px-4 py-3">
                            <Link
                              href={`/orders/${order.id}`}
                              className="font-medium text-[#AA0003] hover:underline"
                            >
                              {order.order_number}
                            </Link>
                          </td>
                          <td className="px-4 py-3">{order.retailer_shop_name}</td>
                          <td className="px-4 py-3 capitalize">
                            {formatLabel(order.source)}
                          </td>
                          <td className="px-4 py-3 capitalize">
                            {formatLabel(order.status)}
                          </td>
                          <td className="px-4 py-3 text-right">
                            {formatCurrency(order.total_amount)}
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </Card>

            <Card className="lg:col-span-4">
              <CardHeader className="flex flex-row items-center justify-between border-b border-[#EAEAEA] pb-3.5">
                <div className="flex items-center gap-2">
                  <Truck className="h-4 w-4 text-[#737373]" />
                  <CardTitle>Today&apos;s Dispatch Queue</CardTitle>
                </div>
                <Badge variant="neutral">{data.deliveries.total} scheduled</Badge>
              </CardHeader>
              <CardContent className="pt-2">
                {data.deliveries.items.length === 0 ? (
                  <div className="rounded-md border border-dashed border-[#EAEAEA] bg-[#F8F8F8] px-4 py-8 text-center">
                    <p className="text-xs font-medium text-[#242424]">
                      No deliveries scheduled for today
                    </p>
                    <p className="mt-1 text-[11px] text-[#737373]">
                      Approved orders scheduled for today appear here.
                    </p>
                  </div>
                ) : (
                  <ul className="divide-y divide-[#EAEAEA]">
                    {data.deliveries.items.map((delivery) => (
                      <li key={delivery.id}>
                        <Link
                          href={`/deliveries/${delivery.id}`}
                          className="block py-2.5 hover:text-[#AA0003]"
                        >
                          <span className="block truncate text-xs font-medium">
                            {delivery.order_number} · {delivery.retailer_name_snapshot}
                          </span>
                          <span className="text-[11px] text-[#737373]">
                            {formatDate(delivery.scheduled_date)} ·{" "}
                            {formatLabel(delivery.status)}
                          </span>
                        </Link>
                      </li>
                    ))}
                  </ul>
                )}
              </CardContent>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
