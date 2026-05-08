interface MetricCardProps {
  label: string;
  value: string | number;
  subtext?: string;
  variant?: "default" | "positive" | "negative" | "warning";
}

export function MetricCard({ label, value, subtext, variant = "default" }: MetricCardProps) {
  const valueColor =
    variant === "positive"
      ? "text-green-400"
      : variant === "negative"
        ? "text-red-400"
        : variant === "warning"
          ? "text-yellow-400"
          : "text-slate-900 dark:text-white";
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-700 dark:bg-slate-800">
      <p className="text-sm font-medium text-slate-500 dark:text-slate-400">{label}</p>
      <p className={`mt-1 text-2xl font-semibold ${valueColor}`}>{value}</p>
      {subtext && <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">{subtext}</p>}
    </div>
  );
}
