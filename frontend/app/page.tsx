"use client";

import Link from "next/link";
import {
  AlertTriangle,
  ArrowRight,
  Bot,
  Boxes,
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
import { useBackendHealth } from "@/hooks/use-backend-health";

const KPI_METRICS = [
  {
    label: "Pending Approvals",
    value: "—",
    hint: "Awaiting staff review",
    href: "/approvals",
  },
  {
    label: "Low-Stock Alerts",
    value: "—",
    hint: "Below minimum threshold",
    href: "/inventory",
  },
  {
    label: "Scheduled Deliveries",
    value: "—",
    hint: "Today's dispatch queue",
    href: "/orders",
  },
  {
    label: "Active SKUs",
    value: "—",
    hint: "Synced from catalog",
    href: "/inventory",
  },
];

export default function OverviewPage() {
  const { data, loading, error } = useBackendHealth();

  return (
    <div className="mx-auto max-w-7xl space-y-5">
      {/* Top Action Bar */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-lg font-semibold tracking-tight text-[#242424]">
            Operations Overview
          </h2>
          <p className="text-xs text-[#737373]">
            Monitor incoming WhatsApp orders, stock health, and scheduled dispatches.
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

      {/* Compact KPI Strip */}
      <div className="grid grid-cols-1 divide-y divide-[#EAEAEA] rounded-lg border border-[#EAEAEA] bg-white sm:grid-cols-2 sm:divide-y-0 sm:divide-x lg:grid-cols-4">
        {KPI_METRICS.map((kpi) => (
          <Link
            key={kpi.label}
            href={kpi.href}
            className="group flex flex-col justify-between p-4 transition-colors hover:bg-[#F8F8F8]"
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-[#737373]">{kpi.label}</span>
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

      {/* Middle Row: Sales Chart + Operational Queues */}
      <div className="grid gap-5 lg:grid-cols-12">
        <div className="lg:col-span-7">
          <OverviewChart />
        </div>

        <div className="space-y-5 lg:col-span-5">
          {/* Pending Approvals */}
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
              <div className="rounded-md border border-dashed border-[#EAEAEA] bg-[#F8F8F8] px-4 py-5 text-center">
                <p className="text-xs font-medium text-[#242424]">
                  No orders awaiting approval
                </p>
                <p className="mt-1 text-[11px] text-[#737373]">
                  WhatsApp and draft orders appear here before stock is deducted.
                </p>
              </div>
            </CardContent>
          </Card>

          {/* Low-Stock Alerts */}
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
            <CardContent className="pt-4">
              <div className="flex items-center justify-between rounded-md border border-[#EAEAEA] bg-[#F8F8F8] px-3.5 py-3">
                <div className="flex items-center gap-2.5">
                  <Boxes className="h-4 w-4 text-[#737373]" />
                  <div>
                    <p className="text-xs font-medium text-[#242424]">
                      {loading
                        ? "Checking backend status..."
                        : error
                          ? "Backend offline"
                          : data?.database === "connected"
                            ? "Catalog connected"
                            : "Database configuration pending"}
                    </p>
                    <p className="text-[11px] text-[#737373]">
                      Open Inventory to view live low-stock SKUs.
                    </p>
                  </div>
                </div>
                <Badge variant={data?.database === "connected" ? "success" : "warning"}>
                  {data?.database === "connected" ? "Live" : "DB Pending"}
                </Badge>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Bottom Row: Recent Orders Table + Upcoming Deliveries */}
      <div className="grid gap-5 lg:grid-cols-12">
        <Card className="lg:col-span-8">
          <CardHeader className="flex flex-row items-center justify-between border-b border-[#EAEAEA] pb-3.5">
            <div>
              <CardTitle>Recent Orders</CardTitle>
              <CardDescription>
                Latest wholesale orders across WhatsApp and dashboard intake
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
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center">
                    <p className="text-xs font-medium text-[#242424]">
                      No orders recorded yet
                    </p>
                    <p className="mt-1 text-[11px] text-[#737373]">
                      Configure Supabase PostgreSQL and create orders in upcoming milestones.
                    </p>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </Card>

        <Card className="lg:col-span-4">
          <CardHeader className="flex flex-row items-center justify-between border-b border-[#EAEAEA] pb-3.5">
            <div className="flex items-center gap-2">
              <Truck className="h-4 w-4 text-[#737373]" />
              <CardTitle>Upcoming Deliveries</CardTitle>
            </div>
            <Badge variant="neutral">0 scheduled</Badge>
          </CardHeader>
          <CardContent className="pt-4">
            <div className="rounded-md border border-dashed border-[#EAEAEA] bg-[#F8F8F8] px-4 py-8 text-center">
              <p className="text-xs font-medium text-[#242424]">
                No deliveries scheduled
              </p>
              <p className="mt-1 text-[11px] text-[#737373]">
                Approved orders with assigned delivery dates will appear here.
              </p>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
