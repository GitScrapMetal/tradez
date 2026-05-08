import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
} from "recharts";

interface OhlcPoint {
  date: string;
  close: number;
}

interface PositionChartProps {
  ohlc: OhlcPoint[];
  entryPrice?: number;
  stopPrice?: number;
  targetPrice?: number;
}

export function PositionChart({ ohlc, entryPrice, stopPrice, targetPrice }: PositionChartProps) {
  if (!ohlc.length) return <p className="text-slate-500">No price data.</p>;
  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={ohlc}>
          <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
          <XAxis dataKey="date" stroke="#94a3b8" fontSize={12} />
          <YAxis stroke="#94a3b8" fontSize={12} tickFormatter={(v: number) => `$${v}`} />
          <Tooltip
            formatter={(value: number) => [`$${value.toFixed(2)}`, "Close"]}
            contentStyle={{ backgroundColor: "#1e293b", border: "1px solid #334155" }}
          />
          <Line type="monotone" dataKey="close" stroke="#6366f1" strokeWidth={2} dot={{ r: 2 }} />
          {entryPrice && (
            <ReferenceLine y={entryPrice} stroke="#94a3b8" strokeDasharray="3 3" label="Entry" />
          )}
          {stopPrice && (
            <ReferenceLine y={stopPrice} stroke="#ef4444" strokeDasharray="3 3" label="Stop" />
          )}
          {targetPrice && (
            <ReferenceLine y={targetPrice} stroke="#22c55e" strokeDasharray="3 3" label="Target" />
          )}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
