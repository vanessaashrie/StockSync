"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import type { SalesAnalytics, SalesGranularity } from "@/types/analytics";

interface SalesChartsProps {
  sales: SalesAnalytics | null;
  granularity: SalesGranularity;
  onGranularityChange: (g: SalesGranularity) => void;
}

const CURRENCY_FORMATTER = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  maximumFractionDigits: 0,
});

export function SalesCharts({
  sales,
  granularity,
  onGranularityChange,
}: SalesChartsProps) {
  const chartData = (sales?.series ?? []).map((pt) => ({
    label: pt.label,
    revenue: Number(pt.revenue),
    order_count: pt.order_count,
  }));

  return (
    <div className="grid gap-5 lg:grid-cols-12">
      {/* Revenue Line Chart */}
      <Card className="lg:col-span-7">
        <CardHeader className="flex flex-col gap-3 border-b border-[#EAEAEA] pb-3.5 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <CardTitle>Confirmed Sales Revenue</CardTitle>
            <CardDescription>
              Excludes pending, rejected, and cancelled orders (by order date)
            </CardDescription>
          </div>
          <div className="flex items-center gap-1">
            {(["daily", "weekly", "monthly"] as SalesGranularity[]).map((g) => (
              <Button
                key={g}
                type="button"
                size="sm"
                variant={granularity === g ? "default" : "outline"}
                onClick={() => onGranularityChange(g)}
                className="capitalize"
              >
                {g}
              </Button>
            ))}
          </div>
        </CardHeader>
        <CardContent className="pt-4">
          {chartData.length === 0 ? (
            <div className="flex h-60 items-center justify-center rounded-md border border-dashed border-[#EAEAEA] bg-[#F8F8F8] text-xs text-[#737373]">
              No confirmed orders in this date range.
            </div>
          ) : (
            <div className="h-60 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart
                  data={chartData}
                  margin={{ top: 8, right: 12, left: 0, bottom: 0 }}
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
                    tickFormatter={(v) => `₹${v}`}
                  />
                  <Tooltip
                    formatter={(value) => [
                      CURRENCY_FORMATTER.format(Number(value ?? 0)),
                      "Revenue",
                    ]}
                    contentStyle={{
                      backgroundColor: "#FFFFFF",
                      borderColor: "#EAEAEA",
                      borderRadius: "6px",
                      fontSize: "12px",
                    }}
                  />
                  <Line
                    type="monotone"
                    dataKey="revenue"
                    stroke="#AA0003"
                    strokeWidth={2}
                    dot={{ r: 3, fill: "#AA0003" }}
                    activeDot={{ r: 5 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Order Volume Bar Chart */}
      <Card className="lg:col-span-5">
        <CardHeader className="flex flex-row items-center justify-between border-b border-[#EAEAEA] pb-3.5">
          <div>
            <CardTitle>Confirmed Order Volume</CardTitle>
            <CardDescription>Orders per {granularity} bucket</CardDescription>
          </div>
          <Badge variant="neutral">{sales?.total_orders ?? 0} total</Badge>
        </CardHeader>
        <CardContent className="pt-4">
          {chartData.length === 0 ? (
            <div className="flex h-60 items-center justify-center rounded-md border border-dashed border-[#EAEAEA] bg-[#F8F8F8] text-xs text-[#737373]">
              No order volume in this date range.
            </div>
          ) : (
            <div className="h-60 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={chartData}
                  margin={{ top: 8, right: 8, left: -18, bottom: 0 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#EAEAEA" vertical={false} />
                  <XAxis
                    dataKey="label"
                    tick={{ fill: "#737373", fontSize: 11 }}
                    axisLine={{ stroke: "#EAEAEA" }}
                    tickLine={false}
                  />
                  <YAxis
                    allowDecimals={false}
                    tick={{ fill: "#737373", fontSize: 11 }}
                    axisLine={false}
                    tickLine={false}
                  />
                  <Tooltip
                    cursor={{ fill: "#F8F8F8" }}
                    contentStyle={{
                      backgroundColor: "#FFFFFF",
                      borderColor: "#EAEAEA",
                      borderRadius: "6px",
                      fontSize: "12px",
                    }}
                  />
                  <Bar
                    dataKey="order_count"
                    name="Confirmed Orders"
                    fill="#FF6B6B"
                    radius={[4, 4, 0, 0]}
                    barSize={22}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
