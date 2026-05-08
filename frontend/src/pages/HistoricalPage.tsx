import { useQuery } from "@tanstack/react-query";
import { getTrades } from "../api/journal";
import { getPerformance } from "../api/portfolio";
import { CumulativePnlChart } from "../components/Charts/CumulativePnlChart";
import { LoadingSpinner } from "../components/shared/LoadingSpinner";
import { WisdomNugget } from "../components/shared/WisdomNugget";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from "recharts";
import type { Trade } from "../types";

const GRADE_COLORS: Record<string, string> = {
  A: "#4ade80",
  B: "#60a5fa",
  C: "#fbbf24",
  "—": "#64748b",
};

export function HistoricalPage() {
  const { data: tradesData, isLoading: tradesLoading } = useQuery({
    queryKey: ["journal-trades"],
    queryFn: getTrades,
    retry: false,
  });
  const { data: perfData, isLoading: perfLoading } = useQuery({
    queryKey: ["performance"],
    queryFn: getPerformance,
    retry: false,
  });

  if (tradesLoading || perfLoading) return <LoadingSpinner size="lg" />;
  if (!tradesData)
    return (
      <p className="p-6 text-amber-600">
        Failed to load trades. Is the backend running on port 8000?
      </p>
    );

  const allTrades = [
    ...tradesData.closed_trades,
    ...tradesData.open_trades,
  ].sort((a, b) => {
    const dateA = a.exit_date || a.entry_date || "";
    const dateB = b.exit_date || b.entry_date || "";
    return dateB.localeCompare(dateA);
  });

  const closedTrades = tradesData.closed_trades;
  const byGrade = perfData?.by_grade ?? {};
  const bySector = perfData?.by_sector ?? {};
  const byStrategy = perfData?.by_strategy ?? {};
  const chartData = (perfData?.cumulative_pnl_series ?? []).map((d) => ({
    date: d.date,
    running_total: d.running_total,
  }));

  const gradeChartData = Object.entries(byGrade)
    .filter(([, v]) => (v as { count?: number }).count && (v as { count?: number }).count! >= 1)
    .map(([name, v]) => ({
      name,
      winRate: ((v as { win_rate?: number }).win_rate ?? 0) * 100,
      avgPnl: (v as { avg_pnl?: number }).avg_pnl ?? 0,
      count: (v as { count?: number }).count ?? 0,
    }))
    .sort((a, b) => b.count - a.count);

  const sectorChartData = Object.entries(bySector)
    .filter(([, v]) => (v as { count?: number }).count && (v as { count?: number }).count! >= 1)
    .map(([name, v]) => ({
      name,
      fullName: name,
      winRate: ((v as { win_rate?: number }).win_rate ?? 0) * 100,
      avgPnl: (v as { avg_pnl?: number }).avg_pnl ?? 0,
      count: (v as { count?: number }).count ?? 0,
    }))
    .sort((a, b) => b.count - a.count)
    .slice(0, 10);

  const strategyChartData = Object.entries(byStrategy)
    .filter(([, v]) => (v as { count?: number }).count && (v as { count?: number }).count! >= 1)
    .map(([name, v]) => ({
      name,
      winRate: ((v as { win_rate?: number }).win_rate ?? 0) * 100,
      avgPnl: (v as { avg_pnl?: number }).avg_pnl ?? 0,
      count: (v as { count?: number }).count ?? 0,
    }))
    .sort((a, b) => b.count - a.count);

  const bestGrade = gradeChartData.length
    ? gradeChartData.reduce((best, cur) =>
        cur.winRate > best.winRate ? cur : best
      )
    : null;
  const bestSector = sectorChartData.length
    ? sectorChartData.reduce((best, cur) =>
        cur.avgPnl > best.avgPnl ? cur : best
      )
    : null;
  const worstSector = sectorChartData.length
    ? sectorChartData.reduce((worst, cur) =>
        cur.avgPnl < worst.avgPnl ? cur : worst
      )
    : null;

  return (
    <div className="space-y-8 p-6">
      <h1 className="text-2xl font-bold text-slate-200">Historical Tracker</h1>
      <p className="text-slate-400">
        Analyze trends across your trades to find what works and improve future results.
      </p>
      <WisdomNugget context="historical" />
      {/* Trend digest insights */}
      {closedTrades.length >= 3 && (
        <div className="rounded-lg border border-slate-700 bg-slate-800/50 p-4">
          <h3 className="mb-4 text-lg font-semibold text-slate-200">
            Trend Insights
          </h3>
          <div className="flex flex-wrap gap-4">
            {bestGrade && bestGrade.count >= 2 && (
              <div className="rounded bg-slate-700/50 px-4 py-2">
                <p className="text-sm text-slate-400">Best grade by win rate</p>
                <p className="font-medium text-slate-200">
                  Grade {bestGrade.name}: {bestGrade.winRate.toFixed(0)}% win rate
                  {bestGrade.count >= 2 && ` (${bestGrade.count} trades)`}
                </p>
              </div>
            )}
            {bestSector && bestSector.count >= 2 && bestSector.avgPnl > 0 && (
              <div className="rounded bg-slate-700/50 px-4 py-2">
                <p className="text-sm text-slate-400">Top sector by avg P&L</p>
                <p className="font-medium text-green-400">
                  {bestSector.fullName ?? bestSector.name}: $
                  {bestSector.avgPnl.toFixed(0)} avg ({bestSector.count} trades)
                </p>
              </div>
            )}
            {worstSector &&
              worstSector.count >= 2 &&
              worstSector.avgPnl < 0 &&
              worstSector.name !== bestSector?.name && (
                <div className="rounded bg-slate-700/50 px-4 py-2">
                  <p className="text-sm text-slate-400">Sector to review</p>
                  <p className="font-medium text-red-400">
                    {worstSector.fullName ?? worstSector.name}: $
                    {worstSector.avgPnl.toFixed(0)} avg ({worstSector.count}{" "}
                    trades)
                  </p>
                </div>
              )}
            {strategyChartData.length >= 2 && (() => {
              const best = [...strategyChartData].sort((a, b) => b.winRate - a.winRate)[0];
              return (
                <div className="rounded bg-slate-700/50 px-4 py-2">
                  <p className="text-sm text-slate-400">Best strategy</p>
                  <p className="font-medium text-slate-200">
                    {best?.name ?? "—"}: {best?.winRate ?? 0}% win rate
                  </p>
                </div>
              );
            })()}
          </div>
        </div>
      )}

      {/* Win rate by grade */}
      {gradeChartData.length > 0 && (
        <div className="rounded-lg border border-slate-700 bg-slate-800/50 p-4">
          <h3 className="mb-4 text-lg font-semibold text-slate-200">
            Win Rate by Grade
          </h3>
          <div className="h-48 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={gradeChartData} layout="vertical" margin={{ left: 20, right: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                <XAxis
                  type="number"
                  domain={[0, 100]}
                  tickFormatter={(v) => `${v}%`}
                  stroke="#94a3b8"
                  fontSize={12}
                />
                <YAxis
                  type="category"
                  dataKey="name"
                  width={40}
                  stroke="#94a3b8"
                  fontSize={12}
                />
                <Tooltip
                  content={({ active, payload }) =>
                    active && payload?.[0] ? (
                      <div className="rounded border border-slate-600 bg-slate-800 px-3 py-2 text-sm">
                        <p className="text-slate-400">
                          Grade {payload[0].payload.name}
                        </p>
                        <p className="font-medium text-slate-200">
                          Win rate: {payload[0].value}%
                        </p>
                        <p className="text-slate-400">
                          Avg P&L: $
                          {payload[0].payload.avgPnl?.toFixed(2) ?? "—"}
                        </p>
                        <p className="text-slate-400">
                          Trades: {payload[0].payload.count}
                        </p>
                      </div>
                    ) : null
                  }
                />
                <Bar dataKey="winRate" fill="#6366f1" radius={[0, 4, 4, 0]}>
                  {gradeChartData.map((entry, i) => (
                    <Cell
                      key={i}
                      fill={GRADE_COLORS[entry.name] ?? "#64748b"}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Win rate by sector */}
      {sectorChartData.length > 0 && (
        <div className="rounded-lg border border-slate-700 bg-slate-800/50 p-4">
          <h3 className="mb-4 text-lg font-semibold text-slate-200">
            Win Rate by Sector
          </h3>
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={sectorChartData} layout="vertical" margin={{ left: 60, right: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                <XAxis
                  type="number"
                  domain={[0, 100]}
                  tickFormatter={(v) => `${v}%`}
                  stroke="#94a3b8"
                  fontSize={12}
                />
                <YAxis
                  type="category"
                  dataKey="fullName"
                  width={100}
                  stroke="#94a3b8"
                  fontSize={11}
                  tick={{ fill: "#94a3b8" }}
                />
                <Tooltip
                  content={({ active, payload }) =>
                    active && payload?.[0] ? (
                      <div className="rounded border border-slate-600 bg-slate-800 px-3 py-2 text-sm">
                        <p className="text-slate-400">
                          {payload[0].payload.fullName}
                        </p>
                        <p className="font-medium text-slate-200">
                          Win rate: {payload[0].value}%
                        </p>
                        <p className="text-slate-400">
                          Avg P&L: $
                          {payload[0].payload.avgPnl?.toFixed(2) ?? "—"}
                        </p>
                        <p className="text-slate-400">
                          Trades: {payload[0].payload.count}
                        </p>
                      </div>
                    ) : null
                  }
                />
                <Bar
                  dataKey="winRate"
                  fill="#6366f1"
                  radius={[0, 4, 4, 0]}
                  barSize={20}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Cumulative P&L */}
      {chartData.length >= 3 && (
        <div className="rounded-lg border border-slate-700 bg-slate-800/50 p-4">
          <h3 className="mb-4 text-lg font-semibold text-slate-200">
            Cumulative P&L Over Time
          </h3>
          <CumulativePnlChart data={chartData} />
        </div>
      )}

      {/* Full trade history table */}
      <div className="rounded-lg border border-slate-700 bg-slate-800/50 p-4">
        <h3 className="mb-4 text-lg font-semibold text-slate-200">
          All Trades
        </h3>
        {allTrades.length === 0 ? (
          <p className="py-8 text-center text-slate-500">
            No trades yet. Add trades from the Scanner or Journal.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-700">
              <thead className="bg-slate-800">
                <tr>
                  <th className="px-4 py-2 text-left text-xs font-medium text-slate-400">
                    Ticker
                  </th>
                  <th className="px-4 py-2 text-left text-xs font-medium text-slate-400">
                    Grade
                  </th>
                  <th className="px-4 py-2 text-left text-xs font-medium text-slate-400">
                    Sector
                  </th>
                  <th className="px-4 py-2 text-left text-xs font-medium text-slate-400">
                    Strategy
                  </th>
                  <th className="px-4 py-2 text-left text-xs font-medium text-slate-400">
                    Mode
                  </th>
                  <th className="px-4 py-2 text-left text-xs font-medium text-slate-400">
                    Entry
                  </th>
                  <th className="px-4 py-2 text-left text-xs font-medium text-slate-400">
                    Exit
                  </th>
                  <th className="px-4 py-2 text-right text-xs font-medium text-slate-400">
                    P&L ($)
                  </th>
                  <th className="px-4 py-2 text-right text-xs font-medium text-slate-400">
                    P&L %
                  </th>
                  <th className="px-4 py-2 text-right text-xs font-medium text-slate-400">
                    Hold
                  </th>
                  <th className="px-4 py-2 text-left text-xs font-medium text-slate-400">
                    Status
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-700">
                {allTrades.map((t) => (
                  <TradeRow key={t.id} trade={t} />
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

function TradeRow({ trade }: { trade: Trade }) {
  const pnl = trade.pnl_dollar ?? 0;
  const holdDays =
    trade.entry_date && trade.exit_date
      ? Math.round(
          (new Date(trade.exit_date).getTime() -
            new Date(trade.entry_date).getTime()) /
            (1000 * 60 * 60 * 24)
        )
      : null;
  const isOpen = (trade.status || "").toUpperCase() !== "CLOSED";

  return (
    <tr
      className={
        isOpen
          ? "bg-slate-800/30"
          : pnl >= 0
            ? "bg-green-900/10"
            : "bg-red-900/10"
      }
    >
      <td className="px-4 py-2 font-medium text-white">{trade.ticker}</td>
      <td className="px-4 py-2">
        <span
          className={`inline-flex h-6 min-w-[1.5rem] items-center justify-center rounded px-1.5 text-xs font-medium ${
            trade.grade === "A"
              ? "bg-green-900/50 text-green-300"
              : trade.grade === "B"
                ? "bg-blue-900/50 text-blue-300"
                : trade.grade === "C"
                  ? "bg-amber-900/50 text-amber-300"
                  : "bg-slate-700 text-slate-400"
          }`}
        >
          {trade.grade || "—"}
        </span>
      </td>
      <td className="px-4 py-2 text-slate-400">{trade.sector || "—"}</td>
      <td className="px-4 py-2 text-slate-400">{trade.strategy || "—"}</td>
      <td className="px-4 py-2 text-slate-400">{trade.market_mode || "—"}</td>
      <td className="px-4 py-2 text-slate-300">
        {trade.entry_date ?? "—"}
      </td>
      <td className="px-4 py-2 text-slate-300">
        {trade.exit_date ?? "—"}
      </td>
      <td
        className={`px-4 py-2 text-right font-medium ${
          isOpen ? "text-slate-400" : pnl >= 0 ? "text-green-400" : "text-red-400"
        }`}
      >
        {isOpen ? "—" : `${pnl >= 0 ? "+" : ""}$${pnl.toFixed(2)}`}
      </td>
      <td
        className={`px-4 py-2 text-right ${
          isOpen ? "text-slate-400" : pnl >= 0 ? "text-green-400" : "text-red-400"
        }`}
      >
        {isOpen
          ? "—"
          : trade.pnl_percent != null
            ? `${trade.pnl_percent >= 0 ? "+" : ""}${trade.pnl_percent.toFixed(1)}%`
            : "—"}
      </td>
      <td className="px-4 py-2 text-right text-slate-400">
        {holdDays ?? (isOpen ? "—" : "—")}
      </td>
      <td className="px-4 py-2">
        <span
          className={`inline-flex rounded px-2 py-0.5 text-xs ${
            isOpen ? "bg-amber-900/40 text-amber-300" : "bg-slate-700 text-slate-400"
          }`}
        >
          {isOpen ? "Open" : "Closed"}
        </span>
      </td>
    </tr>
  );
}
