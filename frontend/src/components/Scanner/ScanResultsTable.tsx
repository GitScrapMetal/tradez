import { Badge } from "../shared/Badge";
import { Calculator, BookPlus, LineChart } from "lucide-react";
import type { Setup } from "../../types";

function scoreColorClass(score: number): string {
  const scaled = score <= 1 ? score * 100 : score;
  if (scaled >= 80) return "text-green-400 font-bold";
  if (scaled >= 60) return "text-yellow-400 font-bold";
  return "text-gray-400 font-bold";
}

interface ScanResultsTableProps {
  setups: Setup[];
  onSizeThis?: (entry: number, stop: number) => void;
  onAddToJournal?: (setup: Setup) => void;
  onChart?: (setup: Setup) => void;
}

export function ScanResultsTable({ setups, onSizeThis, onAddToJournal, onChart }: ScanResultsTableProps) {
  if (!setups.length) return <p className="text-slate-500">No setups found.</p>;
  return (
    <div className="overflow-x-auto rounded-lg border border-slate-200 dark:border-slate-700">
      <table className="min-w-full divide-y divide-slate-200 dark:divide-slate-700">
        <thead className="bg-slate-50 dark:bg-slate-800">
          <tr>
            <th className="px-4 py-2 text-left text-xs font-medium text-slate-500">Ticker</th>
            <th className="px-4 py-2 text-left text-xs font-medium text-slate-500">Strategy</th>
            <th className="px-4 py-2 text-left text-xs font-medium text-slate-500">Grade</th>
            <th className="px-4 py-2 text-right text-xs font-medium text-slate-500">Score</th>
            <th className="px-4 py-2 text-right text-xs font-medium text-slate-500">Entry</th>
            <th className="px-4 py-2 text-right text-xs font-medium text-slate-500">Stop</th>
            <th className="px-4 py-2 text-right text-xs font-medium text-slate-500">Target</th>
            <th className="px-4 py-2 text-right text-xs font-medium text-slate-500">R/R</th>
            <th className="px-4 py-2 text-right text-xs font-medium text-slate-500">RS</th>
            {(onSizeThis || onAddToJournal || onChart) && <th className="px-4 py-2 text-right text-xs font-medium text-slate-500">Actions</th>}
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-200 dark:divide-slate-700">
          {setups.map((s) => (
            <tr key={s.ticker + s.strategy} className="hover:bg-slate-50 dark:hover:bg-slate-800/50">
              <td className="px-4 py-2 font-medium">{s.ticker}</td>
              <td className="px-4 py-2">{s.strategy}</td>
              <td className="px-4 py-2">
                <Badge variant={s.grade === "A" ? "success" : s.grade === "B" ? "default" : "warning"}>
                  {s.grade}
                </Badge>
              </td>
              <td className={`px-4 py-2 text-right ${scoreColorClass(s.composite_score)}`}>
                {(s.composite_score <= 1 ? s.composite_score * 100 : s.composite_score).toFixed(1)}
              </td>
              <td className="px-4 py-2 text-right">${s.entry.toFixed(2)}</td>
              <td className="px-4 py-2 text-right">${s.stop.toFixed(2)}</td>
              <td className="px-4 py-2 text-right">${s.target.toFixed(2)}</td>
              <td className="px-4 py-2 text-right">{s.risk_reward.toFixed(1)}</td>
              <td className="px-4 py-2 text-right">{s.rs_rating}</td>
              {(onSizeThis || onAddToJournal || onChart) && (
                <td className="px-4 py-2 text-right">
                  <div className="flex justify-end gap-1">
                    {onChart && (
                      <button
                        type="button"
                        onClick={() => onChart(s)}
                        className="inline-flex items-center gap-1 rounded px-2 py-1 text-xs text-slate-400 hover:bg-slate-700 hover:text-slate-200"
                        title="View chart"
                      >
                        <LineChart className="h-4 w-4" />
                      </button>
                    )}
                    {onSizeThis && (
                      <button
                        type="button"
                        onClick={() => onSizeThis(s.entry, s.stop)}
                        className="inline-flex items-center gap-1 rounded px-2 py-1 text-xs text-slate-400 hover:bg-slate-700 hover:text-slate-200"
                        title="Size this trade"
                      >
                        <Calculator className="h-4 w-4" />
                        Size
                      </button>
                    )}
                    {onAddToJournal && (
                      <button
                        type="button"
                        onClick={() => onAddToJournal(s)}
                        className="inline-flex items-center gap-1 rounded px-2 py-1 text-xs text-slate-400 hover:bg-slate-700 hover:text-slate-200"
                        title="Add to journal"
                      >
                        <BookPlus className="h-4 w-4" />
                        Add
                      </button>
                    )}
                  </div>
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
