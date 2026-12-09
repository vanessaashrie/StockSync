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

const SAMPLE_SALES_SERIES = [
  { day: "Mon", orders: 14, approved: 12 },
  { day: "Tue", orders: 19, approved: 16 },
  { day: "Wed", orders: 15, approved: 14 },
  { day: "Thu", orders: 24, approved: 21 },
  { day: "Fri", orders: 28, approved: 24 },
  { day: "Sat", orders: 22, approved: 19 },
];

export function OverviewChart() {
  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between gap-2 border-b border-[#EAEAEA] pb-3.5">
        <div>
          <CardTitle>Sales & Order Velocity</CardTitle>
          <CardDescription>
            Daily WhatsApp intake vs. approved orders
          </CardDescription>
        </div>
        <Badge variant="neutral">Sample Layout</Badge>
      </CardHeader>
      <CardContent className="pt-4">
        <div className="h-60 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={SAMPLE_SALES_SERIES}
              margin={{ top: 4, right: 8, left: -18, bottom: 0 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#EAEAEA" vertical={false} />
              <XAxis
                dataKey="day"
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
                dataKey="orders"
                name="Draft Orders"
                fill="#FF6B6B"
                radius={[4, 4, 0, 0]}
                barSize={18}
              />
              <Bar
                dataKey="approved"
                name="Approved"
                fill="#AA0003"
                radius={[4, 4, 0, 0]}
                barSize={18}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </CardContent>
    </Card>
  );
}
