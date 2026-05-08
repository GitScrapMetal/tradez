import { useState, useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { Calculator, Link2 } from "lucide-react";
import { Link } from "react-router-dom";
import { usePortfolioValue } from "../../hooks/usePortfolioValue";
import { getTrades } from "../../api/journal";

const STORAGE_RISK = "swingscanner_risk_pct";

interface PositionCalculatorProps {
  prefilledEntry?: number;
  prefilledStop?: number;
  onPrefillClear?: () => void;
}

export function PositionCalculator({
  prefilledEntry,
  prefilledStop,
  onPrefillClear,
}: PositionCalculatorProps) {
  const [portfolioTotal, setPortfolioTotal] = usePortfolioValue();
  const { data: tradesData } = useQuery({
    queryKey: ["journal-trades"],
    queryFn: getTrades,
    retry: false,
  });
  const allocatedTotal = (tradesData?.open_trades ?? []).reduce(
    (sum, t) => sum + Number(t.position_size || 0),
    0
  );
  const cash = portfolioTotal > 0 ? Math.max(0, portfolioTotal - allocatedTotal) : 0;

  const [riskPct, setRiskPct] = useState(() => {
    try {
      const v = localStorage.getItem(STORAGE_RISK);
      return v ? parseFloat(v) : 2;
    } catch {
      return 2;
    }
  });
  const [entryPrice, setEntryPrice] = useState(prefilledEntry ?? 0);
  const [stopPrice, setStopPrice] = useState(prefilledStop ?? 0);

  useEffect(() => {
    if (prefilledEntry != null) setEntryPrice(prefilledEntry);
    if (prefilledStop != null) setStopPrice(prefilledStop);
  }, [prefilledEntry, prefilledStop]);

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_RISK, String(riskPct));
    } catch {
      /* ignore */
    }
  }, [riskPct]);

  const riskPerShare = entryPrice > 0 && stopPrice > 0 ? entryPrice - stopPrice : 0;
  const dollarRisk =
    portfolioTotal > 0 && riskPct > 0 ? portfolioTotal * (riskPct / 100) : 0;
  const shares =
    riskPerShare > 0 && dollarRisk > 0 ? Math.floor(dollarRisk / riskPerShare) : 0;
  const positionSize = shares > 0 && entryPrice > 0 ? shares * entryPrice : 0;
  const pctOfAccount =
    portfolioTotal > 0 && positionSize > 0
      ? (positionSize / portfolioTotal) * 100
      : 0;

  const hasPrefill = prefilledEntry != null || prefilledStop != null;

  return (
    <div className="rounded-lg border border-slate-700 bg-slate-800/50 p-4">
      <h3 className="mb-4 flex items-center gap-2 text-lg font-semibold text-slate-200">
        <Calculator className="h-5 w-5" />
        Position Size Calculator
      </h3>
      <div className="mb-3 flex items-center gap-2 text-xs text-slate-500">
        <Link to="/portfolio" className="flex items-center gap-1 text-indigo-400 hover:text-indigo-300">
          <Link2 className="h-3 w-3" />
          Same as Portfolio tab
        </Link>
      </div>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div>
          <label className="block text-xs text-slate-500">Portfolio Total ($)</label>
          <input
            type="number"
            value={portfolioTotal || ""}
            onChange={(e) => setPortfolioTotal(parseFloat(e.target.value) || 0)}
            placeholder="25000"
            className="mt-1 w-full rounded border border-slate-600 bg-slate-700 px-3 py-2 text-slate-200"
          />
          {portfolioTotal > 0 && (
            <p className="mt-1 text-xs text-slate-500">
              Allocated: ${allocatedTotal.toLocaleString()} | Cash: ${cash.toLocaleString()}
            </p>
          )}
        </div>
        <div>
          <label className="block text-xs text-slate-500">Risk Per Trade (%)</label>
          <input
            type="number"
            step={0.5}
            value={riskPct}
            onChange={(e) => setRiskPct(parseFloat(e.target.value) || 2)}
            className="mt-1 w-full rounded border border-slate-600 bg-slate-700 px-3 py-2 text-slate-200"
          />
        </div>
        <div>
          <label className="block text-xs text-slate-500">Entry Price ($)</label>
          <input
            type="number"
            step={0.01}
            value={entryPrice || ""}
            onChange={(e) => setEntryPrice(parseFloat(e.target.value) || 0)}
            placeholder="113.34"
            className="mt-1 w-full rounded border border-slate-600 bg-slate-700 px-3 py-2 text-slate-200"
          />
        </div>
        <div>
          <label className="block text-xs text-slate-500">Stop Price ($)</label>
          <input
            type="number"
            step={0.01}
            value={stopPrice || ""}
            onChange={(e) => setStopPrice(parseFloat(e.target.value) || 0)}
            placeholder="110.74"
            className="mt-1 w-full rounded border border-slate-600 bg-slate-700 px-3 py-2 text-slate-200"
          />
        </div>
      </div>
      {hasPrefill && onPrefillClear && (
        <button
          type="button"
          onClick={onPrefillClear}
          className="mt-2 text-xs text-slate-500 hover:text-slate-400"
        >
          Clear prefill
        </button>
      )}
      {entryPrice > 0 && stopPrice > 0 && entryPrice > stopPrice ? (
        <div className="mt-4 rounded bg-slate-800 p-4">
          <p className="text-sm text-slate-400">
            Risk: ${dollarRisk.toFixed(0)} (${riskPerShare.toFixed(2)}/share) → Buy{" "}
            {shares} shares at ${entryPrice.toFixed(2)}
          </p>
          <p className="mt-1 text-lg font-semibold text-slate-200">
            Position: ${positionSize.toFixed(0)} ({pctOfAccount.toFixed(1)}% of portfolio)
          </p>
          {pctOfAccount > 90 && (
            <p className="mt-2 text-sm text-red-400">
              Warning: Position exceeds 90% of portfolio — consider reducing size.
            </p>
          )}
          {positionSize > cash && cash >= 0 && (
            <p className="mt-2 text-sm text-amber-400">
              Exceeds available cash (${cash.toLocaleString()}). Reduce shares or add funds.
            </p>
          )}
        </div>
      ) : (
        <p className="mt-4 text-sm text-slate-500">
          Enter Entry Price &gt; Stop Price to calculate.
        </p>
      )}
    </div>
  );
}
