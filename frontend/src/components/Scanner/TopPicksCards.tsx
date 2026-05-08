import { Badge } from "../shared/Badge";
import type { Setup } from "../../types";

interface TopPicksCardsProps {
  picks: Setup[];
}

export function TopPicksCards({ picks }: TopPicksCardsProps) {
  if (!picks.length) return null;
  return (
    <div className="grid gap-4 md:grid-cols-3">
      {picks.map((s) => (
        <div
          key={s.ticker + s.strategy}
          className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-700 dark:bg-slate-800"
        >
          <div className="flex items-center justify-between">
            <span className="font-semibold">{s.ticker}</span>
            <div className="flex items-center gap-2">
              <span
                className={`font-bold ${
                  (s.composite_score <= 1 ? s.composite_score * 100 : s.composite_score) >= 80
                    ? "text-green-400"
                    : (s.composite_score <= 1 ? s.composite_score * 100 : s.composite_score) >= 60
                      ? "text-yellow-400"
                      : "text-gray-400"
                }`}
              >
                {(s.composite_score <= 1 ? s.composite_score * 100 : s.composite_score).toFixed(1)}
              </span>
              <Badge variant={s.grade === "A" ? "success" : s.grade === "B" ? "default" : "warning"}>
                {s.grade}
              </Badge>
            </div>
          </div>
          <p className="mt-1 text-sm text-slate-500">{s.strategy}</p>
          <div className="mt-3 grid grid-cols-2 gap-2 text-sm">
            <span>Entry ${s.entry.toFixed(2)}</span>
            <span>Stop ${s.stop.toFixed(2)}</span>
            <span>Target ${s.target.toFixed(2)}</span>
            <span>R/R {s.risk_reward.toFixed(1)}</span>
          </div>
          <p className="mt-2 text-xs text-slate-500">{s.rationale}</p>
        </div>
      ))}
    </div>
  );
}
