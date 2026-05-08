import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip, Legend } from "recharts";
import { usePortfolioValue } from "../../hooks/usePortfolioValue";
import type { Trade } from "../../types";

const COLORS = [
  "#4ade80", "#f87171", "#60a5fa", "#fbbf24", "#a78bfa",
  "#2dd4bf", "#fb923c", "#38bdf8",
];

interface PortfolioAllocationProps {
  openTrades: Trade[];
}

export function PortfolioAllocation({ openTrades }: PortfolioAllocationProps) {
  const [totalValue, setTotalValue] = usePortfolioValue();

  const positionTotal = openTrades.reduce(
    (sum, t) => sum + Number(t.position_size || 0),
    0
  );
  const cash = Math.max(0, totalValue - positionTotal);

  const pieData = [
    ...openTrades.map((t) => ({
      name: t.ticker,
      value: Number(t.position_size || 0),
    })),
    ...(cash > 0 ? [{ name: "Cash / Unallocated", value: cash }] : []),
  ].filter((d) => d.value > 0);

  if (pieData.length === 0 && totalValue <= 0) {
    return (
      <div className="rounded-lg border border-slate-700 bg-slate-800/50 p-4">
        <h3 className="mb-4 text-lg font-semibold text-slate-200">
          Portfolio Allocation
        </h3>
        <div className="space-y-4">
          <div>
            <label className="block text-xs text-slate-500">
              Total Portfolio Value ($)
            </label>
            <input
              type="number"
              value={totalValue || ""}
              onChange={(e) => {
                const v = e.target.value === "" ? 0 : parseFloat(e.target.value);
                setTotalValue(Number.isFinite(v) ? v : 0);
              }}
              onBlur={(e) => {
                const v = e.target.value === "" ? 0 : parseFloat(e.target.value);
                if (Number.isFinite(v)) setTotalValue(v);
              }}
              placeholder="100000"
              className="mt-1 w-full max-w-xs rounded border border-slate-600 bg-slate-700 px-3 py-2 text-slate-200"
            />
          </div>
          <p className="text-sm text-slate-500">
            Enter your total portfolio value and add open trades to see allocation.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="rounded-lg border border-slate-700 bg-slate-800/50 p-4">
      <h3 className="mb-4 text-lg font-semibold text-slate-200">
        Portfolio Allocation
      </h3>
      <div className="mb-4">
        <label className="block text-xs text-slate-500">
          Total Portfolio Value ($)
        </label>
        <input
          type="number"
          value={totalValue || ""}
          onChange={(e) => {
            const v = e.target.value === "" ? 0 : parseFloat(e.target.value);
            setTotalValue(Number.isFinite(v) ? v : 0);
          }}
          onBlur={(e) => {
            const v = e.target.value === "" ? 0 : parseFloat(e.target.value);
            if (Number.isFinite(v)) setTotalValue(v);
          }}
          placeholder="100000"
          className="mt-1 w-full max-w-xs rounded border border-slate-600 bg-slate-700 px-3 py-2 text-slate-200"
        />
      </div>
      {pieData.length > 0 && totalValue > 0 ? (
        <div className="h-64 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={pieData}
                cx="50%"
                cy="50%"
                innerRadius={50}
                outerRadius={90}
                paddingAngle={2}
                dataKey="value"
                nameKey="name"
              >
                {pieData.map((_, i) => (
                  <Cell key={i} fill={COLORS[i % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip
                formatter={(value: number) => [
                  `$${value.toLocaleString()} (${totalValue > 0 ? ((value / totalValue) * 100).toFixed(1) : 0}%)`,
                  "",
                ]}
                contentStyle={{
                  backgroundColor: "#1e293b",
                  border: "1px solid #334155",
                }}
              />
              <Legend
                formatter={(value) => {
                  const item = pieData.find((d) => d.name === value);
                  const dollarValue = item?.value ?? 0;
                  return (
                    <span className="text-slate-300">
                      {value} — <span className="font-medium text-slate-200">${dollarValue.toLocaleString()}</span>
                    </span>
                  );
                }}
              />
            </PieChart>
          </ResponsiveContainer>
        </div>
      ) : (
        <p className="text-sm text-slate-500">
          Add open trades in the Journal to see allocation.
        </p>
      )}
    </div>
  );
}
