import { api } from "./client";
import type { JournalTradesResponse, Trade, TrailingStop } from "../types";

export async function fetchTrailingStops(): Promise<TrailingStop[]> {
  const { data } = await api.get<{ trailing_stops: TrailingStop[] }>(
    "/api/journal/trailing-stops"
  );
  return data.trailing_stops || [];
}

export async function fetchCurrentPrices(
  tickers: string[]
): Promise<Record<string, number | null>> {
  const { data } = await api.post<{ prices: Record<string, number | null> }>(
    "/api/journal/prices",
    { tickers }
  );
  return data.prices;
}

export async function getTrades(): Promise<JournalTradesResponse> {
  const { data } = await api.get<JournalTradesResponse>("/api/journal/trades");
  return data;
}

export interface AddTradeParams {
  ticker: string;
  entry_price: number;
  position_size: number;
  entry_date: string;
  strategy?: string;
  market_mode?: string;
  grade?: string;
  sector?: string;
  notes?: string;
  stop_price?: number;
  target_price?: number;
}

export async function addTrade(params: AddTradeParams): Promise<Trade> {
  const { data } = await api.post<Trade>("/api/journal/trades", params);
  return data;
}

export async function closeTrade(
  tradeId: string,
  exit_price: number,
  exit_value: number,
  exit_date: string
): Promise<Trade> {
  const { data } = await api.patch<Trade>(`/api/journal/trades/${tradeId}/close`, {
    exit_price,
    exit_value,
    exit_date,
  });
  return data;
}

export async function deleteTrade(tradeId: string): Promise<void> {
  await api.delete(`/api/journal/trades/${tradeId}`);
}

export async function getNotes(tradeId: string): Promise<{ notes: Array<{ id: number; timestamp: string; note: string }> }> {
  const { data } = await api.get(`/api/journal/trades/${tradeId}/notes`);
  return data;
}

export async function addNote(tradeId: string, note: string) {
  const { data } = await api.post(`/api/journal/trades/${tradeId}/notes`, { note });
  return data;
}

export async function deleteNote(noteId: number): Promise<void> {
  await api.delete(`/api/journal/notes/${noteId}`);
}
