import { useEffect, useRef } from "react";
import {
  createChart,
  ColorType,
  CandlestickSeries,
  type IChartApi,
} from "lightweight-charts";
import type { OhlcPoint } from "../../api/portfolio";

interface CandlestickChartProps {
  data: OhlcPoint[];
  ticker: string;
  entryPrice?: number;
  stopPrice?: number;
  targetPrice?: number;
  height?: number;
}

function ohlcToChartData(ohlc: OhlcPoint[]) {
  return ohlc.map((d) => ({
    time: d.date as "2024-01-15",
    open: d.open,
    high: d.high,
    low: d.low,
    close: d.close,
  }));
}

export function CandlestickChart({
  data,
  ticker,
  entryPrice,
  stopPrice,
  targetPrice,
  height = 280,
}: CandlestickChartProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const seriesRef = useRef<unknown>(null);

  useEffect(() => {
    if (!containerRef.current || !data.length) return;

    const chart = createChart(containerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: "#0f172a" },
        textColor: "#94a3b8",
      },
      grid: {
        vertLines: { color: "#334155" },
        horzLines: { color: "#334155" },
      },
      width: containerRef.current.clientWidth,
      height,
      timeScale: {
        timeVisible: true,
        secondsVisible: false,
        borderColor: "#334155",
      },
      rightPriceScale: {
        borderColor: "#334155",
        scaleMargins: { top: 0.1, bottom: 0.2 },
      },
    });

    const candlestickSeries = chart.addSeries(CandlestickSeries, {
      upColor: "#22c55e",
      downColor: "#ef4444",
      borderUpColor: "#22c55e",
      borderDownColor: "#ef4444",
    });

    const chartData = ohlcToChartData(data);
    candlestickSeries.setData(chartData);

    if (entryPrice != null && entryPrice > 0) {
      candlestickSeries.createPriceLine({
        price: entryPrice,
        color: "#60a5fa",
        lineWidth: 2,
        lineStyle: 2,
        axisLabelVisible: true,
        title: "Entry",
      });
    }
    if (stopPrice != null && stopPrice > 0) {
      candlestickSeries.createPriceLine({
        price: stopPrice,
        color: "#ef4444",
        lineWidth: 2,
        lineStyle: 2,
        axisLabelVisible: true,
        title: "Stop",
      });
    }
    if (targetPrice != null && targetPrice > 0) {
      candlestickSeries.createPriceLine({
        price: targetPrice,
        color: "#22c55e",
        lineWidth: 2,
        lineStyle: 2,
        axisLabelVisible: true,
        title: "Target",
      });
    }

    chart.timeScale().fitContent();

    chartRef.current = chart;
    seriesRef.current = candlestickSeries;

    const handleResize = () => {
      if (containerRef.current && chartRef.current) {
        chartRef.current.applyOptions({ width: containerRef.current.clientWidth });
      }
    };
    window.addEventListener("resize", handleResize);

    return () => {
      window.removeEventListener("resize", handleResize);
      chart.remove();
      chartRef.current = null;
      seriesRef.current = null;
    };
  }, [data, ticker, entryPrice, stopPrice, targetPrice, height]);

  useEffect(() => {
    const series = seriesRef.current as { setData: (d: unknown[]) => void } | null;
    if (series && data.length) {
      const chartData = ohlcToChartData(data);
      series.setData(chartData);
      chartRef.current?.timeScale().fitContent();
    }
  }, [data]);

  if (!data.length) {
    return (
      <div className="flex h-48 items-center justify-center rounded bg-slate-800/50 text-slate-500">
        No chart data for {ticker}
      </div>
    );
  }

  return (
    <div className="rounded border border-slate-700 bg-slate-900">
      <div ref={containerRef} style={{ height }} />
    </div>
  );
}
