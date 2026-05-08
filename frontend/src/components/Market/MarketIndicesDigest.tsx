import { useQuery } from "@tanstack/react-query";
import { getMarketIndices } from "../../api/market";

export function MarketIndicesDigest() {
  const { data, isLoading, error } = useQuery({
    queryKey: ["market-indices"],
    queryFn: () => getMarketIndices(),
    retry: false,
    refetchInterval: 60000,
  });

  if (isLoading) return <div className="text-sm text-slate-500">Loading indices…</div>;
  if (error || !data?.indices?.length)
    return <div className="text-sm text-slate-500">Indices unavailable</div>;

  return (
    <div className="flex flex-wrap gap-4 rounded-lg border border-slate-700 bg-slate-800/50 p-4">
      {data.indices.map((idx) => (
        <div
          key={idx.symbol}
          className="flex flex-col rounded bg-slate-800/80 px-4 py-2"
        >
          <span className="text-xs text-slate-500">{idx.name}</span>
          {idx.price != null ? (
            <>
              <span className="text-lg font-semibold text-slate-200">
                {idx.price.toLocaleString()}
              </span>
              {idx.change != null && idx.change_pct != null && (
                <span
                  className={`text-sm ${
                    idx.change >= 0 ? "text-green-400" : "text-red-400"
                  }`}
                >
                  {idx.change >= 0 ? "+" : ""}
                  {idx.change.toFixed(2)} ({idx.change_pct >= 0 ? "+" : ""}
                  {idx.change_pct.toFixed(2)}%)
                </span>
              )}
            </>
          ) : (
            <span className="text-slate-500">—</span>
          )}
        </div>
      ))}
    </div>
  );
}
