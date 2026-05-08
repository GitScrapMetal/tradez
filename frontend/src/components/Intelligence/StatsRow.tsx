import { useIntelStats } from "../../hooks/useIntelStats";

function MetricTile({
  label, value, sub,
}: { label: string; value: string | number; sub?: string }) {
  return (
    <div
      style={{
        background: "var(--intel-panel)",
        border: "1px solid var(--intel-border)",
        borderRadius: 10,
        padding: "10px 14px",
        boxShadow: "var(--intel-glow)",
      }}
    >
      <div style={{ fontSize: "0.6rem", color: "var(--intel-text-dim2)",
                    letterSpacing: "0.1em", textTransform: "uppercase", marginBottom: 4 }}>
        {label}
      </div>
      <div style={{ fontSize: "1.15rem", fontWeight: 800, color: "var(--intel-accent)",
                    fontFamily: "'SF Mono','Fira Code',monospace" }}>
        {value}
      </div>
      {sub && (
        <div style={{ fontSize: "0.62rem", color: "var(--intel-text-dim)", marginTop: 2 }}>
          {sub}
        </div>
      )}
    </div>
  );
}

export function StatsRow() {
  const { data: stats } = useIntelStats();

  const winRate = stats?.win_rate_7d != null
    ? `${stats.win_rate_7d}%`
    : "—";

  return (
    <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 10, marginBottom: 20 }}>
      <MetricTile label="Today's Scans"  value={stats?.scans_today ?? "—"} sub="scheduled runs" />
      <MetricTile label="Alerts Fired"   value={stats?.alerts_today ?? "—"}
                  sub={`${stats?.suppressed_today ?? 0} suppressed by critic`} />
      <MetricTile label="7d Win Rate"    value={winRate} sub="alerted signals only" />
      <MetricTile label="Regime"         value={stats?.regime ?? "—"}
                  sub={`VIX ${stats?.vix ?? "—"}`} />
    </div>
  );
}
