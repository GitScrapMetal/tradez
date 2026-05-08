import { useQuery } from "@tanstack/react-query";
import { getSignals, getIntelStats, getSummary } from "../api/intelligence";

const FIVE_MINUTES = 5 * 60 * 1000;
const ONE_MINUTE = 60 * 1000;

export function useIntelStats() {
  return useQuery({
    queryKey: ["intel-stats"],
    queryFn: getIntelStats,
    refetchInterval: FIVE_MINUTES,
    retry: false,
  });
}

export function useSignals(params?: {
  limit?: number;
  verdict?: "go" | "suppress" | "all";
  since?: string;
}) {
  return useQuery({
    queryKey: ["intel-signals", params],
    queryFn: () => getSignals(params),
    refetchInterval: ONE_MINUTE,
    retry: false,
  });
}

export function useIntelSummary() {
  return useQuery({
    queryKey: ["intel-summary"],
    queryFn: getSummary,
    retry: false,
  });
}
