import { useState } from "react";
import { X } from "lucide-react";
import { addTrade } from "../../api/journal";
import { useToast } from "../shared/Toast";
import type { Setup } from "../../types";

interface TradeFromScanProps {
  setup: Setup | null;
  onClose: () => void;
  onSuccess?: () => void;
  /** Available funds for allocation (portfolio total - open positions). Null = no limit. */
  availableFunds?: number | null;
}

function todayISO(): string {
  return new Date().toISOString().slice(0, 10);
}

export function TradeFromScan({ setup, onClose, onSuccess, availableFunds = null }: TradeFromScanProps) {
  const toast = useToast();
  const [entryPrice, setEntryPrice] = useState("");
  const [positionSize, setPositionSize] = useState("");
  const [entryDate, setEntryDate] = useState(todayISO());
  const [notes, setNotes] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!setup) return null;

  const effectiveEntry = entryPrice ? parseFloat(entryPrice) : setup.entry;
  const priceStep = effectiveEntry > 0 ? effectiveEntry : setup.entry;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const size = parseFloat(positionSize);
    const entry = parseFloat(entryPrice) || setup.entry;
    if (!size || size <= 0) {
      setError("Enter a valid position size ($)");
      return;
    }
    if (availableFunds != null && availableFunds >= 0 && size > availableFunds) {
      setError(`Position size exceeds available funds ($${availableFunds.toLocaleString()})`);
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      await addTrade({
        ticker: setup.ticker,
        entry_price: entry,
        position_size: size,
        entry_date: entryDate,
        strategy: setup.strategy,
        grade: setup.grade,
        stop_price: setup.stop,
        target_price: setup.target,
        notes: notes.trim() || undefined,
      });
      onSuccess?.();
      onClose();
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to add trade";
      setError(msg);
      toast(msg, "error");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4">
      <div className="w-full max-w-md rounded-lg border border-slate-700 bg-slate-800 p-6 shadow-xl">
        <div className="flex items-center justify-between">
          <h3 className="text-lg font-semibold text-slate-200">Add to Journal</h3>
          <button
            type="button"
            onClick={onClose}
            className="rounded p-1 text-slate-400 hover:bg-slate-700 hover:text-slate-200"
          >
            <X className="h-5 w-5" />
          </button>
        </div>
        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <div className="rounded bg-slate-700/50 p-3 text-sm text-slate-300">
            <p><strong>{setup.ticker}</strong> — {setup.strategy}</p>
            <p className="mt-1">Stop ${setup.stop.toFixed(2)} | Target ${setup.target.toFixed(2)}</p>
          </div>
          <div>
            <label className="block text-xs text-slate-500">
              {`Entry Price ($) — step by 1 share ($${setup.entry.toFixed(2)})`}
            </label>
            <input
              type="number"
              step={priceStep || 0.01}
              min={0}
              value={entryPrice || setup.entry}
              onChange={(e) => setEntryPrice(e.target.value)}
              placeholder={String(setup.entry)}
              className="mt-1 w-full rounded border border-slate-600 bg-slate-700 px-3 py-2 text-slate-200"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-500">
              {`Position Size ($) — step by 1 share ($${priceStep.toFixed(2)})`}
            </label>
            <input
              type="number"
              step={priceStep || 0.01}
              min={0}
              max={availableFunds != null && availableFunds >= 0 ? availableFunds : undefined}
              value={positionSize}
              onChange={(e) => setPositionSize(e.target.value)}
              placeholder="5000"
              required
              className={`mt-1 w-full rounded border px-3 py-2 ${
                availableFunds != null && availableFunds >= 0 && parseFloat(positionSize || "0") > availableFunds
                  ? "border-red-500 bg-slate-700 text-red-200"
                  : "border-slate-600 bg-slate-700 text-slate-200"
              }`}
            />
            {availableFunds != null && availableFunds >= 0 && (
              <p className="mt-1 text-xs text-slate-500">
                Available: ${availableFunds.toLocaleString()}
              </p>
            )}
          </div>
          <div>
            <label className="block text-xs text-slate-500">Entry Date</label>
            <input
              type="date"
              value={entryDate}
              onChange={(e) => setEntryDate(e.target.value)}
              className="mt-1 w-full rounded border border-slate-600 bg-slate-700 px-3 py-2 text-slate-200"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-500">Notes (optional)</label>
            <textarea
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              rows={2}
              className="mt-1 w-full rounded border border-slate-600 bg-slate-700 px-3 py-2 text-slate-200"
            />
          </div>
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
              disabled={
                submitting ||
                (availableFunds != null &&
                  availableFunds >= 0 &&
                  parseFloat(positionSize || "0") > availableFunds)
              }
              className="flex-1 rounded bg-emerald-600 px-4 py-2 text-white hover:bg-emerald-700 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {submitting ? "Adding…" : "Add Trade"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
