"""
Correlation deduplication and earnings proximity filter (Flaw 3 fix).
"""
import logging
from typing import List, Dict, Any, Optional

import pandas as pd
import numpy as np

from .data import get_history
from .data import get_ticker_sector

logger = logging.getLogger(__name__)

CORRELATION_THRESHOLD = 0.85
MAX_PER_SECTOR = 3
EARNINGS_WARN_DAYS = 5


def _get_returns_20d(ticker: str) -> Optional[np.ndarray]:
    """Get 20-day returns for correlation."""
    try:
        df = get_history(ticker, "1mo")
        if len(df) < 20:
            return None
        closes = df["Close"].tail(21).values
        returns = np.diff(closes) / closes[:-1]
        return returns
    except Exception:
        return None


def apply_correlation_filter(
    results: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Deduplicate by correlation. For pairs with corr > 0.85,
    keep higher composite score, add similar_tickers to kept.
    """
    if len(results) < 2:
        return results

    returns_cache: Dict[str, np.ndarray] = {}
    for r in results:
        t = r.get("ticker", "")
        if t and t not in returns_cache:
            arr = _get_returns_20d(t)
            if arr is not None:
                returns_cache[t] = arr

    drop_indices = set()
    for i, r1 in enumerate(results):
        if i in drop_indices:
            continue
        t1 = r1.get("ticker", "")
        arr1 = returns_cache.get(t1)
        if arr1 is None:
            continue
        similar = []
        for j, r2 in enumerate(results):
            if j <= i or j in drop_indices:
                continue
            t2 = r2.get("ticker", "")
            if t1 == t2:
                continue  # Skip self (same ticker, different strategy)
            arr2 = returns_cache.get(t2)
            if arr2 is None or len(arr1) != len(arr2):
                continue
            try:
                corr = np.corrcoef(arr1, arr2)[0, 1]
                if np.isnan(corr):
                    continue
                if corr > CORRELATION_THRESHOLD:
                    score1 = r1.get("composite_score", r1.get("score", 0))
                    score2 = r2.get("composite_score", r2.get("score", 0))
                    if score1 >= score2:
                        drop_indices.add(j)
                        similar.append(t2)
                    else:
                        drop_indices.add(i)
                        r2["similar_tickers"] = r2.get("similar_tickers", []) + [t1]
                        break
            except Exception:
                continue
        if similar:
            r1["similar_tickers"] = r1.get("similar_tickers", []) + similar

    return [r for i, r in enumerate(results) if i not in drop_indices]


def apply_sector_concentration_filter(
    results: List[Dict[str, Any]],
    sector_focused: bool = False,
) -> List[Dict[str, Any]]:
    """
    If > 3 results from same sector, keep only top 3 by score.
    Unless sector_focused (user explicitly chose sector).
    """
    if sector_focused or len(results) <= MAX_PER_SECTOR:
        return results

    sector_counts: Dict[str, List[int]] = {}
    for i, r in enumerate(results):
        sector = r.get("sector", "Unknown")
        sector_counts.setdefault(sector, []).append(i)

    drop = set()
    for sector, indices in sector_counts.items():
        if len(indices) <= MAX_PER_SECTOR:
            continue
        scored = [
            (i, results[i].get("composite_score", results[i].get("score", 0)))
            for i in indices
        ]
        scored.sort(key=lambda x: x[1], reverse=True)
        for i, _ in scored[MAX_PER_SECTOR:]:
            drop.add(i)

    return [r for i, r in enumerate(results) if i not in drop]


def apply_earnings_proximity_flag(
    results: List[Dict[str, Any]],
    warn_days: int = EARNINGS_WARN_DAYS,
) -> List[Dict[str, Any]]:
    """Flag (don't remove) results with earnings within warn_days."""
    for r in results:
        days = r.get("days_to_earnings")
        if days is not None and 0 <= days <= warn_days:
            r["earnings_warning"] = True
            if "earnings_date" not in r and r.get("earnings_date"):
                pass
    return results
