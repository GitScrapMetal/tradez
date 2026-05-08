import { usePortfolioValue } from "../../hooks/usePortfolioValue";
import { TrendingUp } from "lucide-react";

interface CumulativePoint {
  date: string;
  running_total: number;
}

interface GrowthProjectionProps {
  cumulativePnlSeries: CumulativePoint[];
  totalRealizedPnl: number;
}

/**
 * Computes implied monthly growth rate from cumulative P&L history and projects
 * portfolio value at 3, 6, 12, and 24 months.
 */
function computeProjections(
  portfolioTotal: number,
  cumulativeSeries: CumulativePoint[],
  totalRealizedPnl: number
): {
  monthlyRatePct: number | null;
  projections: { months: number; value: number }[];
  canProject: boolean;
  message: string;
} {
  const projections = [
    { months: 3, value: 0 },
    { months: 6, value: 0 },
    { months: 12, value: 0 },
    { months: 24, value: 0 },
  ];

  if (portfolioTotal <= 0) {
    return {
      monthlyRatePct: null,
      projections,
      canProject: false,
      message: "Enter your portfolio total to see projections.",
    };
  }

  if (cumulativeSeries.length < 2) {
    return {
      monthlyRatePct: null,
      projections,
      canProject: false,
      message: "Close at least 2 trades to extrapolate growth rate.",
    };
  }

  const first = cumulativeSeries[0];
  const last = cumulativeSeries[cumulativeSeries.length - 1];
  const startCapital = portfolioTotal - totalRealizedPnl;

  if (startCapital <= 0) {
    return {
      monthlyRatePct: null,
      projections,
      canProject: false,
      message: "Insufficient history to compute growth rate.",
    };
  }

  const portfolioFirst = startCapital + first.running_total;
  const portfolioLast = startCapital + last.running_total;

  if (portfolioFirst <= 0) {
    return {
      monthlyRatePct: null,
      projections,
      canProject: false,
      message: "Insufficient history to compute growth rate.",
    };
  }

  const dateFirst = new Date(first.date).getTime();
  const dateLast = new Date(last.date).getTime();
  const monthsElapsed = Math.max(0.5, (dateLast - dateFirst) / (1000 * 60 * 60 * 24 * 30.44));

  const monthlyReturn = Math.pow(portfolioLast / portfolioFirst, 1 / monthsElapsed) - 1;
  const monthlyRatePct = monthlyReturn * 100;

  for (let i = 0; i < projections.length; i++) {
    const n = projections[i].months;
    projections[i].value = portfolioTotal * Math.pow(1 + monthlyReturn, n);
  }

  return {
    monthlyRatePct,
    projections,
    canProject: true,
    message: `Based on ${monthsElapsed.toFixed(1)} months of trading history.`,
  };
}

export function GrowthProjection({
  cumulativePnlSeries,
  totalRealizedPnl,
}: GrowthProjectionProps) {
  const [portfolioTotal] = usePortfolioValue();

  const { monthlyRatePct, projections, canProject, message } = computeProjections(
    portfolioTotal,
    cumulativePnlSeries,
    totalRealizedPnl
  );

  return (
    <div className="rounded-lg border border-slate-700 bg-slate-800/50 p-4">
      <h3 className="mb-4 flex items-center gap-2 text-lg font-semibold text-slate-200">
        <TrendingUp className="h-5 w-5 text-indigo-400" />
        Growth Projection
      </h3>

      {!canProject ? (
        <p className="text-sm text-slate-500">{message}</p>
      ) : (
        <div className="space-y-4">
          <div className="flex flex-wrap items-baseline gap-4">
            <div>
              <span className="text-xs text-slate-500">Current portfolio</span>
              <p className="text-xl font-semibold text-slate-200">
                ${portfolioTotal.toLocaleString()}
              </p>
            </div>
            <div>
              <span className="text-xs text-slate-500">Implied monthly rate</span>
              <p
                className={`text-xl font-semibold ${
                  (monthlyRatePct ?? 0) >= 0 ? "text-green-400" : "text-red-400"
                }`}
              >
                {(monthlyRatePct ?? 0) >= 0 ? "+" : ""}
                {(monthlyRatePct ?? 0).toFixed(2)}%
              </p>
            </div>
          </div>
          <p className="text-xs text-slate-500">{message}</p>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            {projections.map(({ months, value }) => (
              <div
                key={months}
                className="rounded bg-slate-700/50 px-3 py-2"
              >
                <div className="text-xs text-slate-500">{months} months</div>
                <div className="font-semibold text-slate-200">
                  ${value.toLocaleString(undefined, { maximumFractionDigits: 0 })}
                </div>
              </div>
            ))}
          </div>
          <p className="text-xs text-amber-500/90">
            Projections assume past performance continues. Past performance does not guarantee future results.
          </p>
        </div>
      )}
    </div>
  );
}
