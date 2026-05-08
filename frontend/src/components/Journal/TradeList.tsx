import { Badge } from "../shared/Badge";
import type { Trade } from "../../types";

interface TradeListProps {
  trades: Trade[];
  title: string;
  onClose?: (trade: Trade) => void;
  onDelete?: (tradeId: string) => void;
}

export function TradeList({ trades, title, onClose, onDelete }: TradeListProps) {
  if (!trades.length) return <p className="text-slate-500">No {title.toLowerCase()}.</p>;
  return (
    <div className="space-y-4">
      <h3 className="text-lg font-semibold">{title}</h3>
      <div className="space-y-3">
        {trades.map((t) => (
          <div
            key={t.id}
            className="rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-700 dark:bg-slate-800"
          >
            <div className="flex items-center justify-between">
              <div>
                <span className="font-semibold">{t.ticker}</span>
                <Badge variant="default">{t.strategy || "—"}</Badge>
              </div>
              <div className="flex gap-2">
                {onClose && t.status === "OPEN" && (
                  <button
                    onClick={() => onClose(t)}
                    className="rounded bg-emerald-600 px-2 py-1 text-sm text-white hover:bg-emerald-700"
                  >
                    Close
                  </button>
                )}
                {onDelete && (
                  <button
                    onClick={() => onDelete(t.id)}
                    className="rounded bg-red-600 px-2 py-1 text-sm text-white hover:bg-red-700"
                  >
                    Delete
                  </button>
                )}
              </div>
            </div>
            <div className="mt-2 grid grid-cols-2 gap-2 text-sm md:grid-cols-4">
              <span>Entry ${Number(t.entry_price).toFixed(2)}</span>
              <span>Size ${Number(t.position_size).toFixed(0)}</span>
              <span>Shares {Number(t.shares).toFixed(2)}</span>
              <span>{t.entry_date}</span>
            </div>
            {t.status === "CLOSED" && t.pnl_dollar != null && (
              <p className={`mt-2 text-sm ${t.pnl_dollar >= 0 ? "text-emerald-600" : "text-red-600"}`}>
                P&L: ${t.pnl_dollar.toFixed(2)} ({t.pnl_percent?.toFixed(1)}%)
              </p>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
