import { api } from "./client";
import type { MarketContext } from "../types";

export async function getMarketContext(): Promise<MarketContext> {
  const { data } = await api.get<MarketContext>("/api/market/context");
  return data;
}

export async function getSuggestMode(): Promise<{ suggested_mode: string; reason: string }> {
  const { data } = await api.get("/api/market/suggest-mode");
  return data;
}

export async function getModes(): Promise<Record<string, unknown>> {
  const { data } = await api.get("/api/market/modes");
  return data;
}

export interface MarketIndex {
  name: string;
  symbol: string;
  price: number | null;
  change: number | null;
  change_pct: number | null;
}

export async function getMarketIndices(): Promise<{ indices: MarketIndex[] }> {
  const { data } = await api.get<{ indices: MarketIndex[] }>("/api/market/indices");
  return data;
}
