"""
Sector rotation ranking and universe filtering (Flaw 2 fix).
"""
import logging
from typing import List, Dict, Optional

from .config import SECTOR_ETFS, INVERSE_ETFS
from .data import get_history, get_ticker_sector
from .models import SectorRank

logger = logging.getLogger(__name__)


def rank_sectors(mode: str) -> List[SectorRank]:
    """
    Rank sectors by performance for the given mode.
    BEAR/CHOPPY: 20d return (0.6) + 63d return (0.4)
    BULL: 63d (0.5) + 20d (0.3) + volume trend (0.2)
    """
    results: List[SectorRank] = []
    for name, etf in SECTOR_ETFS.items():
        try:
            df = get_history(etf, "6mo")
            if len(df) < 63:
                continue
            ret_20d = (
                (df["Close"].iloc[-1] - df["Close"].iloc[-20]) / df["Close"].iloc[-20]
            ) * 100
            ret_63d = (
                (df["Close"].iloc[-1] - df["Close"].iloc[-63]) / df["Close"].iloc[-63]
            ) * 100

            price = df["Close"].iloc[-1]
            sma20 = df["Close"].rolling(20).mean().iloc[-1]
            sma50 = df["Close"].rolling(50).mean().iloc[-1] if len(df) >= 50 else sma20
            if price > sma20 > sma50:
                trend = "bullish"
            elif price < sma20 < sma50:
                trend = "bearish"
            else:
                trend = "mixed"

            vol_20 = df["Volume"].tail(20).mean()
            vol_50 = df["Volume"].tail(50).mean() if len(df) >= 50 else vol_20
            if vol_20 > vol_50 * 1.1:
                volume_trend = "rising"
            elif vol_20 < vol_50 * 0.9:
                volume_trend = "falling"
            else:
                volume_trend = "flat"

            if mode in ("BEAR", "CHOPPY"):
                score = ret_20d * 0.6 + ret_63d * 0.4
            else:
                vol_score = 0.5 if volume_trend == "rising" else (0.0 if volume_trend == "falling" else 0.25)
                score = ret_63d * 0.5 + ret_20d * 0.3 + vol_score * 20

            results.append(
                SectorRank(
                    name=name,
                    etf=etf,
                    rank=0,
                    score=float(score),
                    return_20d=float(ret_20d),
                    return_63d=float(ret_63d),
                    trend=trend,
                    volume_trend=volume_trend,
                )
            )
        except Exception as e:
            logger.warning("Sector %s (%s) failed: %s", name, etf, e)

    results.sort(key=lambda x: x.score, reverse=True)
    for i, r in enumerate(results):
        r.rank = i + 1
    return results


def filter_universe_by_sector(
    tickers: List[str],
    sector_ranks: List[SectorRank],
    mode: str,
    rs_percentiles: Optional[Dict[str, int]] = None,
    custom_tickers: Optional[List[str]] = None,
) -> List[str]:
    """
    Filter tickers to only those in top sectors for the mode.
    BEAR: top 4 sectors + RS percentile > 90 outliers
    BULL: top 6 sectors
    NEUTRAL/CHOPPY: top 5 sectors
    Always include custom_tickers (user explicitly added).
    _BROAD_MARKET tickers (SPY, QQQ, etc.) are excluded from sector filtering.
    """
    custom_tickers = custom_tickers or []
    top_sectors = set()
    if mode == "BEAR":
        n = 4
    elif mode == "BULL":
        n = 6
    else:
        n = 5
    for r in sector_ranks[:n]:
        top_sectors.add(r.name)

    out: List[str] = []
    out_set = set()
    for t in custom_tickers:
        if t in tickers and t not in out_set:
            out.append(t)
            out_set.add(t)

    for t in tickers:
        if t in out_set:
            continue
        try:
            s = get_ticker_sector(t)
            if s == "_BROAD_MARKET":
                continue  # Skip broad market ETFs for sector-based scanning
            if s in top_sectors:
                out.append(t)
                out_set.add(t)
            elif mode == "BEAR" and rs_percentiles and rs_percentiles.get(t, 0) > 90:
                out.append(t)
                out_set.add(t)
        except Exception:
            continue
    return out


def get_hedge_suggestion(sector: str) -> str:
    """Return hedge suggestion for inverse ETF when sector is weak."""
    if sector == "_BROAD_MARKET":
        return ""
    etf = SECTOR_ETFS.get(sector, "SPY")
    inv = INVERSE_ETFS.get(etf)
    if inv:
        return f"Consider {inv} as a hedge if taking {sector} longs"
    return ""
