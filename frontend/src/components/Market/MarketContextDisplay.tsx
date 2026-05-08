import { LoadingSpinner } from "../shared/LoadingSpinner";
import type { MarketContext } from "../../types";

const REGIME_SUMMARIES: Record<string, string> = {
  BULL: "Market trending up — favor pullbacks and breakouts at full position size.",
  STRONG_BULL: "Market trending up — favor pullbacks and breakouts at full position size.",
  BEAR: "Market trending down — favor reversals and failed breakouts at reduced size.",
  STRONG_BEAR: "Market trending down — favor reversals and failed breakouts at reduced size.",
  NEUTRAL: "Market mixed — balanced approach with normal position sizing.",
  CHOPPY: "Market choppy — look for tight setups and failed breakouts, reduce size.",
};

function regimeBadgeClass(regime: string): string {
  const r = regime.toUpperCase();
  if (r.includes("BULL")) return "bg-green-500/20 text-green-400 border-green-500/50";
  if (r.includes("BEAR")) return "bg-red-500/20 text-red-400 border-red-500/50";
  if (r.includes("CHOPPY")) return "bg-amber-500/20 text-amber-400 border-amber-500/50";
  return "bg-slate-500/20 text-slate-400 border-slate-500/50";
}

function spyColorClass(val: number): string {
  return val >= 0 ? "text-green-400" : "text-red-400";
}

function vixColorClass(val: number): string {
  if (val < 20) return "text-green-400";
  if (val <= 30) return "text-yellow-400";
  return "text-red-400";
}

function breadthColorClass(val: number): string {
  if (val > 0.6) return "text-green-400";
  if (val < 0.4) return "text-red-400";
  return "text-slate-400";
}

interface MarketContextDisplayProps {
  context: MarketContext | undefined;
  isLoading: boolean;
  error?: Error | null;
  suggestedReason?: string;
}

export function MarketContextDisplay({
  context,
  isLoading,
  error,
  suggestedReason,
}: MarketContextDisplayProps) {
  if (isLoading) return <LoadingSpinner size="lg" />;
  if (error)
    return (
      <p className="rounded border border-amber-500/50 bg-amber-900/30 p-3 text-sm text-amber-200">
        Market data unavailable. Is the backend running on port 8000?
      </p>
    );
  if (!context) return null;

  const regime = context.regime || "UNKNOWN";
  const summary =
    suggestedReason ||
    REGIME_SUMMARIES[regime] ||
    Object.entries(REGIME_SUMMARIES).find(([k]) => regime.includes(k))?.[1] ||
    "Market conditions uncertain — use caution.";

  return (
    <div className="space-y-4 rounded-lg border border-slate-700 bg-slate-800/50 p-4">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-3">
          <span
            className={`rounded-full border px-4 py-1.5 text-lg font-bold ${regimeBadgeClass(regime)}`}
          >
            {regime.replace("STRONG_", "").replace("_", " ")}
          </span>
        </div>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          <div className="rounded bg-slate-800/80 px-3 py-2">
            <p className="text-xs text-slate-400">SPY vs 50MA</p>
            <p className={`text-sm font-semibold ${spyColorClass(context.spy_vs_50ma)}`}>
              {context.spy_vs_50ma >= 0 ? "+" : ""}
              {context.spy_vs_50ma}%
            </p>
          </div>
          <div className="rounded bg-slate-800/80 px-3 py-2">
            <p className="text-xs text-slate-400">VIX</p>
            <p className={`text-sm font-semibold ${vixColorClass(context.vix)}`}>
              {context.vix}
            </p>
          </div>
          <div className="rounded bg-slate-800/80 px-3 py-2">
            <p className="text-xs text-slate-400">Breadth</p>
            <p className={`text-sm font-semibold ${breadthColorClass(context.breadth)}`}>
              {(context.breadth * 100).toFixed(0)}%
            </p>
          </div>
          <div className="rounded bg-slate-800/80 px-3 py-2">
            <p className="text-xs text-slate-400">Risk Mult</p>
            <p className="text-sm font-semibold text-slate-200">
              {context.risk_multiplier}x
            </p>
          </div>
        </div>
      </div>
      <p className="text-sm text-slate-600 dark:text-slate-400">{summary}</p>
    </div>
  );
}
