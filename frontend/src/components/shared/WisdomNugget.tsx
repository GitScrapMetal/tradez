import { useState, useEffect } from "react";
import { Lightbulb } from "lucide-react";

/**
 * Context-specific wisdom pools. Each page draws from its own pool.
 */
const WISDOM: Record<string, string[]> = {
  scanner: [
    "Win rate of 40–50% is realistic — your edge comes from letting winners run and cutting losers fast.",
    "No volume = no follow-through. Volume confirms the move.",
    "A-grade pullbacks have the highest win rate. When in doubt, stick with pullbacks.",
    "The best trade is sometimes no trade. If the scanner finds nothing, the market is telling you to wait.",
    "RS Rating above 80 is ideal. Stocks outperforming the market tend to keep outperforming.",
    "Failed Breakout Recovery has a 50–60% win rate — weak hands are already shaken out.",
    "Reversal setups have only 30–40% win rate. Use smaller position sizes.",
    "Trade with sector strength, not against it. A rising tide lifts all boats.",
    "Tight bases (under 10%) before breakouts signal institutional accumulation.",
    "Tuesday–Thursday are the best entry days. Let Monday gaps settle, avoid Friday weekend risk.",
    "Check earnings dates before entering. Binary events are gambling, not trading.",
    "The scanner adapts to market regime — trust the process, don't override the filters.",
    "Composite score weights R/R, relative strength, momentum, volume, and strategy fit. Trust the ranking.",
    "If VIX is above 25, reduce your position sizes. The scanner does this automatically via risk multiplier.",
    "Export your setups for AI review. The fundamental check catches what technicals can't see.",
  ],
  journal: [
    "Honor your stop immediately. 'It'll come back' is the most expensive sentence in trading.",
    "Take 25% profit at +5%, another 25% at +8%, trail the rest with 1.5× ATR.",
    "Time stop: exit if no meaningful movement in 5–7 days. Dead money has opportunity cost.",
    "Once you're up 1R, move your stop to breakeven. Never let a winner turn into a loser.",
    "Journal every trade. After 30+ trades, your personal data becomes your biggest edge.",
    "Review your closed trades weekly. Look for patterns in your wins AND your losses.",
    "Stop-outs are not failures. They're the cost of doing business. The stop did its job.",
    "Never average down on a losing position. Add to winners, cut losers.",
    "If you hit your stop, don't re-enter the same ticker immediately. Wait for a fresh setup.",
    "Your best trades will feel boring. Excitement usually means you're chasing.",
  ],
  portfolio: [
    "Maximum 3–4 open positions. Concentration beyond that increases correlation risk.",
    "Stop trading for the month if you're down 6%. Capital preservation always comes first.",
    "Reduce position size after 3 consecutive losses. Protect your confidence and your capital.",
    "Profit factor above 1.5 means your system has edge. Below 1.0 means you're losing money.",
    "Win rate alone doesn't matter. A 40% win rate with 2.5:1 R/R is more profitable than 60% with 1:1.",
    "Your best strategy by win rate deserves the largest position sizes. Let the data guide you.",
    "Drawdowns of 8–12% are normal. The question is whether you stuck to your system through them.",
    "Expect 7–8 profitable months out of 12. The other 4–5 test your discipline.",
  ],
  historical: [
    "Your historical data is gold. Patterns in grade, sector, and strategy performance are your personalized edge.",
    "If one strategy consistently underperforms for you, reduce its weight or stop trading it entirely.",
    "Your best sector by average P&L tells you where your research advantage lives.",
    "Hold time analysis reveals whether you're cutting winners too early or holding losers too long.",
    "Compare your win rate by grade. If C-grade trades are consistently losing, filter them out.",
  ],
};

interface WisdomNuggetProps {
  /** Which page this nugget appears on. Determines the pool of tips. */
  context: "scanner" | "journal" | "portfolio" | "historical";
  /** Optional: refresh the nugget when this value changes (e.g., after a scan). */
  refreshKey?: string | number;
}

export function WisdomNugget({ context, refreshKey }: WisdomNuggetProps) {
  const pool = WISDOM[context] || WISDOM.scanner;
  const [index, setIndex] = useState(() => Math.floor(Math.random() * pool.length));

  // Rotate on mount and when refreshKey changes
  useEffect(() => {
    setIndex(Math.floor(Math.random() * pool.length));
  }, [refreshKey, pool.length]);

  const tip = pool[index];

  return (
    <div className="flex items-start gap-3 rounded-lg border border-indigo-900/50 bg-indigo-950/30 px-4 py-3">
      <Lightbulb className="mt-0.5 h-4 w-4 flex-shrink-0 text-indigo-400" />
      <p className="text-sm text-indigo-200/80">{tip}</p>
    </div>
  );
}
