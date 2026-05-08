import { useQuery } from "@tanstack/react-query";
import { X } from "lucide-react";
import { getChartOhlc } from "../../api/portfolio";
import { CandlestickChart } from "./CandlestickChart";
import { LoadingSpinner } from "../shared/LoadingSpinner";

interface ChartModalProps {
  ticker: string;
  entryDate?: string;
  entryPrice?: number;
  stopPrice?: number;
  targetPrice?: number;
  onClose: () => void;
}

export function ChartModal({
  ticker,
  entryDate,
  entryPrice,
  stopPrice,
  targetPrice,
  onClose,
}: ChartModalProps) {
  const { data, isLoading, error } = useQuery({
    queryKey: ["chart-ohlc", ticker, entryDate],
    queryFn: () =>
      getChartOhlc(ticker, entryDate ? { entryDate } : { days: 30 }),
    enabled: !!ticker,
  });

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
      <div className="w-full max-w-2xl rounded-lg border border-slate-700 bg-slate-800 p-4 shadow-xl">
        <div className="flex items-center justify-between">
          <h3 className="text-lg font-semibold text-slate-200">{ticker} Chart</h3>
          <button
            type="button"
            onClick={onClose}
            className="rounded p-1 text-slate-400 hover:bg-slate-700 hover:text-slate-200"
          >
            <X className="h-5 w-5" />
          </button>
        </div>
        {isLoading && (
          <div className="flex h-64 items-center justify-center">
            <LoadingSpinner size="lg" />
          </div>
        )}
        {error && (
          <p className="py-8 text-center text-red-400">Failed to load chart</p>
        )}
        {data?.ohlc?.length ? (
          <div className="mt-4">
            <CandlestickChart
              data={data.ohlc}
              ticker={ticker}
              entryPrice={entryPrice}
              stopPrice={stopPrice}
              targetPrice={targetPrice}
              height={320}
            />
          </div>
        ) : (
          !isLoading &&
          !error && (
            <p className="py-8 text-center text-slate-500">No chart data</p>
          )
        )}
      </div>
    </div>
  );
}
