import { useState } from "react";
import { X } from "lucide-react";
import type { Trade } from "../../types";

function todayISO(): string {
  return new Date().toISOString().slice(0, 10);
}

interface CloseTradeModalProps {
  trade: Trade | null;
  onClose: () => void;
  onConfirm: (exit_price: number, exit_value: number, exit_date: string) => Promise<void>;
}

export function CloseTradeModal({ trade, onClose, onConfirm }: CloseTradeModalProps) {
  const [exitPrice, setExitPrice] = useState("");
  const [exitDate, setExitDate] = useState(todayISO());
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!trade) return null;

  const shares = Number(trade.shares);
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const price = parseFloat(exitPrice);
    if (!price || price <= 0) {
      setError("Enter a valid exit price");
      return;
    }
    const exitValue = shares * price;
    setSubmitting(true);
    setError(null);
    try {
      await onConfirm(price, exitValue, exitDate);
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to close trade");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4">
      <div className="w-full max-w-md rounded-lg border border-slate-700 bg-slate-800 p-6 shadow-xl">
        <div className="flex items-center justify-between">
          <h3 className="text-lg font-semibold text-slate-200">Close Trade</h3>
          <button
            type="button"
            onClick={onClose}
            className="rounded p-1 text-slate-400 hover:bg-slate-700 hover:text-slate-200"
          >
            <X className="h-5 w-5" />
          </button>
        </div>
        <p className="mt-2 text-sm text-slate-400">
          {trade.ticker} — {shares} shares @ ${Number(trade.entry_price).toFixed(2)}
        </p>
        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <div>
            <label className="block text-xs text-slate-500">Exit Price ($)</label>
            <input
              type="number"
              step={0.01}
              value={exitPrice}
              onChange={(e) => setExitPrice(e.target.value)}
              placeholder="115.00"
              required
              className="mt-1 w-full rounded border border-slate-600 bg-slate-700 px-3 py-2 text-slate-200"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-500">Exit Date</label>
            <input
              type="date"
              value={exitDate}
              onChange={(e) => setExitDate(e.target.value)}
              className="mt-1 w-full rounded border border-slate-600 bg-slate-700 px-3 py-2 text-slate-200"
            />
          </div>
          {exitPrice && parseFloat(exitPrice) > 0 && (
            <p className="text-sm text-slate-400">
              P&L:{" "}
              <span
                className={
                  (parseFloat(exitPrice) - Number(trade.entry_price)) * shares >= 0
                    ? "text-green-400"
                    : "text-red-400"
                }
              >
                $
                {((parseFloat(exitPrice) - Number(trade.entry_price)) * shares).toFixed(2)}
              </span>
            </p>
          )}
          {error && <p className="text-sm text-red-400">{error}</p>}
          <div className="flex gap-2">
            <button
              type="button"
              onClick={onClose}
              className="flex-1 rounded border border-slate-600 px-4 py-2 text-slate-300 hover:bg-slate-700"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="flex-1 rounded bg-emerald-600 px-4 py-2 text-white hover:bg-emerald-700 disabled:opacity-50"
            >
              {submitting ? "Closing…" : "Close Trade"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
