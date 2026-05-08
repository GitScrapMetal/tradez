import { useState, useEffect, useCallback } from "react";

const STORAGE_KEY = "swingscanner_portfolio_total";
const LEGACY_ACCOUNT_KEY = "swingscanner_account_size";

export function usePortfolioValue() {
  const [totalValue, setTotalValueState] = useState(() => {
    try {
      let v = localStorage.getItem(STORAGE_KEY);
      if (v === null || v === "") {
        const legacy = localStorage.getItem(LEGACY_ACCOUNT_KEY);
        if (legacy) {
          const n = parseFloat(legacy);
          if (Number.isFinite(n) && n > 0) {
            localStorage.setItem(STORAGE_KEY, legacy);
            localStorage.removeItem(LEGACY_ACCOUNT_KEY);
            return n;
          }
        }
        return 0;
      }
      const n = parseFloat(v);
      return Number.isFinite(n) ? n : 0;
    } catch {
      return 0;
    }
  });

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, String(totalValue));
    } catch {
      /* ignore */
    }
  }, [totalValue]);

  const setTotalValue = useCallback((value: number | ((prev: number) => number)) => {
    setTotalValueState((prev) => {
      const next = typeof value === "function" ? value(prev) : value;
      return Number.isFinite(next) ? next : 0;
    });
  }, []);

  return [totalValue, setTotalValue] as const;
}
