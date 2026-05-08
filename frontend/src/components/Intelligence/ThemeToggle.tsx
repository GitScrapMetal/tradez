import { useEffect, useState } from "react";

type Theme = "intel" | "tank" | "tide";
const STORAGE_KEY = "ss_intel_theme";

const THEMES: { id: Theme; label: string; dotColor: string }[] = [
  { id: "intel", label: "Intel", dotColor: "#4ade80" },
  { id: "tank",  label: "Tank",  dotColor: "#38bdf8" },
  { id: "tide",  label: "Tide",  dotColor: "#a78bfa" },
];

export function ThemeToggle() {
  const [theme, setTheme] = useState<Theme>(
    () => (localStorage.getItem(STORAGE_KEY) as Theme) || "intel"
  );

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem(STORAGE_KEY, theme);
  }, [theme]);

  return (
    <div
      style={{
        display: "flex",
        gap: 6,
        background: "rgba(255,255,255,0.03)",
        border: "1px solid var(--intel-border2)",
        borderRadius: 8,
        padding: 4,
      }}
    >
      {THEMES.map((t) => (
        <button
          key={t.id}
          onClick={() => setTheme(t.id)}
          style={{
            display: "flex",
            alignItems: "center",
            gap: 5,
            padding: "5px 10px",
            borderRadius: 5,
            border: theme === t.id
              ? "1px solid var(--intel-toggle-active-border)"
              : "1px solid transparent",
            background: theme === t.id ? "var(--intel-toggle-active)" : "transparent",
            color: theme === t.id ? "var(--intel-accent)" : "rgba(255,255,255,0.4)",
            fontSize: "0.65rem",
            fontWeight: 700,
            letterSpacing: "0.08em",
            textTransform: "uppercase",
            cursor: "pointer",
            transition: "all 0.2s",
          }}
        >
          <span
            style={{
              width: 7,
              height: 7,
              borderRadius: "50%",
              background: t.dotColor,
              flexShrink: 0,
            }}
          />
          {t.label}
        </button>
      ))}
    </div>
  );
}
