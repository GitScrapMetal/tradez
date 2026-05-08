import { useState, useCallback } from "react";
import { Link } from "react-router-dom";
import { useJournal } from "../hooks/useJournal";
import { usePortfolioValue } from "../hooks/usePortfolioValue";
import { OpenTradesWithPrices } from "../components/Journal/OpenTradesWithPrices";
import { CloseTradeModal } from "../components/Journal/CloseTradeModal";
import { ChartModal } from "../components/Charts/ChartModal";
import { MetricCard } from "../components/shared/MetricCard";
import { WisdomNugget } from "../components/shared/WisdomNugget";
import { LoadingSpinner } from "../components/shared/LoadingSpinner";
import { useToast } from "../components/shared/Toast";
import type { Trade } from "../types";

export function JournalPage() {
  const toast = useToast();
  const [portfolioTotal] = usePortfolioValue();
  const { trades, isLoading, error, deleteTrade, closeTrade } = useJournal();
  const [closeTradeTarget, setCloseTradeTarget] = useState<Trade | null>(null);
  const [chartTrade, setChartTrade] = useState<Trade | null>(null);

  const handleCloseConfirm = useCallback(
    async (exit_price: number, exit_value: number, exit_date: string) => {
      if (!closeTradeTarget) return;
      await closeTrade(closeTradeTarget.id, exit_price, exit_value, exit_date);
      const pnl = exit_value - closeTradeTarget.position_size;
      toast(
        `Trade closed — P&L: ${pnl >= 0 ? "+" : ""}$${pnl.toFixed(2)}`,
        pnl >= 0 ? "success" : "info"
      );
      setCloseTradeTarget(null);
    },
    [closeTradeTarget, closeTrade, toast]
  );

  if (isLoading) return <LoadingSpinner size="lg" />;
  if (error || !trades)
    return (
      <p className="p-6 text-amber-600">
        Failed to load trades. Is the backend running on port 8000?
      </p>
    );

  const { open_trades, closed_trades, summary } = trades;
  const allocatedTotal = open_trades.reduce(
    (sum, t) => sum + Number(t.position_size || 0),
    0
  );
  const cash = portfolioTotal > 0 ? Math.max(0, portfolioTotal - allocatedTotal) : 0;

  return (
    <div className="space-y-8 p-6">
      <h1 className="text-2xl font-bold text-slate-200">Trading Journal</h1>
      <WisdomNugget context="journal" />
      <div className="grid gap-4 md:grid-cols-4">
        {portfolioTotal > 0 && (
          <Link to="/portfolio" className="rounded-lg border border-slate-700 bg-slate-800 p-4 hover:border-slate-600">
            <p className="text-sm font-medium text-slate-500">Portfolio Total</p>
            <p className="mt-1 text-2xl font-semibold text-slate-200">
              ${portfolioTotal.toLocaleString()}
            </p>
            <p className="mt-0.5 text-xs text-slate-500">
              Allocated: ${allocatedTotal.toLocaleString()} | Cash: ${cash.toLocaleString()}
            </p>
          </Link>
        )}
        <MetricCard
          label="Realized P&L"
          value={`$${summary.total_realized_pnl.toFixed(2)}`}
        />
        <MetricCard
          label="Estimated Taxes"
          value={`$${summary.total_taxes_owed.toFixed(2)}`}
        />
        <MetricCard
          label="Net (after tax)"
          value={`$${(summary.total_realized_pnl - summary.total_taxes_owed).toFixed(2)}`}
        />
      </div>
      <OpenTradesWithPrices
        trades={open_trades}
        onClose={setCloseTradeTarget}
        onDelete={deleteTrade}
        onChart={setChartTrade}
      />
      <ClosedTradesSection trades={closed_trades} summary={summary} onDelete={deleteTrade} />
      <CloseTradeModal
        trade={closeTradeTarget}
        onClose={() => setCloseTradeTarget(null)}
        onConfirm={handleCloseConfirm}
      />
      {chartTrade && (
        <ChartModal
          ticker={chartTrade.ticker}
          entryDate={chartTrade.entry_date}
          entryPrice={Number(chartTrade.entry_price)}
          stopPrice={chartTrade.stop_price ? Number(chartTrade.stop_price) : undefined}
          targetPrice={chartTrade.target_price ? Number(chartTrade.target_price) : undefined}
          onClose={() => setChartTrade(null)}
        />
      )}
    </div>
  );
}

function ClosedTradesSection({
  trades,
  summary,
  onDelete,
}: {
  trades: Trade[];
  summary: { total_realized_pnl: number; total_taxes_owed: number };
  onDelete: (id: string) => void;
}) {
  if (!trades.length)
    return (
      <div className="rounded-lg border border-slate-700 bg-slate-800/50 p-6 text-center text-slate-500">
        Close some trades to see performance analytics.
      </div>
    );

  return (
    <div className="space-y-4">
      <h3 className="text-lg font-semibold text-slate-200">Closed Trades</h3>
      <div className="overflow-x-auto rounded-lg border border-slate-700">
        <table className="min-w-full divide-y divide-slate-700">
          <thead className="bg-slate-800">
            <tr>
              <th className="px-4 py-2 text-left text-xs font-medium text-slate-400">Ticker</th>
              <th className="px-4 py-2 text-left text-xs font-medium text-slate-400">Strategy</th>
              <th className="px-4 py-2 text-right text-xs font-medium text-slate-400">Entry</th>
              <th className="px-4 py-2 text-right text-xs font-medium text-slate-400">Stop</th>
              <th className="px-4 py-2 text-right text-xs font-medium text-slate-400">Target</th>
              <th className="px-4 py-2 text-right text-xs font-medium text-slate-400">Exit</th>
              <th className="px-4 py-2 text-right text-xs font-medium text-slate-400">P&L ($)</th>
              <th className="px-4 py-2 text-right text-xs font-medium text-slate-400">P&L %</th>
              <th className="px-4 py-2 text-right text-xs font-medium text-slate-400">Hold Days</th>
              <th className="px-4 py-2 text-left text-xs font-medium text-slate-400">Date Closed</th>
              <th className="px-4 py-2 text-right text-xs font-medium text-slate-400">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-700">
            {trades.slice(0, 20).map((t) => {
              const pnl = t.pnl_dollar ?? 0;
              const holdDays = t.entry_date && t.exit_date
                ? Math.round(
                    (new Date(t.exit_date).getTime() - new Date(t.entry_date).getTime()) /
                      (1000 * 60 * 60 * 24)
                  )
                : null;
              return (
                <tr
                  key={t.id}
                  className={`${
                    pnl >= 0 ? "bg-slate-800/30" : "bg-slate-800/50"
                  } hover:bg-slate-800`}
                >
                  <td className="px-4 py-2 font-medium text-white">{t.ticker}</td>
                  <td className="px-4 py-2 text-slate-400">{t.strategy || "—"}</td>
                  <td className="px-4 py-2 text-right text-slate-300">
                    ${Number(t.entry_price).toFixed(2)}
                  </td>
                  <td className="px-4 py-2 text-right">
                    {t.stop_price != null ? (
                      <span className="text-red-400">${Number(t.stop_price).toFixed(2)}</span>
                    ) : (
                      <span className="text-slate-500">—</span>
                    )}
                  </td>
                  <td className="px-4 py-2 text-right">
                    {t.target_price != null ? (
                      <span className="text-green-400">${Number(t.target_price).toFixed(2)}</span>
                    ) : (
                      <span className="text-slate-500">—</span>
                    )}
                  </td>
                  <td className="px-4 py-2 text-right text-slate-300">
                    ${t.exit_price != null ? Number(t.exit_price).toFixed(2) : "—"}
                  </td>
                  <td className={`px-4 py-2 text-right font-medium ${pnl >= 0 ? "text-green-400" : "text-red-400"}`}>
                    {pnl >= 0 ? "+" : ""}${pnl.toFixed(2)}
                  </td>
                  <td className={`px-4 py-2 text-right ${pnl >= 0 ? "text-green-400" : "text-red-400"}`}>
                    {t.pnl_percent != null ? `${t.pnl_percent >= 0 ? "+" : ""}${t.pnl_percent.toFixed(1)}%` : "—"}
                  </td>
                  <td className="px-4 py-2 text-right text-slate-400">{holdDays ?? "—"}</td>
                  <td className="px-4 py-2 text-slate-400">{t.exit_date ?? "—"}</td>
                  <td className="px-4 py-2 text-right">
                    <button
                      onClick={() => onDelete(t.id)}
                      className="rounded bg-red-600/80 px-2 py-1 text-xs text-white hover:bg-red-600"
                    >
                      Delete
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <div className="rounded-lg border border-slate-700 bg-slate-800/50 p-4">
        <p className="text-sm text-slate-400">
          Total realized P&L:{" "}
          <span className={summary.total_realized_pnl >= 0 ? "text-green-400" : "text-red-400"}>
            ${summary.total_realized_pnl.toFixed(2)}
          </span>
        </p>
        <p className="text-sm text-slate-400">
          Estimated taxes (25% short-term / 15% long-term): ${summary.total_taxes_owed.toFixed(2)}
        </p>
        <p className="mt-1 font-medium text-slate-200">
          Net after estimated taxes:{" "}
          <span
            className={
              summary.total_realized_pnl - summary.total_taxes_owed >= 0
                ? "text-green-400"
                : "text-red-400"
            }
          >
            ${(summary.total_realized_pnl - summary.total_taxes_owed).toFixed(2)}
          </span>
        </p>
      </div>
    </div>
  );
}
