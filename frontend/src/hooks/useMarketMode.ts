import { useQuery } from "@tanstack/react-query";
import { getMarketContext, getSuggestMode, getModes } from "../api/market";

export function useMarketContext() {
  return useQuery({
    queryKey: ["market-context"],
    queryFn: getMarketContext,
    retry: false,
  });
}

export function useSuggestMode() {
  return useQuery({
    queryKey: ["suggest-mode"],
    queryFn: getSuggestMode,
    retry: false,
  });
}

export function useModes() {
  return useQuery({
    queryKey: ["market-modes"],
    queryFn: getModes,
    retry: false,
  });
}
