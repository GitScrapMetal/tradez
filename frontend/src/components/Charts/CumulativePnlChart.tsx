import {
  AreaChart,
  Area,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
} from "recharts";

interface DataPoint {
  date: string;
  running_total: number;
}

interface CumulativePnlChartProps {
  data: DataPoint[];
}

export function CumulativePnlChart({ data }: CumulativePnlChartProps) {
  if (!data.length) return <p className="text-slate-500">No data to chart.</p>;
  const enriched = data.map((d) => ({
    ...d,
    positive: Math.max(0, d.running_total),
    negative: Math.min(0, d.running_total),
  }));
  const hasNegative = data.some((d) => d.running_total < 0);
  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={enriched}>
          <defs>
            <linearGradient id="fillGreen" x1="0" y1="1" x2="0" y2="0">
              <stop offset="0%" stopColor="#4ade80" stopOpacity={0.3} />
              <stop offset="100%" stopColor="#4ade80" stopOpacity={0} />
            </linearGradient>
            <linearGradient id="fillRed" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#f87171" stopOpacity={0} />
              <stop offset="100%" stopColor="#f87171" stopOpacity={0.3} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
          <XAxis dataKey="date" stroke="#94a3b8" fontSize={12} />
          <YAxis stroke="#94a3b8" fontSize={12} tickFormatter={(v: number) => `$${v}`} />
          <Tooltip
            content={({ active, payload, label }) =>
              active && payload?.length ? (
                <div className="rounded border border-slate-600 bg-slate-800 px-3 py-2 text-sm">
                  <p className="text-slate-400">{label}</p>
                  <p className="font-medium text-slate-200">
                    ${Number(payload.find((p) => p.dataKey === "running_total")?.value ?? 0).toFixed(2)}
                  </p>
                </div>
              ) : null
            }
          />
          {hasNegative && (
            <ReferenceLine y={0} stroke="#64748b" strokeDasharray="3 3" />
          )}
          <Area
            type="monotone"
            dataKey="positive"
            stroke="#4ade80"
            fill="url(#fillGreen)"
            strokeWidth={2}
          />
          <Area
            type="monotone"
            dataKey="negative"
            stroke="#f87171"
            fill="url(#fillRed)"
            strokeWidth={2}
          />
          <Line
            type="monotone"
            dataKey="running_total"
            stroke="#6366f1"
            strokeWidth={2}
            dot={{ r: 3 }}
            connectNulls
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
