import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { useIntelSummary } from "../../hooks/useIntelStats";
import { generateSummary } from "../../api/intelligence";

export function WeeklySummaryCard() {
  const { data: summary } = useIntelSummary();
  const queryClient = useQueryClient();
  const [loading, setLoading] = useState(false);

  async function handleRegenerate() {
    setLoading(true);
    try {
      await generateSummary(7);
      await queryClient.invalidateQueries({ queryKey: ["intel-summary"] });
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{ background: "var(--intel-panel)", border: "1px solid var(--intel-border)",
                  borderRadius: 12, overflow: "hidden", boxShadow: "var(--intel-glow)",
                  marginBottom: 14 }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between",
                    padding: "10px 14px", background: "var(--intel-toggle-active)",
                    borderBottom: "1px solid var(--intel-border2)" }}>
        <span style={{ fontSize: "0.65rem", fontWeight: 700, letterSpacing: "0.12em",
                       textTransform: "uppercase", color: "var(--intel-accent2)" }}>
          Weekly Intelligence Summary
        </span>
        <span style={{ fontSize: "0.62rem", color: "var(--intel-text-dim2)" }}>
          {summary?.generated_at
            ? new Date(summary.generated_at).toLocaleDateString()
            : "Not yet generated"}
        </span>
      </div>
      <div style={{ padding: "12px 14px" }}>
        <p style={{ fontSize: "0.71rem", color: "var(--intel-text-dim)", lineHeight: 1.65,
                    fontStyle: "italic", margin: 0 }}>
          {summary?.summary_text ?? "No summary yet. Click Regenerate to generate one."}
        </p>
        <button
          onClick={handleRegenerate}
          disabled={loading}
          style={{
            display: "inline-block",
            marginTop: 10,
            fontSize: "0.62rem",
            color: loading ? "var(--intel-text-dim2)" : "var(--intel-accent2)",
            border: "1px solid var(--intel-border)",
            borderRadius: 5,
            padding: "4px 10px",
            cursor: loading ? "not-allowed" : "pointer",
            letterSpacing: "0.06em",
            textTransform: "uppercase",
            background: "transparent",
            transition: "background 0.2s",
          }}
        >
          {loading ? "Generating..." : "↻ Regenerate Summary"}
        </button>
      </div>
    </div>
  );
}
