import { useQuery } from "@tanstack/react-query";
import { getPerformance, getStrategyCalibration } from "../api/portfolio";
import { getTrades } from "../api/journal";
import { MetricCard } from "../components/shared/MetricCard";
import { CumulativePnlChart } from "../components/Charts/CumulativePnlChart";
import { PortfolioAllocation } from "../components/Portfolio/PortfolioAllocation";
import { GrowthProjection } from "../components/Portfolio/GrowthProjection";
import { MarketIndicesDigest } from "../components/Market/MarketIndicesDigest";
import { LoadingSpinner } from "../components/shared/LoadingSpinner";
import { WisdomNugget } from "../components/shared/WisdomNugget";
import type { Trade } from "../types";

export function PortfolioPage() {
  const { data, isLoading } = useQuery({
    queryKey: ["performance"],
    queryFn: getPerformance,
    retry: false,
  });
  const { data: tradesData } = useQuery({
    queryKey: ["journal-trades"],
    queryFn: getTrades,
    retry: false,
  });
  const { data: calibrationData } = useQuery({
    queryKey: ["strategy-calibration"],
    queryFn: getStrategyCalibration,
    retry: false,
  });

  if (isLoading) return <LoadingSpinner size="lg" />;
  if (!data)
    return (
      <p className="p-6 text-amber-600">
        Failed to load performance. Is the backend running on port 8000?
      </p>
    );

  const chartData = data.cumulative_pnl_series.map((d: { date: string; running_total: number }) => ({
    date: d.date,
    running_total: d.running_total,
  }));

  const closedTrades = tradesData?.closed_trades ?? [];
  const openTrades = tradesData?.open_trades ?? [];
  const totalTrades = closedTrades.length;
  const byStrategy = data.by_strategy ?? {};

  return (
    <div className="space-y-8 p-6">
      <h1 className="text-2xl font-bold text-slate-200">Portfolio Performance</h1>
      <WisdomNugget context="portfolio" />
      <MarketIndicesDigest />

      {/* Portfolio Allocation */}
      <PortfolioAllocation openTrades={openTrades} />

      {/* Section 1: Key Metrics Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <MetricCard
          label="Total Realized P&L"
          value={`$${data.total_realized_pnl.toFixed(2)}`}
          subtext={data.total_realized_pnl >= 0 ? "Profitable" : "In drawdown"}
          variant={data.total_realized_pnl >= 0 ? "positive" : "negative"}
        />
        <MetricCard
          label="Win Rate"
          value={`${(data.win_rate * 100).toFixed(0)}%`}
          subtext={`${Math.round(data.win_rate * totalTrades)} of ${totalTrades} wins`}
        />
        <MetricCard
          label="Profit Factor"
          value={data.profit_factor.toFixed(2)}
          subtext={data.profit_factor >= 1.5 ? "Strong" : data.profit_factor >= 1 ? "OK" : "Weak"}
          variant={
            data.profit_factor >= 1.5 ? "positive" : data.profit_factor >= 1 ? "warning" : "negative"
          }
        />
        <MetricCard label="Avg Win" value={`$${data.avg_win.toFixed(2)}`} />
        <MetricCard label="Avg Loss" value={`$${data.avg_loss.toFixed(2)}`} />
      </div>

      {/* Section 2: Cumulative P&L Chart */}
      {chartData.length >= 3 ? (
        <div className="rounded-lg border border-slate-700 bg-slate-800/50 p-4">
          <h3 className="mb-4 text-lg font-semibold text-slate-200">Cumulative P&L</h3>
          <CumulativePnlChart data={chartData} />
        </div>
      ) : (
        <div className="rounded-lg border border-slate-700 bg-slate-800/50 p-6 text-center text-slate-500">
          Close at least 3 trades to see cumulative P&L chart.
        </div>
      )}

      {/* Growth Projection */}
      <GrowthProjection
        cumulativePnlSeries={chartData}
        totalRealizedPnl={data.total_realized_pnl}
      />

      {/* Personal Calibration */}
      {calibrationData && Object.keys(calibrationData.calibration).length > 0 && (
        <div className="rounded-lg border border-slate-700 bg-slate-800/50 p-4">
          <h3 className="mb-4 text-lg font-semibold text-slate-200">Personal Calibration</h3>
          <p className="mb-3 text-sm text-slate-400">
            Scanner adjusts scores based on your historical win rate per strategy.
          </p>
          <div className="space-y-2 text-sm">
            {Object.entries(calibrationData.calibration).map(([strategy, entry]) => (
              <div key={strategy} className="flex items-center justify-between rounded bg-slate-700/30 px-3 py-2">
                <span className="font-medium text-slate-200">{strategy || "Other"}</span>
                {entry.active ? (
                  <span className="text-slate-300">
                    {Math.round((entry.win_rate ?? 0) * 100)}% win rate → {entry.multiplier}x
                  </span>
                ) : (
                  <span className="text-slate-500">
                    {entry.sample_size} trades (need 5 to calibrate)
                  </span>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Section 3: Performance by Strategy */}
      {Object.keys(byStrategy).length > 0 && (
        <div className="rounded-lg border border-slate-700 bg-slate-800/50 p-4">
          <h3 className="mb-4 text-lg font-semibold text-slate-200">Performance by Strategy</h3>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-700">
              <thead className="bg-slate-800">
                <tr>
                  <th className="px-4 py-2 text-left text-xs font-medium text-slate-400">Strategy</th>
                  <th className="px-4 py-2 text-right text-xs font-medium text-slate-400">Trades</th>
                  <th className="px-4 py-2 text-right text-xs font-medium text-slate-400">Win Rate</th>
                  <th className="px-4 py-2 text-right text-xs font-medium text-slate-400">Avg P&L</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-700">
                {Object.entries(byStrategy).map(([strategy, stats]) => (
                  <tr key={strategy} className="bg-slate-800/30">
                    <td className="px-4 py-2 font-medium text-slate-200">{strategy || "Other"}</td>
                    <td className="px-4 py-2 text-right text-slate-300">
                      {(stats as { count?: number }).count ?? 0}
                    </td>
                    <td className="px-4 py-2 text-right text-slate-300">
                      {(((stats as { win_rate?: number }).win_rate ?? 0) * 100).toFixed(0)}%
                    </td>
                    <td
                      className={`px-4 py-2 text-right font-medium ${
                        ((stats as { avg_pnl?: number }).avg_pnl ?? 0) >= 0
                          ? "text-green-400"
                          : "text-red-400"
                      }`}
                    >
                      ${((stats as { avg_pnl?: number }).avg_pnl ?? 0).toFixed(2)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Section 4: Recent Closed Trades Table */}
      <div className="rounded-lg border border-slate-700 bg-slate-800/50 p-4">
        <h3 className="mb-4 text-lg font-semibold text-slate-200">Recent Closed Trades</h3>
        {closedTrades.length === 0 ? (
          <p className="py-8 text-center text-slate-500">
            Close some trades to see performance analytics.
          </p>
        ) : (
          <RecentClosedTradesTable trades={closedTrades.slice(0, 20)} />
        )}
      </div>
    </div>
  );
}

function RecentClosedTradesTable({ trades }: { trades: Trade[] }) {
  const sorted = [...trades].sort((a, b) => (b.pnl_dollar ?? 0) - (a.pnl_dollar ?? 0));
  return (
    <div className="overflow-x-auto">
      <table className="min-w-full divide-y divide-slate-700">
        <thead className="bg-slate-800">
          <tr>
            <th className="px-4 py-2 text-left text-xs font-medium text-slate-400">Ticker</th>
            <th className="px-4 py-2 text-left text-xs font-medium text-slate-400">Strategy</th>
            <th className="px-4 py-2 text-right text-xs font-medium text-slate-400">Entry</th>
            <th className="px-4 py-2 text-right text-xs font-medium text-slate-400">Exit</th>
            <th className="px-4 py-2 text-right text-xs font-medium text-slate-400">P&L ($)</th>
            <th className="px-4 py-2 text-right text-xs font-medium text-slate-400">P&L %</th>
            <th className="px-4 py-2 text-right text-xs font-medium text-slate-400">Hold Days</th>
            <th className="px-4 py-2 text-left text-xs font-medium text-slate-400">Date Closed</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-700">
          {sorted.map((t) => {
            const pnl = t.pnl_dollar ?? 0;
            const holdDays =
              t.entry_date && t.exit_date
                ? Math.round(
                    (new Date(t.exit_date).getTime() - new Date(t.entry_date).getTime()) /
                      (1000 * 60 * 60 * 24)
                  )
                : null;
            return (
              <tr
                key={t.id}
                className={pnl >= 0 ? "bg-green-900/20" : "bg-red-900/20"}
              >
                <td className="px-4 py-2 font-medium text-white">{t.ticker}</td>
                <td className="px-4 py-2 text-slate-400">{t.strategy || "—"}</td>
                <td className="px-4 py-2 text-right text-slate-300">
                  ${Number(t.entry_price).toFixed(2)}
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
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
