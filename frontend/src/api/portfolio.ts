import { api } from "./client";
import type { PositionSizeResponse, PerformanceResponse } from "../types";

export interface PositionSizeParams {
  account_size: number;
  risk_pct?: number;
  entry_price: number;
  stop_price: number;
  market_mode?: string;
}

export async function computePositionSize(params: PositionSizeParams): Promise<PositionSizeResponse> {
  const { data } = await api.post<PositionSizeResponse>("/api/portfolio/position-size", params);
  return data;
}

export async function getPerformance(): Promise<PerformanceResponse> {
  const { data } = await api.get<PerformanceResponse>("/api/portfolio/performance");
  return data;
}

export interface StrategyCalibrationEntry {
  multiplier: number;
  win_rate: number | null;
  sample_size: number;
  active: boolean;
}

export async function getStrategyCalibration(): Promise<{
  calibration: Record<string, StrategyCalibrationEntry>;
}> {
  const { data } = await api.get<{ calibration: Record<string, StrategyCalibrationEntry> }>(
    "/api/portfolio/strategy-calibration"
  );
  return data;
}

export interface OhlcPoint {
  date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export async function getChartOhlc(
  ticker: string,
  options?: { entryDate?: string; days?: number }
): Promise<{ ticker: string; ohlc: OhlcPoint[] }> {
  const params: Record<string, string | number> = {};
  if (options?.entryDate) params.entry_date = options.entryDate;
  if (options?.days) params.days = options.days;
  const { data } = await api.get<{ ticker: string; ohlc: OhlcPoint[] }>(
    `/api/portfolio/charts/${ticker}`,
    { params }
  );
  return data;
}
