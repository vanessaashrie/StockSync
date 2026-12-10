"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import type { DeliveryAnalytics, PaymentAnalytics } from "@/types/analytics";

interface PaymentDeliveryPanelsProps {
  payments: PaymentAnalytics | null;
  deliveries: DeliveryAnalytics | null;
}

const CURRENCY_FORMATTER = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  minimumFractionDigits: 2,
});

export function PaymentDeliveryPanels({
  payments,
  deliveries,
}: PaymentDeliveryPanelsProps) {
  const trendData = (payments?.trend ?? []).map((pt) => ({
    label: pt.label,
    amount: Number(pt.amount),
  }));

  return (
    <div className="grid gap-5 lg:grid-cols-12">
      {/* Payment Collection Analytics */}
      <Card className="lg:col-span-7">
        <CardHeader className="flex flex-row items-center justify-between border-b border-[#EAEAEA] pb-3.5">
          <div>
            <CardTitle>Payment Collections</CardTitle>
            <CardDescription>
              Grouped by payment_date across Cash, UPI, and Bank Transfer
            </CardDescription>
          </div>
          <Badge variant="success">
            {CURRENCY_FORMATTER.format(Number(payments?.total_collected ?? 0))}
          </Badge>
        </CardHeader>
        <CardContent className="space-y-4 pt-4">
          <div className="grid grid-cols-3 divide-x divide-[#EAEAEA] rounded-md border border-[#EAEAEA] bg-[#F8F8F8]">
            {(payments?.by_method ?? []).map((m) => (
              <div key={m.method} className="p-3">
                <p className="text-[11px] font-medium text-[#737373]">
                  {m.label} ({m.count})
                </p>
                <p className="mt-1 font-mono text-sm font-semibold text-[#242424]">
                  {CURRENCY_FORMATTER.format(Number(m.amount))}
                </p>
              </div>
            ))}
          </div>

          {trendData.length === 0 ? (
            <div className="flex h-44 items-center justify-center rounded-md border border-dashed border-[#EAEAEA] bg-[#F8F8F8] text-xs text-[#737373]">
              No payment collections recorded in this date range.
            </div>
          ) : (
            <div className="h-44 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={trendData}
                  margin={{ top: 4, right: 8, left: 0, bottom: 0 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#EAEAEA" vertical={false} />
                  <XAxis
                    dataKey="label"
                    tick={{ fill: "#737373", fontSize: 11 }}
                    axisLine={{ stroke: "#EAEAEA" }}
                    tickLine={false}
                  />
                  <YAxis
                    tick={{ fill: "#737373", fontSize: 11 }}
                    axisLine={false}
                    tickLine={false}
                  />
                  <Tooltip
                    formatter={(value) => [
                      CURRENCY_FORMATTER.format(Number(value ?? 0)),
                      "Collected",
                    ]}
                    contentStyle={{
                      backgroundColor: "#FFFFFF",
                      borderColor: "#EAEAEA",
                      borderRadius: "6px",
                      fontSize: "12px",
                    }}
                  />
                  <Bar
                    dataKey="amount"
                    name="Collected"
                    fill="#AA0003"
                    radius={[4, 4, 0, 0]}
                    barSize={20}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Delivery Performance */}
      <Card className="lg:col-span-5">
        <CardHeader className="flex flex-row items-center justify-between border-b border-[#EAEAEA] pb-3.5">
          <div>
            <CardTitle>Delivery Performance</CardTitle>
            <CardDescription>
              By scheduled delivery date (or created date)
            </CardDescription>
          </div>
          <Badge variant="default">
            {deliveries?.success_rate ?? 0}% Success Rate
          </Badge>
        </CardHeader>
        <CardContent className="space-y-4 pt-4">
          <div className="grid grid-cols-3 divide-x divide-[#EAEAEA] rounded-md border border-[#EAEAEA] bg-[#F8F8F8]">
            <div className="p-3">
              <p className="text-[11px] text-[#737373]">Total</p>
              <p className="mt-1 font-mono text-lg font-semibold text-[#242424]">
                {deliveries?.total_deliveries ?? 0}
              </p>
            </div>
            <div className="p-3">
              <p className="text-[11px] text-[#737373]">Delivered</p>
              <p className="mt-1 font-mono text-lg font-semibold text-emerald-700">
                {deliveries?.delivered_count ?? 0}
              </p>
            </div>
            <div className="p-3">
              <p className="text-[11px] text-[#737373]">Failed</p>
              <p className="mt-1 font-mono text-lg font-semibold text-[#FF6B6B]">
                {deliveries?.failed_count ?? 0}
              </p>
            </div>
          </div>

          <div className="divide-y divide-[#EAEAEA] rounded-md border border-[#EAEAEA]">
            {(deliveries?.status_breakdown ?? []).map((row) => (
              <div
                key={row.status}
                className="flex items-center justify-between px-3.5 py-2.5 text-xs"
              >
                <span className="font-medium text-[#242424]">{row.label}</span>
                <span className="font-mono font-semibold text-[#242424]">
                  {row.count}
                </span>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
