import { Badge } from "../shared/Badge";
import { Calculator, BookPlus, LineChart } from "lucide-react";
import type { Setup } from "../../types";

const STRATEGY_LABELS: Record<string, string> = {
  Pullback: "Pullback to Support",
  Breakout: "Breakout Above Resistance",
  Reversal: "Reversal Off Bottom",
  "Failed Breakout": "Failed Breakout Recovery",
  "Failed Breakout Recovery": "Failed Breakout Recovery",
};

function buildExplanation(s: Setup): string {
  const grade = s.grade;
  const strategy = s.strategy;
  const rs = s.rs_rating;
  const rr = s.risk_reward;
  const riskPct = s.risk_pct ?? 5;
  const momentum = s.momentum_score ?? 50;
  const tone = grade === "A" ? "confident" : grade === "B" ? "measured" : "speculative";

  if (strategy.toLowerCase().includes("pullback")) {
    if (tone === "confident")
      return `Strong relative strength (RS ${rs}) with a clean pullback to support. Favorable ${rr}:1 reward-to-risk on a ${momentum > 50 ? "steady" : "consolidating"} momentum profile.`;
    if (tone === "measured")
      return `Solid RS ${rs} pullback setup. ${rr}:1 R/R with room to add on confirmation.`;
    return `Pullback candidate with ${rr}:1 R/R. Monitor for support hold.`;
  }
  if (strategy.toLowerCase().includes("breakout")) {
    if (tone === "confident")
      return `Breaking above resistance with RS ${rs}. ${rr}:1 R/R with ${riskPct < 5 ? "tight" : "moderate"} risk.`;
    if (tone === "measured")
      return `Breakout setup with RS ${rs}. ${rr}:1 R/R — volume confirmation key.`;
    return `Breakout attempt with ${rr}:1 upside. Higher failure rate in choppy markets.`;
  }
  if (strategy.toLowerCase().includes("reversal")) {
    return `Oversold bounce candidate with ${rr}:1 upside potential. Use smaller size — reversals have lower win rate.`;
  }
  if (strategy.toLowerCase().includes("failed")) {
    return `Recovery play after failed breakout attempt. ${rr}:1 R/R targeting the prior high. Weak hands already shaken out.`;
  }
  return `Strong setup with ${rr}:1 R/R and RS ${rs}.`;
}

interface TopPicksProps {
  picks: Setup[];
  onSizeThis?: (entry: number, stop: number) => void;
  onAddToJournal?: (setup: Setup) => void;
  onChart?: (setup: Setup) => void;
}

export function TopPicks({ picks, onSizeThis, onAddToJournal, onChart }: TopPicksProps) {
  if (!picks.length) return null;

  const sorted = [...picks].sort((a, b) => b.composite_score - a.composite_score).slice(0, 3);

  return (
    <div className="space-y-4 rounded-lg border border-slate-700 bg-slate-800/30 p-4">
      <h3 className="text-lg font-semibold text-slate-200">🎯 Top Picks</h3>
      <div className="grid gap-4 md:grid-cols-3">
        {sorted.map((s) => (
          <div
            key={s.ticker + s.strategy}
            className="rounded-lg border border-slate-600 bg-slate-800 p-4"
          >
            <div className="flex items-center justify-between">
              <span className="text-xl font-bold text-white">{s.ticker}</span>
              <div className="flex items-center gap-2">
                <span
                  className={`font-bold ${
                    (s.composite_score <= 1 ? s.composite_score * 100 : s.composite_score) >= 80
                      ? "text-green-400"
                      : (s.composite_score <= 1 ? s.composite_score * 100 : s.composite_score) >= 60
                        ? "text-yellow-400"
                        : "text-gray-400"
                  }`}
                >
                  {(s.composite_score <= 1 ? s.composite_score * 100 : s.composite_score).toFixed(1)}
                </span>
                <Badge variant={s.grade === "A" ? "success" : s.grade === "B" ? "default" : "warning"}>
                  {s.grade}
                </Badge>
              </div>
            </div>
            <p className="mt-1 text-sm text-slate-400">
              {STRATEGY_LABELS[s.strategy] || s.strategy}
            </p>
            <div className="mt-3 grid grid-cols-2 gap-2 text-sm">
              <span className="text-slate-400">Entry</span>
              <span className="text-right font-medium">${s.entry.toFixed(2)}</span>
              <span className="text-slate-400">Stop</span>
              <span className="text-right font-medium">${s.stop.toFixed(2)}</span>
              <span className="text-slate-400">Target</span>
              <span className="text-right font-medium">${s.target.toFixed(2)}</span>
              <span className="text-slate-400">R/R</span>
              <span className="text-right font-medium">{s.risk_reward.toFixed(1)}:1</span>
            </div>
            <p className="mt-3 text-sm leading-relaxed text-slate-300">
              {buildExplanation(s)}
            </p>
            <div className="mt-3 flex flex-wrap gap-2">
              {onChart && (
                <button
                  type="button"
                  onClick={() => onChart(s)}
                  className="flex items-center justify-center gap-2 rounded border border-slate-600 px-3 py-2 text-sm text-slate-400 hover:bg-slate-700 hover:text-slate-200"
                  title="View chart"
                >
                  <LineChart className="h-4 w-4" />
                  Chart
                </button>
              )}
              {onSizeThis && (
                <button
                  type="button"
                  onClick={() => onSizeThis(s.entry, s.stop)}
                  className="flex items-center justify-center gap-2 rounded border border-slate-600 px-3 py-2 text-sm text-slate-400 hover:bg-slate-700 hover:text-slate-200"
                >
                  <Calculator className="h-4 w-4" />
                  Size
                </button>
              )}
              {onAddToJournal && (
                <button
                  type="button"
                  onClick={() => onAddToJournal(s)}
                  className="flex items-center justify-center gap-2 rounded border border-slate-600 px-3 py-2 text-sm text-slate-400 hover:bg-slate-700 hover:text-slate-200"
                >
                  <BookPlus className="h-4 w-4" />
                  Add to Journal
                </button>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
