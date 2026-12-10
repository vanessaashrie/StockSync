"use client";

import { useCallback, useEffect, useState } from "react";
import { listApprovalQueue } from "@/lib/approval-api";
import { getSalesAnalytics } from "@/lib/analytics-api";
import { listDeliveries } from "@/lib/delivery-api";
import { listProducts } from "@/lib/inventory-api";
import { listOrders } from "@/lib/order-api";
import { OVERVIEW_REFRESH_EVENT } from "@/lib/overview-events";
import type { ApprovalQueueListResponse } from "@/types/approval";
import type { DeliveryListResponse } from "@/types/delivery";
import type { OrderListResponse } from "@/types/order";
import type { ProductListResponse } from "@/types/inventory";
import type { SalesAnalytics } from "@/types/analytics";

export interface OverviewData {
  approvals: ApprovalQueueListResponse;
  products: ProductListResponse;
  deliveries: DeliveryListResponse;
  orders: OrderListResponse;
  sales: SalesAnalytics;
}

function getLocalDateString(): string {
  const today = new Date();
  const month = String(today.getMonth() + 1).padStart(2, "0");
  const day = String(today.getDate()).padStart(2, "0");
  return `${today.getFullYear()}-${month}-${day}`;
}

export function useOverviewData() {
  const [data, setData] = useState<OverviewData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadTick, setReloadTick] = useState(0);

  const refresh = useCallback(() => {
    setLoading(true);
    setError(null);
    setData(null);
    setReloadTick((previous) => previous + 1);
  }, []);

  useEffect(() => {
    const handleRefresh = () => refresh();
    window.addEventListener(OVERVIEW_REFRESH_EVENT, handleRefresh);
    return () => window.removeEventListener(OVERVIEW_REFRESH_EVENT, handleRefresh);
  }, [refresh]);

  useEffect(() => {
    const controller = new AbortController();
    const today = getLocalDateString();

    Promise.all([
      listApprovalQueue(
        { status: "pending_approval", page: 1, page_size: 4 },
        controller.signal
      ),
      listProducts(
        {
          stock_status: "low_stock",
          sort_by: "stock_quantity",
          sort_order: "asc",
          page: 1,
          page_size: 4,
        },
        controller.signal
      ),
      listDeliveries(
        {
          status: "scheduled",
          date_from: today,
          date_to: today,
          sort_by: "scheduled_date",
          sort_order: "asc",
          page: 1,
          page_size: 4,
        },
        controller.signal
      ),
      listOrders(
        { page: 1, page_size: 5, sort_by: "created_at", sort_order: "desc" },
        controller.signal
      ),
      getSalesAnalytics(
        { preset: "7d", granularity: "daily" },
        controller.signal
      ),
    ])
      .then(([approvals, products, deliveries, orders, sales]) => {
        setData({ approvals, products, deliveries, orders, sales });
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        setError(
          err instanceof Error
            ? err.message
            : "An unexpected error occurred while loading overview data."
        );
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });

    return () => controller.abort();
  }, [reloadTick]);

  return { data, loading, error, refresh };
}
