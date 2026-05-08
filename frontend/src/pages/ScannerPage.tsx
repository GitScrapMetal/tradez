import { useState, useRef, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { useScanner } from "../hooks/useScanner";
import { useMarketContext, useSuggestMode } from "../hooks/useMarketMode";
import { ScanForm, DEFAULT_STATE, applyPresetToState } from "../components/Scanner/ScanForm";
import { ScanPresets, SCAN_PRESETS } from "../components/Scanner/ScanPresets";
import { ScanResultsTable } from "../components/Scanner/ScanResultsTable";
import { TopPicks } from "../components/Scanner/TopPicks";
import { PositionCalculator } from "../components/Scanner/PositionCalculator";
import { ExportForReview } from "../components/Scanner/ExportForReview";
import { TradeFromScan } from "../components/Journal/TradeFromScan";
import { ChartModal } from "../components/Charts/ChartModal";
import { MarketContextDisplay } from "../components/Market/MarketContextDisplay";
import { MarketIndicesDigest } from "../components/Market/MarketIndicesDigest";
import { MetricCard } from "../components/shared/MetricCard";
import { WisdomNugget } from "../components/shared/WisdomNugget";
import { LoadingSpinner } from "../components/shared/LoadingSpinner";
import { useToast } from "../components/shared/Toast";
import { usePortfolioValue } from "../hooks/usePortfolioValue";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { getTrades } from "../api/journal";
import type { ScanRunParams } from "../api/scan";
import type { Setup } from "../types";

export function ScannerPage() {
  const navigate = useNavigate();
  const toast = useToast();
  const queryClient = useQueryClient();
  const { runScan, isLoading, data } = useScanner();
  const { data: context, isLoading: contextLoading, error: contextError } = useMarketContext();
  const { data: suggestMode } = useSuggestMode();
  const [formState, setFormState] = useState(DEFAULT_STATE);
  const [activePreset, setActivePreset] = useState<string | null>(null);
  const [prefillEntry, setPrefillEntry] = useState<number | undefined>();
  const [prefillStop, setPrefillStop] = useState<number | undefined>();
  const [addToJournalSetup, setAddToJournalSetup] = useState<Setup | null>(null);
  const [chartSetup, setChartSetup] = useState<Setup | null>(null);
  const calculatorRef = useRef<HTMLDivElement>(null);
  const [portfolioTotal] = usePortfolioValue();
  const { data: tradesData } = useQuery({
    queryKey: ["journal-trades"],
    queryFn: getTrades,
    retry: false,
  });
  const openTrades = tradesData?.open_trades ?? [];
  const allocatedTotal = openTrades.reduce(
    (sum, t) => sum + Number(t.position_size || 0),
    0
  );
  const availableFunds =
    portfolioTotal > 0 ? Math.max(0, portfolioTotal - allocatedTotal) : null;

  const handleSizeThis = useCallback((entry: number, stop: number) => {
    setPrefillEntry(entry);
    setPrefillStop(stop);
    calculatorRef.current?.scrollIntoView({ behavior: "smooth" });
  }, []);

  const handleAddToJournalSuccess = useCallback(() => {
    queryClient.invalidateQueries({ queryKey: ["journal-trades"] });
    toast("Trade added successfully");
    navigate("/journal");
  }, [queryClient, toast, navigate]);

  const handleRunScan = useCallback(
    async (params: ScanRunParams) => {
      const result = await runScan(params);
      toast(`Scan complete — found ${result.setups.length} setups`);
      return result;
    },
    [runScan, toast]
  );

  const cash = portfolioTotal > 0 ? Math.max(0, portfolioTotal - allocatedTotal) : 0;

  return (
    <div className="space-y-8 p-6">
      <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Scanner</h1>
      {portfolioTotal > 0 && (
        <p className="text-sm text-slate-500">
          Portfolio: ${portfolioTotal.toLocaleString()} | Allocated: ${allocatedTotal.toLocaleString()} | Cash: ${cash.toLocaleString()}
        </p>
      )}
      <WisdomNugget context="scanner" refreshKey={data?.scan_stats?.found} />
      <MarketContextDisplay
        context={context}
        isLoading={contextLoading}
        error={contextError}
        suggestedReason={suggestMode?.reason}
      />
      <MarketIndicesDigest />
      <div className="space-y-3">
        <p className="text-sm text-slate-500">Presets</p>
        <ScanPresets
          activePreset={activePreset}
          onApply={(preset) => {
            setFormState(applyPresetToState(preset));
            const key = Object.entries(SCAN_PRESETS).find(([, p]) => p === preset)?.[0] ?? null;
            setActivePreset(key);
          }}
        />
      </div>
      <ScanForm
        state={formState}
        onStateChange={(s) => {
          setFormState(s);
          setActivePreset(null);
        }}
        onRun={handleRunScan}
        isLoading={isLoading}
      />
      {isLoading && (
        <div className="flex items-center gap-3 rounded-lg border border-slate-700 bg-slate-800/50 p-4">
          <LoadingSpinner size="lg" />
          <p className="text-slate-300">
            Scanning {formState.universe.replace("_", " ")} for setups…
          </p>
        </div>
      )}
      {!data && !isLoading && (
        <div className="rounded-lg border border-slate-700 bg-slate-800/30 p-8 text-center">
          <p className="text-slate-400">Run a scan to find setups</p>
          <p className="mt-2 text-sm text-slate-500">
            Pullback, Breakout, Reversal, and Failed Breakout strategies are available.
          </p>
        </div>
      )}
      {data && (
        <>
          <div className="grid gap-4 md:grid-cols-3">
            <MetricCard label="Scanned" value={data.scan_stats.scanned} />
            <MetricCard label="Found" value={data.scan_stats.found} />
            <MetricCard label="Elapsed" value={`${data.scan_stats.elapsed_seconds}s`} />
          </div>
          {(() => {
            const day = new Date().getDay(); // 0=Sun, 1=Mon, 5=Fri
            if (day === 1)
              return (
                <p className="text-sm text-yellow-500">
                  ⏰ Monday scans: weekend gaps may affect entries. Watch for gap-downs at open.
                </p>
              );
            if (day === 5)
              return (
                <p className="text-sm text-yellow-500">
                  ⏰ Friday scans: entries on Friday historically underperform. Consider waiting until Tuesday.
                </p>
              );
            return null;
          })()}
          <TopPicks
            picks={data.top_picks}
            onSizeThis={handleSizeThis}
            onAddToJournal={setAddToJournalSetup}
            onChart={setChartSetup}
          />
          <ExportForReview
            results={data.setups}
            marketContext={data.market_context}
          />
          <ScanResultsTable
            setups={data.setups}
            onSizeThis={handleSizeThis}
            onAddToJournal={setAddToJournalSetup}
            onChart={setChartSetup}
          />
        </>
      )}
      <TradeFromScan
        setup={addToJournalSetup}
        onClose={() => setAddToJournalSetup(null)}
        onSuccess={handleAddToJournalSuccess}
        availableFunds={availableFunds}
      />
      {chartSetup && (
        <ChartModal
          ticker={chartSetup.ticker}
          entryPrice={chartSetup.entry}
          stopPrice={chartSetup.stop}
          targetPrice={chartSetup.target}
          onClose={() => setChartSetup(null)}
        />
      )}
      <div ref={calculatorRef}>
        <PositionCalculator
          prefilledEntry={prefillEntry}
          prefilledStop={prefillStop}
          onPrefillClear={() => {
            setPrefillEntry(undefined);
            setPrefillStop(undefined);
          }}
        />
      </div>
    </div>
  );
}
