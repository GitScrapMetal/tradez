"""
Earnings intel, IV proxy, accumulation scoring.
"""
from datetime import datetime
from typing import Dict, Any

import pandas as pd
import yfinance as yf

from .data import get_history, get_earnings_date
from .indicators import calculate_ad_line


def get_earnings_intel(ticker: str) -> Dict[str, Any]:
    """
    Earnings proximity and implied volatility proxy.
    Returns days_to_earnings, iv_proxy, gap_risk.
    """
    result: Dict[str, Any] = {
        "days_to_earnings": None,
        "iv_proxy": None,
        "gap_risk": "low",
    }
    try:
        t = yf.Ticker(ticker)
        earnings_dt = get_earnings_date(ticker)
        if earnings_dt is not None:
            days_away = (earnings_dt.date() - datetime.now().date()).days
            result["days_to_earnings"] = days_away
        try:
            expirations = t.options
            if expirations:
                chain = t.option_chain(expirations[0])
                atm_calls = chain.calls
                hist = get_history(ticker, "1d")
                if not hist.empty and not atm_calls.empty:
                    price = hist["Close"].iloc[-1]
                    atm_idx = (atm_calls["strike"] - price).abs().argsort().iloc[:1]
                    atm = atm_calls.iloc[atm_idx]
                    iv = atm["impliedVolatility"].iloc[0]
                    result["iv_proxy"] = round(float(iv) * 100, 1)
        except Exception:
            pass
        d = result.get("days_to_earnings")
        iv = result.get("iv_proxy") or 30
        if d is not None:
            if d <= 3:
                result["gap_risk"] = "extreme"
            elif d <= 7 and iv > 50:
                result["gap_risk"] = "high"
            elif d <= 14:
                result["gap_risk"] = "moderate"
    except Exception:
        pass
    return result


def get_sector_momentum(ticker: str) -> Dict[str, Any]:
    """Check sector ETF momentum for a ticker."""
    from .data import get_ticker_sector
    from .config import SECTOR_ETFS

    try:
        sector = get_ticker_sector(ticker)
        if sector == "_BROAD_MARKET":
            return {"sector_etf": ticker, "sector_trend": "unknown", "sector_etf_momentum": 0.0}
        etf = SECTOR_ETFS.get(sector, "SPY")
        df = get_history(etf, "3mo")
        if len(df) < 20:
            return {"sector_etf": etf, "sector_trend": "unknown", "sector_etf_momentum": 0.0}
        price = df["Close"].iloc[-1]
        sma20 = df["Close"].rolling(20).mean().iloc[-1]
        sma50 = df["Close"].rolling(50).mean().iloc[-1] if len(df) >= 50 else sma20
        ret_20d = float((price - df["Close"].iloc[-20]) / df["Close"].iloc[-20] * 100)
        if price > sma20 > sma50:
            trend = "bullish"
            momentum = ret_20d
        elif price < sma20 < sma50:
            trend = "bearish"
            momentum = ret_20d
        else:
            trend = "mixed"
            momentum = ret_20d * 0.5

        # When ticker IS the sector ETF, compare to SPY instead of self
        if ticker.upper() == etf.upper():
            spy_df = get_history("SPY", "3mo")
            if len(spy_df) >= 20:
                ticker_ret = ret_20d
                spy_ret = float(
                    (spy_df["Close"].iloc[-1] - spy_df["Close"].iloc[-20])
                    / spy_df["Close"].iloc[-20]
                    * 100
                )
                momentum = ticker_ret - spy_ret
            else:
                momentum = ret_20d

        return {
            "sector_etf": etf,
            "sector_trend": trend,
            "sector_etf_momentum": round(momentum, 2),
        }
    except Exception:
        return {"sector_etf": "SPY", "sector_trend": "unknown", "sector_etf_momentum": 0.0}


def compute_gap_risk_score(
    df: pd.DataFrame, ticker: str, sector: str
) -> Dict[str, Any]:
    """Quantify overnight gap risk (Enhancement B5)."""
    result: Dict[str, Any] = {
        "gap_risk_score": 25,
        "gap_risk_label": "low",
        "avg_gap_pct": 0.0,
        "max_recent_gap_pct": 0.0,
        "gap_frequency": 0.0,
    }
    try:
        if len(df) < 20:
            return result
        prior_close = df["Close"].shift(1)
        gap_pct = abs((df["Open"] - prior_close) / prior_close) * 100
        gap_pct = gap_pct.replace([float("inf"), float("-inf")], 0).fillna(0)
        gap_days = (gap_pct > 2.0).sum()
        gap_frequency = gap_days / min(len(df), 60)
        recent_gaps = gap_pct.tail(20)
        avg_gap = float(recent_gaps.mean())
        max_gap = float(recent_gaps.max())

        HIGH_GAP_SECTORS = ["Energy", "Technology", "Consumer Discretionary"]
        LOW_GAP_SECTORS = ["Utilities", "Consumer Staples", "Healthcare"]
        if sector in HIGH_GAP_SECTORS:
            sector_mult = 1.3
        elif sector in LOW_GAP_SECTORS:
            sector_mult = 0.7
        else:
            sector_mult = 1.0

        raw_score = (gap_frequency * 200) + (avg_gap * 10) + (max_gap * 5)
        gap_risk_score = min(100, max(0, int(raw_score * sector_mult)))

        if gap_risk_score >= 70:
            label = "extreme"
        elif gap_risk_score >= 50:
            label = "high"
        elif gap_risk_score >= 25:
            label = "moderate"
        else:
            label = "low"

        result["gap_risk_score"] = gap_risk_score
        result["gap_risk_label"] = label
        result["avg_gap_pct"] = round(avg_gap, 2)
        result["max_recent_gap_pct"] = round(max_gap, 2)
        result["gap_frequency"] = round(gap_frequency, 2)
    except Exception:
        pass
    return result


def compute_accumulation_score(df: pd.DataFrame) -> int:
    """Score 0-100 measuring recent accumulation vs distribution."""
    try:
        recent = df.tail(20).copy()
        recent["up_day"] = recent["Close"] > recent["Close"].shift(1)
        up_volume = recent.loc[recent["up_day"], "Volume"].sum()
        down_volume = recent.loc[~recent["up_day"], "Volume"].sum()
        if down_volume == 0:
            ratio = 3.0
        else:
            ratio = float(up_volume) / float(down_volume)
        ad = calculate_ad_line(df)
        ad_slope = 0
        if len(ad) >= 10:
            ad_slope = 1 if ad.iloc[-1] > ad.iloc[-10] else -1
        score = 50
        if ratio > 1.5:
            score += 25
        elif ratio > 1.2:
            score += 15
        elif ratio < 0.7:
            score -= 25
        elif ratio < 0.9:
            score -= 10
        if ad_slope > 0:
            score += 15
        elif ad_slope < 0:
            score -= 15
        return max(0, min(100, score))
    except Exception:
        return 50
