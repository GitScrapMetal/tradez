/**
 * TypeScript interfaces matching backend Pydantic schemas.
 */

export interface Setup {
  ticker: string;
  strategy: string;
  grade: string;
  composite_score: number;
  entry: number;
  stop: number;
  target: number;
  risk_reward: number;
  risk_pct?: number;
  rs_rating: number;
  momentum_score: number;
  base_tightness: number;
  float_turnover: number;
  est_hold_days: number;
  rationale: string;
}

export interface ScanPresetConfig {
  name: string;
  strategies: Record<string, boolean>;
  filters: {
    min_risk_reward?: number;
    min_rs_rating?: number;
    grades?: string[];
    max_risk_per_trade?: number;
    max_results?: number;
  };
}

export interface ScanRunResponse {
  setups: Setup[];
  top_picks: Setup[];
  scan_stats: { scanned: number; found: number; elapsed_seconds: number };
  market_context: {
    regime: string;
    spy_vs_50ma: number;
    vix: number;
    breadth: number;
    risk_multiplier: number;
  };
}

export interface MarketContext {
  regime: string;
  spy_vs_50ma: number;
  vix: number;
  breadth: number;
  risk_multiplier: number;
  tradeable?: boolean;
  data_date?: string;
}

export interface Trade {
  id: string;
  ticker: string;
  entry_price: number;
  position_size: number;
  shares: number;
  entry_date: string;
  strategy: string;
  notes?: string;
  status: string;
  stop_price?: number;
  target_price?: number;
  exit_price?: number;
  exit_value?: number;
  exit_date?: string;
  pnl_dollar?: number;
  pnl_percent?: number;
  taxes?: number;
  tax_status?: string;
  grade?: string;
  sector?: string;
  market_mode?: string;
}

export interface TrailingStop {
  trade_id: string;
  ticker: string;
  entry: number;
  current_price: number;
  original_stop: number;
  trailing_stop: number;
  r_multiple: number;
  action: string;  // "hold" | "breakeven" | "trail_1r" | "trail_2r"
  gain_pct: number;
}

export interface JournalSummary {
  total_realized_pnl: number;
  total_unrealized_pnl: number;
  total_taxes_owed: number;
}

export interface JournalTradesResponse {
  open_trades: Trade[];
  closed_trades: Trade[];
  summary: JournalSummary;
}

export interface PositionSizeResponse {
  dollar_risk: number;
  risk_per_share: number;
  shares: number;
  position_size: number;
  pct_of_account: number;
  adjusted_position_size: number;
  mode_multiplier: number;
  profit_targets: Record<string, number>;
  warnings: string[];
}

export interface PerformanceResponse {
  win_rate: number;
  avg_win: number;
  avg_loss: number;
  profit_factor: number;
  total_realized_pnl: number;
  by_strategy: Record<string, { win_rate: number; avg_pnl: number; count?: number }>;
  by_market_mode: Record<string, { win_rate: number; avg_pnl: number; count?: number }>;
  by_grade?: Record<string, { win_rate: number; avg_pnl: number; count?: number }>;
  by_sector?: Record<string, { win_rate: number; avg_pnl: number; count?: number }>;
  cumulative_pnl_series: Array<{ date: string; ticker: string; pnl: number; running_total: number }>;
}

export interface SignalLogRow {
  id: string;
  scan_run_id: string;
  ticker: string;
  strategy: string | null;
  grade: string | null;
  composite_score: number | null;
  entry: number | null;
  stop: number | null;
  target: number | null;
  risk_reward: number | null;
  rs_percentile: number | null;
  sector: string | null;
  vix_regime: string | null;
  earnings_days: number | null;
  gap_risk_score: number | null;
  critic_score: number | null;
  critic_verdict: "go" | "suppress" | "fallback_threshold" | null;
  critic_reasoning: string | null;
  critic_flags: string | null;  // JSON array string
  alerted: number;
  outcome: "win" | "loss" | "expired" | null;
  outcome_pct: number | null;
  outcome_days: number | null;
  run_at: string;
  regime: string | null;
  mode: string | null;
}

export interface ScanRun {
  id: string;
  run_at: string;
  label: string;
  regime: string | null;
  mode: string | null;
  vix: number | null;
  spy_vs_50ma: number | null;
  breadth: number | null;
  universe: string | null;
  candidates_n: number;
  alerted_n: number;
  suppressed_n: number;
  elapsed_s: number | null;
}

export interface PerformanceSummary {
  id: string;
  generated_at: string;
  period_days: number;
  summary_text: string;
  stats_json: string | null;
}

export interface IntelStats {
  scans_today: number;
  alerts_today: number;
  suppressed_today: number;
  win_rate_7d: number | null;
  regime: string;
  mode: string;
  vix: number | null;
}
