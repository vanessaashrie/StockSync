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
import type { SalesAnalytics } from "@/types/analytics";

interface OverviewChartProps {
  sales: SalesAnalytics;
}

export function OverviewChart({ sales }: OverviewChartProps) {
  const chartData = sales.series.map((point) => ({
    label: point.label,
    order_count: point.order_count,
  }));

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between gap-2 border-b border-[#EAEAEA] pb-3.5">
        <div>
          <CardTitle>Confirmed Order Velocity</CardTitle>
          <CardDescription>Daily confirmed orders · last 7 days</CardDescription>
        </div>
        <Badge variant="neutral">{sales.total_orders} orders</Badge>
      </CardHeader>
      <CardContent className="pt-4">
        {chartData.length === 0 ? (
          <div className="flex h-60 items-center justify-center rounded-md border border-dashed border-[#EAEAEA] bg-[#F8F8F8] text-xs text-[#737373]">
            No confirmed orders in the last 7 days.
          </div>
        ) : (
          <div className="h-60 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={chartData}
                margin={{ top: 4, right: 8, left: -18, bottom: 0 }}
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
                    color: "#242424",
                  }}
                />
                <Bar
                  dataKey="order_count"
                  name="Confirmed Orders"
                  fill="#AA0003"
                  radius={[4, 4, 0, 0]}
                  barSize={22}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
