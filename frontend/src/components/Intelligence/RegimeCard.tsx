import { useIntelStats } from "../../hooks/useIntelStats";

function Row({ label, value, ok }: { label: string; value: string; ok?: boolean }) {
  return (
    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center",
                  padding: "5px 0", borderBottom: "1px solid var(--intel-border2)" }}>
      <span style={{ fontSize: "0.62rem", color: "var(--intel-text-dim2)",
                     textTransform: "uppercase", letterSpacing: "0.08em" }}>
        {label}
      </span>
      <span style={{ fontSize: "0.72rem", fontWeight: 700, fontFamily: "monospace",
                     color: ok === false ? "#fde68a" : "var(--intel-accent)" }}>
        {value}
      </span>
    </div>
  );
}

export function RegimeCard() {
  const { data: stats } = useIntelStats();

  return (
    <div style={{ background: "var(--intel-panel)", border: "1px solid var(--intel-border)",
                  borderRadius: 12, overflow: "hidden", boxShadow: "var(--intel-glow)" }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between",
                    padding: "10px 14px", background: "var(--intel-toggle-active)",
                    borderBottom: "1px solid var(--intel-border2)" }}>
        <span style={{ fontSize: "0.65rem", fontWeight: 700, letterSpacing: "0.12em",
                       textTransform: "uppercase", color: "var(--intel-accent2)" }}>
          Market Regime
        </span>
        <span style={{ fontSize: "0.62rem", color: "var(--intel-text-dim2)" }}>Live</span>
      </div>
      <div style={{ padding: "12px 14px" }}>
        <Row label="Regime" value={stats?.regime ?? "—"} />
        <Row label="Mode" value={stats?.mode ?? "—"} />
        <Row label="VIX" value={stats?.vix != null ? String(stats.vix) : "—"} />
        <Row label="Critic" value="ACTIVE" />
        <div style={{ borderBottom: "none" }} />
      </div>
    </div>
  );
}
