import { useSignals } from "../../hooks/useIntelStats";
import type { SignalLogRow } from "../../types";

function VerdictBadge({ verdict }: { verdict: SignalLogRow["critic_verdict"] }) {
  if (!verdict) {
    return (
      <span style={{ fontSize: "0.58rem", fontWeight: 700, letterSpacing: "0.08em",
                     padding: "2px 7px", borderRadius: 4,
                     background: "rgba(255,255,255,0.06)", color: "rgba(255,255,255,0.4)",
                     border: "1px solid rgba(255,255,255,0.1)" }}>
        PENDING
      </span>
    );
  }
  if (verdict === "go") {
    return (
      <span style={{ fontSize: "0.58rem", fontWeight: 700, letterSpacing: "0.08em",
                     padding: "2px 7px", borderRadius: 4,
                     background: "var(--intel-go-bg)", color: "var(--intel-go-color)",
                     border: "1px solid var(--intel-go-border)" }}>
        ▲ ALERT
      </span>
    );
  }
  if (verdict === "fallback_threshold") {
    return (
      <span style={{ fontSize: "0.58rem", fontWeight: 700, letterSpacing: "0.08em",
                     padding: "2px 7px", borderRadius: 4,
                     background: "rgba(245,158,11,0.1)", color: "#fde68a",
                     border: "1px solid rgba(245,158,11,0.25)" }}>
        THRESHOLD
      </span>
    );
  }
  return (
    <span style={{ fontSize: "0.58rem", fontWeight: 700, letterSpacing: "0.08em",
                   padding: "2px 7px", borderRadius: 4,
                   background: "var(--intel-skip-bg)", color: "var(--intel-skip-color)",
                   border: "1px solid var(--intel-skip-border)" }}>
      ✕ SUPPRESSED
    </span>
  );
}

function ScoreBar({ score }: { score: number | null }) {
  const pct = score != null ? Math.max(0, Math.min(100, score)) : 0;
  const gradient = pct >= 65
    ? "var(--intel-score-high)"
    : pct >= 45
    ? "var(--intel-score-mid)"
    : "var(--intel-score-low)";

  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center",
                  gap: 3, paddingTop: 4, flexShrink: 0 }}>
      <div style={{ width: 5, borderRadius: 3,
                    background: "rgba(255,255,255,0.06)", height: 40,
                    display: "flex", alignItems: "flex-end", overflow: "hidden" }}>
        <div style={{ width: "100%", borderRadius: 3,
                      background: gradient, height: `${pct}%` }} />
      </div>
      <span style={{ fontSize: "0.58rem", color: "var(--intel-text-dim2)",
                     fontFamily: "monospace" }}>
        {score != null ? score : "—"}
      </span>
    </div>
  );
}

function PulseDot() {
  return (
    <span style={{
      display: "inline-block", width: 5, height: 5, borderRadius: "50%",
      background: "var(--intel-accent)", marginRight: 4, verticalAlign: "middle",
      animation: "pulse 1.2s ease-in-out infinite",
    }} />
  );
}

function SignalRow({ signal }: { signal: SignalLogRow }) {
  const isPending = !signal.critic_verdict;

  return (
    <div style={{ display: "grid", gridTemplateColumns: "1fr 36px", gap: 10,
                  alignItems: "start", padding: "9px 0",
                  borderBottom: "1px solid var(--intel-border2)",
                  opacity: isPending ? 0.5 : 1 }}>
      <div>
        <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 3 }}>
          <span style={{ fontSize: "0.85rem", fontWeight: 800, color: "var(--intel-text-color, #e2e8f0)",
                         fontFamily: "'SF Mono','Fira Code',monospace" }}>
            {signal.ticker}
          </span>
          <span style={{ fontSize: "0.62rem", color: "var(--intel-text-dim)" }}>
            {signal.strategy}
          </span>
          {signal.rs_percentile != null && (
            <span style={{ fontSize: "0.58rem", fontWeight: 700, letterSpacing: "0.08em",
                           padding: "2px 7px", borderRadius: 4,
                           background: "rgba(255,255,255,0.06)", color: "rgba(255,255,255,0.45)",
                           border: "1px solid rgba(255,255,255,0.1)", marginLeft: "auto" }}>
              RS {signal.rs_percentile}
            </span>
          )}
          <VerdictBadge verdict={signal.critic_verdict} />
        </div>
        <div style={{ fontSize: "0.67rem", color: "var(--intel-text-dim)",
                      fontStyle: "italic", lineHeight: 1.5, paddingLeft: 2 }}>
          {isPending ? (
            <><PulseDot />Evaluating context...</>
          ) : (
            signal.critic_reasoning ?? "No reasoning provided."
          )}
        </div>
      </div>
      <ScoreBar score={signal.critic_score} />
    </div>
  );
}

export function CriticFeed() {
  const today = new Date().toISOString().split("T")[0];
  const { data: signals = [], isLoading } = useSignals({ limit: 50, since: today });

  const panelHeaderStyle = {
    display: "flex", alignItems: "center", justifyContent: "space-between",
    padding: "10px 14px", background: "var(--intel-toggle-active)",
    borderBottom: "1px solid var(--intel-border2)",
  };

  const alerted = signals.filter((s) => s.critic_verdict === "go" || s.critic_verdict === "fallback_threshold").length;
  const suppressed = signals.filter((s) => s.critic_verdict === "suppress").length;

  return (
    <div style={{ background: "var(--intel-panel)", border: "1px solid var(--intel-border)",
                  borderRadius: 12, overflow: "hidden", boxShadow: "var(--intel-glow)" }}>
      <div style={panelHeaderStyle}>
        <div>
          <div style={{ display: "flex", gap: 5, marginBottom: 4 }}>
            {["#ef4444", "#f59e0b", "#4ade80"].map((c, i) => (
              <div key={i} style={{ width: 8, height: 8, borderRadius: "50%",
                                    background: c, opacity: 0.6 }} />
            ))}
          </div>
          <div style={{ fontSize: "0.65rem", fontWeight: 700, letterSpacing: "0.12em",
                        textTransform: "uppercase", color: "var(--intel-accent2)" }}>
            Critic Evaluation · Today
          </div>
        </div>
        <div style={{ fontSize: "0.62rem", color: "var(--intel-text-dim2)" }}>
          {signals.length} candidates · {alerted} alerted · {suppressed} suppressed
        </div>
      </div>

      <div style={{ padding: "8px 12px" }}>
        {isLoading && (
          <div style={{ fontSize: "0.72rem", color: "var(--intel-text-dim2)", padding: "16px 0" }}>
            Loading signals...
          </div>
        )}
        {!isLoading && signals.length === 0 && (
          <div style={{ fontSize: "0.72rem", color: "var(--intel-text-dim2)", padding: "16px 0" }}>
            No signals evaluated today. Next scan runs at :30 past the hour during market hours.
          </div>
        )}
        {signals.map((signal) => (
          <SignalRow key={signal.id} signal={signal} />
        ))}
      </div>

      <style>{`
        @keyframes pulse {
          0%, 100% { opacity: 0.3; transform: scale(0.9); }
          50% { opacity: 1; transform: scale(1.2); }
        }
      `}</style>
    </div>
  );
}
