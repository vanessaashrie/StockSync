"use client";

import { useCallback, useEffect, useState } from "react";
import { fetchBackendHealth } from "@/lib/api";
import type { HealthStatus } from "@/types/health";

export interface UseBackendHealthState {
  data: HealthStatus | null;
  loading: boolean;
  error: string | null;
  refresh: () => void;
}

export function useBackendHealth(): UseBackendHealthState {
  const [data, setData] = useState<HealthStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [tick, setTick] = useState(0);

  const refresh = useCallback(() => {
    setLoading(true);
    setError(null);
    setTick((prev) => prev + 1);
  }, []);

  useEffect(() => {
    const controller = new AbortController();

    fetchBackendHealth(controller.signal)
      .then((payload) => {
        setData(payload);
        setError(null);
        setLoading(false);
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        setData(null);
        setError(err instanceof Error ? err.message : "Backend unreachable");
        setLoading(false);
      });

    return () => controller.abort();
  }, [tick]);

  return { data, loading, error, refresh };
}
