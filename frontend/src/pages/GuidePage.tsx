import { useState } from "react";
import { ChevronDown, ChevronRight, Target, TrendingUp, BarChart3, Shield, Lightbulb, AlertTriangle, CheckCircle, BookOpen, DollarSign, Zap } from "lucide-react";

interface SectionProps {
  title: string;
  icon: React.ReactNode;
  children: React.ReactNode;
  defaultOpen?: boolean;
}

function Section({ title, icon, children, defaultOpen = false }: SectionProps) {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <div className="rounded-lg border border-slate-700 bg-slate-800/50">
      <button
        type="button"
        onClick={() => setOpen(!open)}
        className="flex w-full items-center gap-3 px-5 py-4 text-left font-semibold text-slate-100 hover:bg-slate-800/80 transition-colors"
      >
        {icon}
        <span className="flex-1">{title}</span>
        {open ? <ChevronDown className="h-4 w-4 text-slate-400" /> : <ChevronRight className="h-4 w-4 text-slate-400" />}
      </button>
      {open && <div className="border-t border-slate-700 px-5 py-4 text-slate-300 text-sm leading-relaxed space-y-4">{children}</div>}
    </div>
  );
}

function Term({ word, children }: { word: string; children: React.ReactNode }) {
  return (
    <div className="py-2">
      <span className="font-semibold text-indigo-300">{word}</span>
      <span className="text-slate-400 ml-2">—</span>
      <span className="ml-2">{children}</span>
    </div>
  );
}

export function GuidePage() {
  return (
    <div className="space-y-4 p-6 max-w-4xl mx-auto">
      <h1 className="text-2xl font-bold text-white">Trading Guide</h1>
      <p className="text-slate-400">
        Your complete reference for using SwingScanner, understanding setups, and managing risk.
        Everything here is built from real trading principles — no theory without practice.
      </p>

      {/* ========== STRATEGY DEFINITIONS ========== */}
      <Section title="Strategy Definitions" icon={<Target className="h-5 w-5 text-indigo-400" />} defaultOpen={true}>
        <div className="space-y-5">
          <div>
            <h4 className="font-semibold text-green-400 mb-1">Pullback Strategy</h4>
            <p>A strong trending stock pulls back to a support level (20 EMA or 50 MA). You're buying the dip in an uptrend — the highest-probability swing trade setup.</p>
            <div className="mt-2 grid grid-cols-2 gap-2 text-xs">
              <div><span className="text-slate-500">Best market:</span> Bull</div>
              <div><span className="text-slate-500">Win rate:</span> 45–55%</div>
              <div><span className="text-slate-500">Typical R/R:</span> 1.5–3:1</div>
              <div><span className="text-slate-500">Hold time:</span> 5–10 days</div>
            </div>
            <p className="mt-2 text-slate-400 text-xs italic">Key: Wait for the stock to actually touch or approach support. Don't anticipate. Declining volume during the pullback is ideal — it means sellers are exhausted.</p>
          </div>

          <div>
            <h4 className="font-semibold text-blue-400 mb-1">Breakout Strategy</h4>
            <p>Stock breaks above a defined resistance level on above-average volume. You're buying strength as the stock enters new territory.</p>
            <div className="mt-2 grid grid-cols-2 gap-2 text-xs">
              <div><span className="text-slate-500">Best market:</span> Strong Bull</div>
              <div><span className="text-slate-500">Win rate:</span> 35–45%</div>
              <div><span className="text-slate-500">Typical R/R:</span> 2–4:1</div>
              <div><span className="text-slate-500">Hold time:</span> 5–12 days</div>
            </div>
            <p className="mt-2 text-slate-400 text-xs italic">Key: Volume surge is critical — you want 1.5x+ average volume on the breakout day. Without volume, most breakouts fail. A tight base (&lt;10% range) before the breakout increases odds significantly.</p>
          </div>

          <div>
            <h4 className="font-semibold text-yellow-400 mb-1">Failed Breakout Recovery</h4>
            <p>A stock fails its initial breakout attempt, pulls back 5–15%, then attempts again. The second attempt often succeeds because weak hands have already been shaken out.</p>
            <div className="mt-2 grid grid-cols-2 gap-2 text-xs">
              <div><span className="text-slate-500">Best market:</span> Any</div>
              <div><span className="text-slate-500">Win rate:</span> 50–60%</div>
              <div><span className="text-slate-500">Typical R/R:</span> 1.5–2.5:1</div>
              <div><span className="text-slate-500">Hold time:</span> 5–10 days</div>
            </div>
            <p className="mt-2 text-slate-400 text-xs italic">Key: This is the hidden gem strategy. Highest win rate because the first failed attempt flushes out impatient traders. Look for the recovery to happen on increasing volume.</p>
          </div>

          <div>
            <h4 className="font-semibold text-red-400 mb-1">Reversal Strategy</h4>
            <p>An oversold stock bounces off major support. You're catching a falling knife — higher risk, but potentially high reward if timed correctly.</p>
            <div className="mt-2 grid grid-cols-2 gap-2 text-xs">
              <div><span className="text-slate-500">Best market:</span> Bear / Corrections</div>
              <div><span className="text-slate-500">Win rate:</span> 30–40%</div>
              <div><span className="text-slate-500">Typical R/R:</span> 2–4:1</div>
              <div><span className="text-slate-500">Hold time:</span> 3–7 days</div>
            </div>
            <p className="mt-2 text-slate-400 text-xs italic">Key: Use smaller position sizes (50–75% normal). RSI below 30 with signs of recovery is the trigger. Clear accumulation (volume on up days exceeding volume on down days) confirms the setup.</p>
          </div>
        </div>
      </Section>

      {/* ========== KEY METRICS GLOSSARY ========== */}
      <Section title="Key Metrics Glossary" icon={<BookOpen className="h-5 w-5 text-indigo-400" />}>
        <div className="space-y-1 divide-y divide-slate-700/50">
          <Term word="Composite Score">A weighted blend of R/R ratio, relative strength, momentum, strategy fit, grade, volume confirmation, and market intel. Ranges from 0 to 1.0 (displayed as 0–100). Higher is better. The scanner sorts by this score.</Term>
          <Term word="Grade (A/B/C)">A = strong setup with R/R ≥ 2 and sector outperformance. B = solid setup meeting most criteria. C = marginal setup, usually lower R/R or weaker relative strength. Focus on A and B grades unless you're in "Maximum Opportunities" mode.</Term>
          <Term word="RS Rating (Relative Strength)">How the stock performs vs. SPY over the past 63 days. Shown as a percentile (0–99). RS of 80 means the stock outperformed 80% of the scanned universe. Above 70 is strong. Below 40 is weak.</Term>
          <Term word="Momentum Score (0–100)">Combines 20-day price change, 63-day price change, and volume-weighted momentum. Above 60 = strong upward trend. 30–60 = moderate. Below 30 = weak or declining.</Term>
          <Term word="Risk/Reward (R/R)">Potential profit divided by potential loss. R/R of 2.5:1 means you stand to make $2.50 for every $1 you risk. Minimum 1.5:1 for any trade, prefer 2.0:1+.</Term>
          <Term word="Risk %">The distance from entry to stop as a percentage of entry price. Wider stops = more risk per share but fewer noise stop-outs. 2–5% is ideal for swings.</Term>
          <Term word="Base Tightness (%)">The high-to-low range over 20 days as a percentage. Under 10% is a very tight base (ideal for breakouts). 10–20% is normal. Over 25% suggests the stock is too volatile for a clean setup.</Term>
          <Term word="Float Turnover (%)">Daily volume divided by float (shares available to trade). Above 1% = high institutional interest. Below 0.3% = low liquidity, wider spreads, harder to exit.</Term>
          <Term word="VIX">The CBOE Volatility Index — measures expected 30-day S&P 500 volatility. Below 15 = calm. 15–20 = normal. 20–30 = elevated fear. Above 30 = panic. Higher VIX = wider stops needed, smaller positions.</Term>
          <Term word="Market Regime">BULL = SPY above 50MA, breadth strong. BEAR = SPY below 50MA, breadth weak. NEUTRAL = mixed signals. CHOPPY = rapid regime changes, no clear trend. The scanner adjusts strategy weights and position sizing based on regime.</Term>
          <Term word="Breadth">Where the current price sits within the 20-day range. 80% = near the highs. 20% = near the lows. Gives a quick read on short-term overbought/oversold.</Term>
          <Term word="Risk Multiplier">Scanner-computed factor (0.5x–1.5x) applied to position sizes based on regime + VIX. In a bear market with elevated VIX, the multiplier shrinks positions automatically.</Term>
          <Term word="Confidence Score">Probability-informed estimate (5–95) of how likely the setup is to work, based on strategy type, market regime, sector rank, RS, VIX, gap risk, and setup age. Not a guarantee — think of it as a weather forecast.</Term>
          <Term word="Trailing Stop">A stop that moves UP as the trade moves in your favor. At 1R gain, it moves to breakeven. At 2R, to +1R. At 3R, to +2R. Protects profits while letting winners run.</Term>
          <Term word="R-Multiple">How many times your initial risk (R) the trade has moved. If you risked $2/share and you're up $4/share, you're at 2R. Used to determine trailing stop levels.</Term>
        </div>
      </Section>

      {/* ========== POSITION SIZING ========== */}
      <Section title="Position Sizing" icon={<DollarSign className="h-5 w-5 text-indigo-400" />}>
        <div className="space-y-3">
          <p>The formula is simple but non-negotiable:</p>
          <div className="rounded bg-slate-900 p-4 font-mono text-sm text-green-400">
            Shares = (Account × Risk%) ÷ (Entry − Stop)<br /><br />
            <span className="text-slate-500">Example:</span><br />
            $25,000 × 2% = $500 max risk<br />
            Entry $113.34, Stop $110.74 = $2.60 risk/share<br />
            $500 ÷ $2.60 = 192 shares<br />
            Position = 192 × $113.34 = <span className="text-white">$21,761</span>
          </div>
          <p><span className="text-yellow-400 font-semibold">Critical rules:</span></p>
          <ul className="space-y-1 text-sm">
            <li>• Never risk more than <span className="text-white font-semibold">2% of your account</span> on a single trade</li>
            <li>• Maximum 3–4 open positions at any time (6–8% total portfolio risk)</li>
            <li>• In BEAR or CHOPPY markets, cut position size to 50–75% of normal</li>
            <li>• If position exceeds 90% of account, you're concentrated — reduce</li>
            <li>• Start with half position, add the other half only on confirmation</li>
          </ul>
        </div>
      </Section>

      {/* ========== TRADE MANAGEMENT ========== */}
      <Section title="Trade Management: Entries & Exits" icon={<TrendingUp className="h-5 w-5 text-indigo-400" />}>
        <div className="space-y-4">
          <div>
            <h4 className="font-semibold text-green-400 mb-2">Entry Rules</h4>
            <ul className="space-y-1 text-sm">
              <li>• Let opening volatility settle — enter after <span className="text-white">10:30 AM ET</span></li>
              <li>• Use <span className="text-white">limit orders</span> near support/resistance, not market orders</li>
              <li>• Start with half position, add on confirmation of direction</li>
              <li>• Never chase more than 1% above the scanner's entry price</li>
              <li>• Best entry days: <span className="text-white">Tuesday–Thursday</span>. Avoid Friday (weekend gap risk) and Monday (overnight gaps)</li>
            </ul>
          </div>
          <div>
            <h4 className="font-semibold text-red-400 mb-2">Exit Rules</h4>
            <ul className="space-y-1 text-sm">
              <li>• <span className="text-white">Stop loss:</span> Honor immediately, no exceptions, no "just a bit more"</li>
              <li>• <span className="text-white">Profit taking:</span> Sell 25% at +5%, another 25% at +8%, trail the rest with 1.5× ATR</li>
              <li>• <span className="text-white">Time stop:</span> Exit if no meaningful movement in 5–7 days</li>
              <li>• <span className="text-white">Market stop:</span> Exit all positions if SPY breaks below 50-day MA sharply</li>
              <li>• <span className="text-white">Trailing stop:</span> Once up 1R, move stop to breakeven. At 2R, trail to +1R. At 3R, trail to +2R</li>
            </ul>
          </div>
        </div>
      </Section>

      {/* ========== RISK MANAGEMENT ========== */}
      <Section title="Risk Management" icon={<Shield className="h-5 w-5 text-indigo-400" />}>
        <div className="space-y-4">
          <div>
            <h4 className="font-semibold text-yellow-400 mb-2">Position Limits</h4>
            <ul className="space-y-1 text-sm">
              <li>• Maximum 3–4 open positions at any time</li>
              <li>• Maximum 6–8% total portfolio risk at any time</li>
              <li>• No more than 2% risk per individual trade</li>
              <li>• Scale down in choppy markets or when VIX {'>'} 25</li>
            </ul>
          </div>
          <div>
            <h4 className="font-semibold text-red-400 mb-2">Drawdown Protocols</h4>
            <ul className="space-y-1 text-sm">
              <li>• <span className="text-white">Down 6% for the month:</span> Stop trading for the rest of the month. Capital preservation first.</li>
              <li>• <span className="text-white">3 consecutive losses:</span> Cut position sizes in half until you get a winner.</li>
              <li>• <span className="text-white">2 losses in one day:</span> Walk away. No revenge trading.</li>
              <li>• <span className="text-white">Earning back losses:</span> Never increase size to "make it back." That's how accounts blow up.</li>
            </ul>
          </div>
          <div>
            <h4 className="font-semibold text-blue-400 mb-2">Earnings & Events</h4>
            <ul className="space-y-1 text-sm">
              <li>• <span className="text-white">Never hold through earnings.</span> Exit 2–3 days before. Binary events are gambling, not trading.</li>
              <li>• Watch for ex-dividend dates within 5 days — distorts price action.</li>
              <li>• Fed meetings, CPI reports, and jobs numbers can move the entire market. Be aware of the calendar.</li>
              <li>• Monthly options expiration (3rd Friday) creates pinning effects on heavily-traded names.</li>
            </ul>
          </div>
        </div>
      </Section>

      {/* ========== REALISTIC EXPECTATIONS ========== */}
      <Section title="Realistic Expectations" icon={<BarChart3 className="h-5 w-5 text-indigo-400" />}>
        <div className="space-y-3">
          <p>Swing trading is not a get-rich-quick scheme. Here's what consistent, disciplined execution actually produces:</p>
          <div className="grid grid-cols-2 gap-3 text-sm">
            <div className="rounded bg-slate-900 p-3">
              <div className="text-xs text-slate-500">Win Rate</div>
              <div className="text-lg font-bold text-white">40–55%</div>
              <div className="text-xs text-slate-400">Yes, you'll lose nearly half your trades. Your edge comes from winners being bigger than losers.</div>
            </div>
            <div className="rounded bg-slate-900 p-3">
              <div className="text-xs text-slate-500">Average Win / Loss</div>
              <div className="text-lg font-bold text-white">7–10% / 3–4%</div>
              <div className="text-xs text-slate-400">Profit factor of ~2x means winners are roughly double the size of losers.</div>
            </div>
            <div className="rounded bg-slate-900 p-3">
              <div className="text-xs text-slate-500">Monthly Return</div>
              <div className="text-lg font-bold text-white">2–5%</div>
              <div className="text-xs text-slate-400">In good months. Some months will be flat or negative. That's normal.</div>
            </div>
            <div className="rounded bg-slate-900 p-3">
              <div className="text-xs text-slate-500">Normal Drawdowns</div>
              <div className="text-lg font-bold text-white">8–12%</div>
              <div className="text-xs text-slate-400">Expect drawdowns. Plan for them. They test your discipline, not your strategy.</div>
            </div>
          </div>
          <p className="text-xs text-slate-500 mt-2">Profitable months: expect 7–8 out of 12. The other 4–5 are where your risk management earns its keep.</p>
        </div>
      </Section>

      {/* ========== COMMON MISTAKES ========== */}
      <Section title="Common Mistakes to Avoid" icon={<AlertTriangle className="h-5 w-5 text-indigo-400" />}>
        <div className="space-y-2 text-sm">
          <div className="flex gap-2"><span className="text-red-400 font-bold">1.</span> <span><span className="text-white font-semibold">Overtrading.</span> Quality over quantity. Two A-grade setups beat ten B-grade setups. Not every scan day produces a trade — and that's fine.</span></div>
          <div className="flex gap-2"><span className="text-red-400 font-bold">2.</span> <span><span className="text-white font-semibold">Ignoring stops.</span> "It'll come back" is the most expensive sentence in trading. Honor your stop immediately. No exceptions.</span></div>
          <div className="flex gap-2"><span className="text-red-400 font-bold">3.</span> <span><span className="text-white font-semibold">Position too large.</span> Start small, earn the right to size up. If a single trade makes you anxious, the position is too big.</span></div>
          <div className="flex gap-2"><span className="text-red-400 font-bold">4.</span> <span><span className="text-white font-semibold">Chasing entries.</span> If you missed the entry by more than 1%, wait for the next setup. There's always another trade.</span></div>
          <div className="flex gap-2"><span className="text-red-400 font-bold">5.</span> <span><span className="text-white font-semibold">Holding through earnings.</span> Binary events are gambling, not trading. Exit 2–3 days before the report.</span></div>
          <div className="flex gap-2"><span className="text-red-400 font-bold">6.</span> <span><span className="text-white font-semibold">Fighting the market.</span> When SPY is below its 50-day MA and VIX is elevated, the odds are against long setups. Respect the regime.</span></div>
          <div className="flex gap-2"><span className="text-red-400 font-bold">7.</span> <span><span className="text-white font-semibold">Not taking profits.</span> Greed kills returns. Take 25% off at +5%, another 25% at +8%. Let the rest ride with a trailing stop.</span></div>
          <div className="flex gap-2"><span className="text-red-400 font-bold">8.</span> <span><span className="text-white font-semibold">Revenge trading.</span> After 2 losses in a day, walk away. Your judgment is compromised and you'll make worse decisions.</span></div>
        </div>
      </Section>

      {/* ========== GETTING STARTED ========== */}
      <Section title="Getting Started Checklist" icon={<CheckCircle className="h-5 w-5 text-indigo-400" />}>
        <div className="space-y-2 text-sm">
          <div className="flex gap-2"><span className="text-green-400">✅</span> Paper trade for 2–4 weeks first. Track every trade as if it were real money.</div>
          <div className="flex gap-2"><span className="text-green-400">✅</span> Start with $10K minimum ($25K+ preferred for PDT rule compliance).</div>
          <div className="flex gap-2"><span className="text-green-400">✅</span> Use only 25% of normal position size for your first 10 real trades.</div>
          <div className="flex gap-2"><span className="text-green-400">✅</span> Focus on the Pullback strategy first — highest win rate, most forgiving.</div>
          <div className="flex gap-2"><span className="text-green-400">✅</span> Keep a detailed journal. Review every trade weekly. Look for patterns in your wins and losses.</div>
          <div className="flex gap-2"><span className="text-green-400">✅</span> Set a maximum monthly loss limit (6% of account) and honor it.</div>
          <div className="flex gap-2"><span className="text-green-400">✅</span> Never average down on losers. Add to winners only.</div>
          <div className="flex gap-2"><span className="text-green-400">✅</span> Export setups for AI review before placing trades. The fundamental check catches what the scanner can't see.</div>
        </div>
      </Section>

      {/* ========== THE PATH TO CONSISTENCY ========== */}
      <Section title="The Path to Consistency" icon={<Zap className="h-5 w-5 text-indigo-400" />}>
        <div className="space-y-3 text-sm">
          <div className="grid gap-2">
            <div className="rounded bg-slate-900 p-3 flex gap-3 items-start">
              <span className="text-indigo-400 font-bold text-lg">1</span>
              <div><span className="text-white font-semibold">Weeks 1–2:</span> Paper trade every signal. Track results in the journal. Don't risk real money yet.</div>
            </div>
            <div className="rounded bg-slate-900 p-3 flex gap-3 items-start">
              <span className="text-indigo-400 font-bold text-lg">2</span>
              <div><span className="text-white font-semibold">Weeks 3–4:</span> Trade with 1 share live to feel real emotions. The psychological difference between paper and real money is enormous.</div>
            </div>
            <div className="rounded bg-slate-900 p-3 flex gap-3 items-start">
              <span className="text-indigo-400 font-bold text-lg">3</span>
              <div><span className="text-white font-semibold">Month 2:</span> Trade at 25% of normal position size. Focus on execution, not profits.</div>
            </div>
            <div className="rounded bg-slate-900 p-3 flex gap-3 items-start">
              <span className="text-indigo-400 font-bold text-lg">4</span>
              <div><span className="text-white font-semibold">Month 3:</span> If profitable, scale to 50% size. If not, stay at 25% and review your journal for pattern errors.</div>
            </div>
            <div className="rounded bg-slate-900 p-3 flex gap-3 items-start">
              <span className="text-indigo-400 font-bold text-lg">5</span>
              <div><span className="text-white font-semibold">Month 4+:</span> Full size on A-grade setups. Half size on B-grade. Skip C-grade unless you have a specific thesis.</div>
            </div>
          </div>
          <div className="rounded bg-indigo-900/30 border border-indigo-800 p-3 mt-2">
            <p className="font-semibold text-indigo-300">Daily Routine (30 minutes)</p>
            <ul className="mt-1 space-y-1 text-slate-300 text-xs">
              <li>1. Check market regime — 5 min</li>
              <li>2. Run scanner — 10 min</li>
              <li>3. Analyze top 3 setups, export for AI review — 10 min</li>
              <li>4. Set limit orders and alerts. Don't watch all day — 5 min</li>
              <li>5. Journal every trade at close</li>
            </ul>
          </div>
        </div>
      </Section>

      {/* ========== PRO TIPS ========== */}
      <Section title="Pro Tips" icon={<Lightbulb className="h-5 w-5 text-indigo-400" />}>
        <div className="space-y-2 text-sm">
          <div>• <span className="text-white font-semibold">Best days:</span> Tuesday–Thursday. Monday has gap risk from weekends. Friday has selling pressure and weekend hold risk.</div>
          <div>• <span className="text-white font-semibold">Best hours:</span> 10:30 AM – 3:00 PM ET. Let opening volatility settle. Avoid the last 15 minutes (closing auction noise).</div>
          <div>• <span className="text-white font-semibold">Best months:</span> November–April historically stronger ("sell in May and go away" has statistical basis).</div>
          <div>• <span className="text-white font-semibold">Volume tells the truth.</span> No volume = no follow-through. A breakout without volume is a trap. A pullback on declining volume is healthy.</div>
          <div>• <span className="text-white font-semibold">Trade with sector strength.</span> A mediocre stock in a strong sector often outperforms a great stock in a weak sector.</div>
          <div>• <span className="text-white font-semibold">The market pays for patience.</span> Good setups come to those who wait. Not every day produces a trade — and the days you sit out are often your most profitable decisions.</div>
          <div>• <span className="text-white font-semibold">Your journal is your edge.</span> After 30+ trades, your personal data (win rate by strategy, best hold times, worst sectors) is more valuable than any indicator.</div>
        </div>
      </Section>

      <p className="text-center text-xs text-slate-600 pt-4 pb-8">
        Remember: this scanner finds opportunities. Your discipline and risk management determine profitability.
      </p>
    </div>
  );
}
