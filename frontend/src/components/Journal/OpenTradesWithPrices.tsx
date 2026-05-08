import { useState, useCallback } from "react";
import { RefreshCw, LineChart, Info } from "lucide-react";
import { Badge } from "../shared/Badge";
import { fetchCurrentPrices, fetchTrailingStops } from "../../api/journal";
import { useToast } from "../shared/Toast";
import type { Trade, TrailingStop } from "../../types";

interface OpenTradesWithPricesProps {
  trades: Trade[];
  onClose?: (trade: Trade) => void;
  onDelete?: (tradeId: string) => void;
  onChart?: (trade: Trade) => void;
}

export function OpenTradesWithPrices({
  trades,
  onClose,
  onDelete,
  onChart,
}: OpenTradesWithPricesProps) {
  const toast = useToast();
  const [prices, setPrices] = useState<Record<string, number | null>>({});
  const [trailingStops, setTrailingStops] = useState<TrailingStop[]>([]);
  const [loadingPrices, setLoadingPrices] = useState(false);
  const [lastUpdated, setLastUpdated] = useState<number | null>(null);

  const refreshPrices = useCallback(async () => {
    if (!trades.length) return;
    setLoadingPrices(true);
    try {
      const tickers = [...new Set(trades.map((t) => t.ticker))];
      const [pricesResult, stopsResult] = await Promise.all([
        fetchCurrentPrices(tickers),
        fetchTrailingStops(),
      ]);
      setPrices(pricesResult);
      setTrailingStops(stopsResult);
      setLastUpdated(Date.now());
    } catch {
      toast("Could not fetch prices", "error");
    } finally {
      setLoadingPrices(false);
    }
  }, [trades, toast]);

  if (!trades.length)
    return (
      <div className="rounded-lg border border-slate-700 bg-slate-800/30 p-6 text-center">
        <p className="text-slate-400">No open trades</p>
        <p className="mt-1 text-sm text-slate-500">
          Run a scan and add setups to start tracking.
        </p>
      </div>
    );

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <h3 className="text-lg font-semibold text-slate-200">Open Trades</h3>
          <span
            className="text-slate-500"
            title="Trailing stop auto-tightens as the trade moves in your favor. At 1R gain → breakeven. At 2R → +1R. At 3R → +2R."
          >
            <Info className="h-4 w-4" />
          </span>
        </div>
        <div className="flex items-center gap-3">
          {lastUpdated && (
            <span className="text-xs text-slate-500">
              Last updated: {Math.round((Date.now() - lastUpdated) / 1000)}s ago
            </span>
          )}
          <button
            type="button"
            onClick={refreshPrices}
            disabled={loadingPrices}
            className="flex items-center gap-1.5 rounded-md border border-slate-600 bg-slate-800 px-3 py-1.5 text-sm text-slate-300 hover:bg-slate-700 disabled:opacity-50"
          >
            <RefreshCw className={`h-4 w-4 ${loadingPrices ? "animate-spin" : ""}`} />
            {loadingPrices ? "Fetching…" : "Refresh Prices"}
          </button>
        </div>
      </div>
      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-slate-700">
          <thead className="bg-slate-800">
            <tr>
              <th className="px-4 py-2 text-left text-xs font-medium text-slate-400">Ticker</th>
              <th className="px-4 py-2 text-left text-xs font-medium text-slate-400">Entry Date</th>
              <th className="px-4 py-2 text-right text-xs font-medium text-slate-400">Entry</th>
              <th className="px-4 py-2 text-right text-xs font-medium text-slate-400">Stop</th>
              <th className="px-4 py-2 text-right text-xs font-medium text-slate-400">Target</th>
              <th className="px-4 py-2 text-right text-xs font-medium text-slate-400">Shares</th>
              <th className="px-4 py-2 text-right text-xs font-medium text-slate-400">Size</th>
              <th className="px-4 py-2 text-right text-xs font-medium text-slate-400">Current</th>
              <th className="px-4 py-2 text-right text-xs font-medium text-slate-400">P&L</th>
              <th className="px-4 py-2 text-right text-xs font-medium text-slate-400">P&L %</th>
              <th className="px-4 py-2 text-left text-xs font-medium text-slate-400">Strategy</th>
              <th className="px-4 py-2 text-right text-xs font-medium text-slate-400">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-700">
            {trades.map((t) => {
              const currentPrice = prices[t.ticker];
              const entryPrice = Number(t.entry_price);
              const shares = Number(t.shares);
              const positionSize = Number(t.position_size);
              const unrealizedPnl =
                currentPrice != null
                  ? (currentPrice - entryPrice) * shares
                  : null;
              const unrealizedPct =
                currentPrice != null && entryPrice > 0
                  ? ((currentPrice - entryPrice) / entryPrice) * 100
                  : null;

              return (
                <tr key={t.id} className="bg-slate-800/50 hover:bg-slate-800">
                  <td className="px-4 py-2 font-medium text-white">{t.ticker}</td>
                  <td className="px-4 py-2 text-slate-400">{t.entry_date}</td>
                  <td className="px-4 py-2 text-right text-slate-300">
                    ${entryPrice.toFixed(2)}
                  </td>
                  <td className="px-4 py-2 text-right">
                    {t.stop_price != null ? (
                      <div>
                        <span className="text-red-400">${Number(t.stop_price).toFixed(2)}</span>
                        {(() => {
                          const ts = trailingStops.find((s: TrailingStop) => s.trade_id === t.id);
                          if (
                            ts &&
                            ts.trailing_stop > ts.original_stop
                          ) {
                            const label =
                              ts.action === "breakeven"
                                ? "breakeven"
                                : ts.action === "trail_1r"
                                  ? "+1R"
                                  : ts.action === "trail_2r"
                                    ? "+2R"
                                    : "";
                            return (
                              <div
                                className="text-yellow-400 text-xs"
                                title="Trailing stop auto-tightens as the trade moves in your favor."
                              >
                                Trail: ${ts.trailing_stop.toFixed(2)} ({label})
                              </div>
                            );
                          }
                          return null;
                        })()}
                      </div>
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
                    {shares.toFixed(2)}
                  </td>
                  <td className="px-4 py-2 text-right text-slate-300">
                    ${positionSize.toFixed(0)}
                  </td>
                  <td className="px-4 py-2 text-right">
                    {currentPrice != null ? (
                      <span className="text-slate-200">${currentPrice.toFixed(2)}</span>
                    ) : (
                      <span className="text-slate-500">—</span>
                    )}
                  </td>
                  <td className="px-4 py-2 text-right">
                    {unrealizedPnl != null ? (
                      <span
                        className={
                          unrealizedPnl >= 0 ? "text-green-400" : "text-red-400"
                        }
                      >
                        ${unrealizedPnl >= 0 ? "+" : ""}
                        {unrealizedPnl.toFixed(2)}
                      </span>
                    ) : (
                      <span className="text-slate-500">—</span>
                    )}
                  </td>
                  <td className="px-4 py-2 text-right">
                    {unrealizedPct != null ? (
                      <span
                        className={
                          unrealizedPct >= 0 ? "text-green-400" : "text-red-400"
                        }
                      >
                        {unrealizedPct >= 0 ? "+" : ""}
                        {unrealizedPct.toFixed(1)}%
                      </span>
                    ) : (
                      <span className="text-slate-500">—</span>
                    )}
                  </td>
                  <td className="px-4 py-2">
                    <Badge variant="default">{t.strategy || "—"}</Badge>
                  </td>
                  <td className="px-4 py-2 text-right">
                    <div className="flex justify-end gap-1">
                      {onChart && (
                        <button
                          onClick={() => onChart(t)}
                          className="rounded border border-slate-600 px-2 py-1 text-xs text-slate-400 hover:bg-slate-700 hover:text-slate-200"
                          title="View chart"
                        >
                          <LineChart className="inline h-4 w-4" />
                        </button>
                      )}
                      {onClose && (
                        <button
                          onClick={() => onClose(t)}
                          className="rounded bg-emerald-600 px-2 py-1 text-xs text-white hover:bg-emerald-700"
                        >
                          Close
                        </button>
                      )}
                      {onDelete && (
                        <button
                          onClick={() => onDelete(t.id)}
                          className="rounded bg-red-600 px-2 py-1 text-xs text-white hover:bg-red-700"
                        >
                          Delete
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
