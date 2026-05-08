import { useEffect } from "react";
import { ThemeToggle } from "../components/Intelligence/ThemeToggle";
import { StatsRow } from "../components/Intelligence/StatsRow";
import { CriticFeed } from "../components/Intelligence/CriticFeed";
import { WeeklySummaryCard } from "../components/Intelligence/WeeklySummaryCard";
import { RegimeCard } from "../components/Intelligence/RegimeCard";

export function IntelligencePage() {
  // Apply saved theme on mount
  useEffect(() => {
    const saved = localStorage.getItem("ss_intel_theme") || "intel";
    document.documentElement.setAttribute("data-theme", saved);
    return () => {
      // Reset to default theme when leaving the Intelligence page
      document.documentElement.removeAttribute("data-theme");
    };
  }, []);

  return (
    <div
      style={{
        background: "linear-gradient(160deg, var(--intel-bg) 0%, var(--intel-bg2) 100%)",
        color: "#e2e8f0",
        fontFamily: "var(--intel-font)",
        minHeight: "100vh",
        padding: 24,
        transition: "background 0.4s",
      }}
    >
      {/* Header */}
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between",
                    marginBottom: 20, paddingBottom: 14,
                    borderBottom: "1px solid var(--intel-border2)" }}>
        <div>
          <div style={{ fontSize: "0.75rem", fontWeight: 700, letterSpacing: "0.15em",
                        textTransform: "uppercase", color: "var(--intel-accent)" }}>
            Signal Intelligence
          </div>
          <div style={{ fontSize: "0.65rem", color: "var(--intel-text-dim2)", marginTop: 2,
                        letterSpacing: "0.05em" }}>
            Critic · Run Log · Performance
          </div>
        </div>
        <ThemeToggle />
      </div>

      {/* Stats row */}
      <StatsRow />

      {/* Main grid */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 340px", gap: 16 }}>
        <CriticFeed />
        <div>
          <WeeklySummaryCard />
          <RegimeCard />
        </div>
      </div>
    </div>
  );
}
