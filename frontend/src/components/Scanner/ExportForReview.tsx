import { useState } from "react";
import { useToast } from "../shared/Toast";
import { usePortfolioValue } from "../../hooks/usePortfolioValue";
import type { Setup } from "../../types";
import type { MarketContext } from "../../types";

function buildExportMarkdown(
  results: Setup[],
  marketContext: MarketContext,
  accountSize: number,
  riskPct: number
): string {
  const today = new Date().toLocaleDateString("en-US", {
    weekday: "long",
    year: "numeric",
    month: "long",
    day: "numeric",
  });
  const dollarRisk = accountSize * (riskPct / 100);

  const sorted = [...results].sort(
    (a, b) => b.composite_score - a.composite_score
  );

  const setupLines = sorted
    .map((s, i) => {
      const score = s.composite_score <= 1 ? s.composite_score * 100 : s.composite_score;
      const riskPerShare = (s.entry - s.stop).toFixed(2);
      const riskPctVal = s.risk_pct ?? 0;
      const momentum = s.momentum_score ?? 50;
      return `${i + 1}. **${s.ticker}** — ${s.strategy} | Grade ${s.grade} | Score ${score.toFixed(1)}
   Entry $${s.entry.toFixed(2)} / Stop $${s.stop.toFixed(2)} / Target $${s.target.toFixed(2)}
   R/R ${s.risk_reward.toFixed(1)}:1 | Risk ${riskPctVal.toFixed(1)}% ($${riskPerShare}/share) | RS ${s.rs_rating} | Momentum ${momentum.toFixed(0)}`;
    })
    .join("\n\n");

  const breadthPct = (marketContext.breadth * 100).toFixed(0);

  return `## SwingScanner Results — ${today} | Market: ${marketContext.regime} | VIX: ${marketContext.vix.toFixed(1)}

### Context
These are swing trade setups targeting **7–10 day holding periods**. Entry is at today's price levels. Exits are mechanical: stop loss or target hit, whichever comes first. The scanner uses technical analysis (relative strength, momentum, support/resistance) but has no awareness of fundamentals or news.

### Market Context
- Regime: ${marketContext.regime} | SPY vs 50MA: ${marketContext.spy_vs_50ma >= 0 ? "+" : ""}${marketContext.spy_vs_50ma.toFixed(1)}% | Breadth: ${breadthPct}% | Risk Mult: ${marketContext.risk_multiplier.toFixed(1)}x
- VIX: ${marketContext.vix.toFixed(1)}

### Setups (${sorted.length} found, sorted by composite score)

${setupLines}

### Review Instructions
These setups are from a technical swing trade scanner. I need you to act as a fundamental/news validation layer. For each ticker:

1. **Search for recent news** from the last 72 hours and flag anything that could move the stock ±3% or more within the next 10 trading days.

2. **Check for disqualifiers within the 10-day hold window:**
   - Earnings date within 10 trading days (hard disqualify)
   - Ex-dividend date within 5 trading days (distorts price action)
   - FDA decisions, product launches, or legal rulings expected
   - Options expiration pinning risk (monthly opex week)
   - Conference presentations or investor days scheduled

3. **Check sector/macro headwinds:**
   - Is the sector under rotation pressure right now?
   - Any macro events in the next 10 days that disproportionately affect this name? (Fed meetings, CPI, jobs report, tariffs)
   - Is the stock moving with a basket/ETF or on its own merit?

4. **Evaluate the technical setup in context:**
   - Does the news flow support or contradict the technical pattern?
   - Is volume behavior consistent with the strategy type?
   - Any red flags like insider selling, analyst downgrades, or unusual options activity in the last week?

After reviewing all setups, give me:
- **Conviction score (1-10) for each setup** where: 1-3 = fundamental headwinds contradict the technical setup, 4-5 = neutral/no strong opinion, 6-7 = fundamentals support the technical picture, 8-10 = strong fundamental tailwind reinforcing the setup
- **Your top 1–2 picks** with reasoning (or none if nothing looks clean)
- **Any hard passes** with the specific disqualifier
- **"Wait" recommendation** if the overall setup quality is poor or macro risk is elevated for the next 10 days

Format each setup's review as:
**TICKER** — Conviction: X/10
[reasoning in 2-3 sentences]

Portfolio: $${accountSize.toLocaleString()} | Max risk per trade: ${riskPct}% ($${dollarRisk.toFixed(0)})
Provide position sizing for your picks using: Shares = $${dollarRisk.toFixed(0)} ÷ (Entry − Stop)`;
}

const STORAGE_RISK = "swingscanner_risk_pct";

function getRiskPct(): number {
  try {
    const r = localStorage.getItem(STORAGE_RISK);
    return r ? Number(r) : 2;
  } catch {
    return 2;
  }
}

interface ExportForReviewProps {
  results: Setup[];
  marketContext: MarketContext | null | undefined;
  portfolioTotal?: number;
  riskPct?: number;
}

export function ExportForReview({
  results,
  marketContext,
  portfolioTotal: propPortfolio,
  riskPct: propRisk,
}: ExportForReviewProps) {
  const [copied, setCopied] = useState(false);
  const toast = useToast();
  const [portfolioTotal] = usePortfolioValue();

  if (!results.length || !marketContext) return null;

  const effectivePortfolio = (propPortfolio ?? portfolioTotal) > 0 ? (propPortfolio ?? portfolioTotal) : 25000;
  const effectiveRisk = propRisk ?? getRiskPct();
  const markdown = buildExportMarkdown(
    results,
    marketContext,
    effectivePortfolio,
    effectiveRisk
  );

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(markdown);
      setCopied(true);
      toast("Copied to clipboard — paste into Claude for review.");
      setTimeout(() => setCopied(false), 3000);
    } catch {
      const textarea = document.createElement("textarea");
      textarea.value = markdown;
      document.body.appendChild(textarea);
      textarea.select();
      document.execCommand("copy");
      document.body.removeChild(textarea);
      setCopied(true);
      toast("Copied to clipboard — paste into Claude for review.");
      setTimeout(() => setCopied(false), 3000);
    }
  };

  const handleDownload = () => {
    const date = new Date().toISOString().split("T")[0];
    const blob = new Blob([markdown], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `SwingScan_${date}.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="flex flex-wrap items-center gap-3">
      <button
        type="button"
        onClick={handleCopy}
        className={`flex items-center gap-2 rounded-lg px-4 py-2 font-medium transition-all ${
          copied
            ? "bg-green-600 text-white"
            : "bg-blue-600 text-white hover:bg-blue-500"
        }`}
      >
        {copied ? "✅ Copied!" : "📋 Export for AI Review"}
      </button>
      <button
        type="button"
        onClick={handleDownload}
        className="flex items-center gap-2 rounded-lg border border-slate-600 px-3 py-2 text-sm text-slate-400 transition-all hover:border-slate-500 hover:text-slate-200"
      >
        💾 Download .md
      </button>
    </div>
  );
}
