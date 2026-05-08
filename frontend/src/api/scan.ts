import { api } from "./client";
import type { ScanRunResponse } from "../types";

export interface ScanRunParams {
  universe?: string;
  custom_tickers?: string[];
  strategies?: Record<string, boolean>;
  filters?: Record<string, unknown>;
  market_mode?: string;
  use_market_context?: boolean;
  account_size?: number;
}

export async function runScan(params: ScanRunParams): Promise<ScanRunResponse> {
  const { data } = await api.post<ScanRunResponse>("/api/scan/run", params);
  return data;
}

export async function getUniverse(universeType: string, tickers?: string) {
  const params = tickers ? { tickers } : {};
  const { data } = await api.get<{ tickers: string[]; count: number }>(
    `/api/scan/universe/${universeType}`,
    { params }
  );
  return data;
}
