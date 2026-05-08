import { api } from "./client";
import type { SignalLogRow, ScanRun, PerformanceSummary, IntelStats } from "../types";

export async function getSignals(params?: {
  limit?: number;
  run_id?: string;
  verdict?: "go" | "suppress" | "all";
  since?: string;
}): Promise<SignalLogRow[]> {
  const { data } = await api.get<SignalLogRow[]>("/api/intelligence/signals", { params });
  return data;
}

export async function getRuns(limit = 20): Promise<ScanRun[]> {
  const { data } = await api.get<ScanRun[]>("/api/intelligence/runs", { params: { limit } });
  return data;
}

export async function getSummary(): Promise<PerformanceSummary | null> {
  const { data } = await api.get<PerformanceSummary | null>("/api/intelligence/summary");
  return data;
}

export async function generateSummary(days = 7): Promise<{ summary_text: string }> {
  const { data } = await api.post<{ summary_text: string }>(
    "/api/intelligence/summary/generate",
    null,
    { params: { days } }
  );
  return data;
}

export async function getIntelStats(): Promise<IntelStats> {
  const { data } = await api.get<IntelStats>("/api/intelligence/stats");
  return data;
}
