import { Search } from "lucide-react";
import type { ScanRunParams } from "../../api/scan";
import type { ScanPresetConfig } from "../../types";

export interface ScanFormState {
  universe: string;
  strategies: Record<string, boolean>;
  filters: {
    min_risk_reward: number;
    min_rs_rating: number;
    grades: string[];
    max_risk_per_trade: number;
    max_results: number;
  };
}

const DEFAULT_STATE: ScanFormState = {
  universe: "top_momentum",
  strategies: {
    pullback: true,
    breakout: true,
    reversal: false,
    failed_breakout: true,
  },
  filters: {
    min_risk_reward: 1.5,
    min_rs_rating: 50,
    grades: ["A", "B"],
    max_risk_per_trade: 8,
    max_results: 15,
  },
};

interface ScanFormProps {
  state: ScanFormState;
  onStateChange: (state: ScanFormState) => void;
  onRun: (params: ScanRunParams) => void;
  isLoading: boolean;
}

export function ScanForm({ state, onStateChange, isLoading, onRun }: ScanFormProps) {
  const { universe, strategies, filters } = state;

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onRun({
      universe,
      strategies,
      filters: {
        min_risk_reward: filters.min_risk_reward,
        min_rs_rating: filters.min_rs_rating,
        grades: filters.grades,
        max_risk_per_trade: filters.max_risk_per_trade,
        max_results: filters.max_results,
      },
      use_market_context: true,
    });
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="space-y-4 rounded-lg border border-slate-700 bg-slate-800/50 p-6"
    >
      <h3 className="text-lg font-semibold text-slate-200">Scan Settings</h3>
      <div>
        <label className="block text-sm font-medium text-slate-400">Universe</label>
        <select
          value={universe}
          onChange={(e) => onStateChange({ ...state, universe: e.target.value })}
          className="mt-1 block w-full rounded-md border border-slate-600 bg-slate-700 px-3 py-2 text-slate-200"
        >
          <option value="top_momentum">Top Momentum</option>
          <option value="full">Full Universe</option>
          <option value="mega_cap">Mega Cap</option>
          <option value="tech">Tech Focus</option>
          <option value="custom">Custom</option>
        </select>
      </div>
      <div>
        <label className="block text-sm font-medium text-slate-400">Strategies</label>
        <div className="mt-2 flex flex-wrap gap-4">
          {(["pullback", "breakout", "reversal", "failed_breakout"] as const).map((s) => (
            <label key={s} className="flex items-center gap-2 text-slate-300">
              <input
                type="checkbox"
                checked={strategies[s]}
                onChange={(e) =>
                  onStateChange({
                    ...state,
                    strategies: { ...strategies, [s]: e.target.checked },
                  })
                }
                className="rounded border-slate-500"
              />
              <span className="capitalize">{s.replace("_", " ")}</span>
            </label>
          ))}
        </div>
      </div>
      <details className="rounded border border-slate-600 bg-slate-800/30">
        <summary className="cursor-pointer px-3 py-2 text-sm text-slate-400">
          Advanced filters
        </summary>
        <div className="space-y-3 border-t border-slate-600 p-3">
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs text-slate-500">Min R/R</label>
              <input
                type="number"
                step={0.1}
                value={filters.min_risk_reward}
                onChange={(e) =>
                  onStateChange({
                    ...state,
                    filters: { ...filters, min_risk_reward: parseFloat(e.target.value) || 1.5 },
                  })
                }
                className="mt-1 w-full rounded border border-slate-600 bg-slate-700 px-2 py-1 text-slate-200"
              />
            </div>
            <div>
              <label className="block text-xs text-slate-500">Min RS</label>
              <input
                type="number"
                value={filters.min_rs_rating}
                onChange={(e) =>
                  onStateChange({
                    ...state,
                    filters: { ...filters, min_rs_rating: parseInt(e.target.value, 10) || 50 },
                  })
                }
                className="mt-1 w-full rounded border border-slate-600 bg-slate-700 px-2 py-1 text-slate-200"
              />
            </div>
            <div>
              <label className="block text-xs text-slate-500">Max Risk %</label>
              <input
                type="number"
                value={filters.max_risk_per_trade}
                onChange={(e) =>
                  onStateChange({
                    ...state,
                    filters: { ...filters, max_risk_per_trade: parseFloat(e.target.value) || 8 },
                  })
                }
                className="mt-1 w-full rounded border border-slate-600 bg-slate-700 px-2 py-1 text-slate-200"
              />
            </div>
            <div>
              <label className="block text-xs text-slate-500">Max Results</label>
              <input
                type="number"
                value={filters.max_results}
                onChange={(e) =>
                  onStateChange({
                    ...state,
                    filters: { ...filters, max_results: parseInt(e.target.value, 10) || 15 },
                  })
                }
                className="mt-1 w-full rounded border border-slate-600 bg-slate-700 px-2 py-1 text-slate-200"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs text-slate-500">Grades</label>
            <div className="mt-1 flex gap-2">
              {["A", "B", "C"].map((g) => (
                <label key={g} className="flex items-center gap-1 text-sm text-slate-400">
                  <input
                    type="checkbox"
                    checked={filters.grades.includes(g)}
                    onChange={(e) => {
                      const next = e.target.checked
                        ? [...filters.grades, g]
                        : filters.grades.filter((x) => x !== g);
                      onStateChange({
                        ...state,
                        filters: { ...filters, grades: next.length ? next : ["A"] },
                      });
                    }}
                    className="rounded border-slate-500"
                  />
                  {g}
                </label>
              ))}
            </div>
          </div>
        </div>
      </details>
      <button
        type="submit"
        disabled={isLoading}
        className="flex items-center gap-2 rounded-md bg-indigo-600 px-4 py-2 font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
      >
        <Search className="h-4 w-4" />
        {isLoading ? "Scanning…" : "Run Scan"}
      </button>
    </form>
  );
}

export { DEFAULT_STATE };

export function applyPresetToState(preset: ScanPresetConfig): ScanFormState {
  return {
    universe: DEFAULT_STATE.universe,
    strategies: { ...preset.strategies },
    filters: {
      min_risk_reward: preset.filters.min_risk_reward ?? DEFAULT_STATE.filters.min_risk_reward,
      min_rs_rating: preset.filters.min_rs_rating ?? DEFAULT_STATE.filters.min_rs_rating,
      grades: preset.filters.grades ?? DEFAULT_STATE.filters.grades,
      max_risk_per_trade:
        preset.filters.max_risk_per_trade ?? DEFAULT_STATE.filters.max_risk_per_trade,
      max_results: preset.filters.max_results ?? DEFAULT_STATE.filters.max_results,
    },
  };
}
