import type { ScanPresetConfig } from "../../types";

export const SCAN_PRESETS: Record<string, ScanPresetConfig> = {
  quality: {
    name: "Quality Only",
    strategies: { pullback: true, breakout: true, reversal: false, failed_breakout: false },
    filters: {
      min_risk_reward: 2.0,
      min_rs_rating: 70,
      grades: ["A"],
      max_risk_per_trade: 5,
      max_results: 10,
    },
  },
  maximum: {
    name: "Maximum Opportunities",
    strategies: { pullback: true, breakout: true, reversal: true, failed_breakout: true },
    filters: {
      min_risk_reward: 1.5,
      min_rs_rating: 40,
      grades: ["A", "B", "C"],
      max_risk_per_trade: 8,
      max_results: 25,
    },
  },
  bear: {
    name: "Bear / Choppy Market",
    strategies: { pullback: false, breakout: false, reversal: true, failed_breakout: true },
    filters: {
      min_risk_reward: 2.0,
      min_rs_rating: 50,
      grades: ["A", "B"],
      max_risk_per_trade: 5,
      max_results: 10,
    },
  },
  breakout: {
    name: "Breakout Hunter",
    strategies: { pullback: false, breakout: true, reversal: false, failed_breakout: true },
    filters: {
      min_risk_reward: 2.0,
      min_rs_rating: 60,
      grades: ["A", "B"],
      max_risk_per_trade: 6,
      max_results: 15,
    },
  },
};

interface ScanPresetsProps {
  activePreset: string | null;
  onApply: (preset: ScanPresetConfig) => void;
}

export function ScanPresets({ activePreset, onApply }: ScanPresetsProps) {
  return (
    <div className="grid grid-cols-2 gap-2 sm:flex sm:flex-wrap">
      {Object.entries(SCAN_PRESETS).map(([key, preset]) => (
        <button
          key={key}
          type="button"
          onClick={() => onApply(preset)}
          className={`rounded-md border px-3 py-1.5 text-sm font-medium transition-colors ${
            activePreset === key
              ? "border-indigo-500 bg-indigo-500/20 text-indigo-300"
              : "border-slate-600 bg-slate-800/50 text-slate-400 hover:border-slate-500 hover:text-slate-300"
          }`}
        >
          {preset.name}
        </button>
      ))}
    </div>
  );
}
