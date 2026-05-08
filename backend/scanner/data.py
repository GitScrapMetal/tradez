"""
yfinance wrapper with caching and universe validation.
"""
import json
import logging
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List, Tuple

import pandas as pd
import yfinance as yf

from .config import (
    PROFESSIONAL_TICKERS,
    SECTOR_ETFS,
    ETF_SECTOR_OVERRIDE,
    TICKER_RENAMES,
    CACHE_DIR,
    UNIVERSE_VALIDATED_PATH,
    TICKER_SECTOR_CACHE_PATH,
    UNIVERSE_CACHE_DAYS,
)

logger = logging.getLogger(__name__)

# In-memory TTL cache
_history_cache: dict = {}
_history_cache_ttl = 300  # 5 min for price data
_earnings_cache: dict = {}
_earnings_cache_ttl = 86400  # 24h for earnings


def _get_cache_dir() -> Path:
    """Ensure cache directory exists."""
    base = Path(__file__).resolve().parent.parent
    cache_path = base / CACHE_DIR
    cache_path.mkdir(parents=True, exist_ok=True)
    return cache_path


def get_history(ticker: str, period: str) -> pd.DataFrame:
    """
    Fetch yfinance history with TTL caching.
    TTL: 300s for price data.
    """
    import time
    key = (ticker, period)
    now = time.time()
    if key in _history_cache:
        data, ts = _history_cache[key]
        if now - ts < _history_cache_ttl:
            return data
    try:
        df = yf.Ticker(ticker).history(period=period)
        _history_cache[key] = (df, now)
        return df
    except Exception as e:
        logger.warning("Failed to fetch history for %s: %s", ticker, e)
        return pd.DataFrame()


def get_earnings_date(ticker: str) -> Optional[datetime]:
    """
    Best-effort earnings date lookup using yfinance.
    Cached 24h.
    """
    import time
    now = time.time()
    if ticker in _earnings_cache:
        val, ts = _earnings_cache[ticker]
        if now - ts < _earnings_cache_ttl:
            return val
    try:
        calendar = yf.Ticker(ticker).calendar
        if calendar is None or calendar.empty:
            _earnings_cache[ticker] = (None, now)
            return None
        if "Earnings Date" in calendar.index:
            date_value = calendar.loc["Earnings Date"][0]
        else:
            date_value = calendar.iloc[0, 0]
        if pd.isna(date_value):
            _earnings_cache[ticker] = (None, now)
            return None
        if isinstance(date_value, pd.Timestamp):
            dt = date_value.to_pydatetime()
        elif isinstance(date_value, datetime):
            dt = date_value
        else:
            dt = pd.to_datetime(date_value).to_pydatetime()
        _earnings_cache[ticker] = (dt, now)
        return dt
    except Exception:
        _earnings_cache[ticker] = (None, now)
        return None


def validate_universe(tickers: Optional[List[str]] = None) -> Tuple[List[str], List[str]]:
    """
    Validate tickers by attempting to fetch 5d history.
    Returns (valid_tickers, invalid_tickers).
    Uses cache if < 7 days old.
    """
    tickers = tickers or PROFESSIONAL_TICKERS
    cache_path = Path(__file__).resolve().parent.parent / UNIVERSE_VALIDATED_PATH
    cache_path.parent.mkdir(parents=True, exist_ok=True)

    if cache_path.exists():
        try:
            with open(cache_path) as f:
                data = json.load(f)
            ts = datetime.fromisoformat(data.get("timestamp", "2000-01-01"))
            if datetime.now() - ts < timedelta(days=UNIVERSE_CACHE_DAYS):
                cached_valid = set(data.get("valid", []))
                cached_invalid = set(data.get("invalid", []))
                valid = [t for t in tickers if t in cached_valid]
                invalid = [t for t in tickers if t in cached_invalid]
                unknown = [t for t in tickers if t not in cached_valid and t not in cached_invalid]
                if not unknown:
                    return valid, invalid
        except Exception as e:
            logger.warning("Cache read failed: %s", e)

    valid: List[str] = []
    invalid: List[str] = []
    for t in tickers:
        try:
            actual = check_ticker_renamed(t)
            if actual:
                logger.warning(
                    "%s appears to have been renamed to %s. Update your universe.",
                    t, actual,
                )
                valid.append(actual)
                continue
            df = yf.Ticker(t).history(period="5d")
            if df.empty or len(df) < 1:
                invalid.append(t)
                logger.debug("Ticker %s returned empty history", t)
            else:
                valid.append(t)
        except Exception as e:
            invalid.append(t)
            logger.warning("Ticker %s validation failed: %s", t, e)

    try:
        with open(cache_path, "w") as f:
            json.dump({
                "timestamp": datetime.now().isoformat(),
                "valid": valid,
                "invalid": invalid,
            }, f, indent=2)
    except Exception as e:
        logger.warning("Cache write failed: %s", e)

    return valid, invalid


def refresh_universe(tickers: Optional[List[str]] = None) -> Tuple[List[str], List[str]]:
    """Force revalidation of universe, ignoring cache."""
    cache_path = Path(__file__).resolve().parent.parent / UNIVERSE_VALIDATED_PATH
    if cache_path.exists():
        try:
            cache_path.unlink()
        except Exception as e:
            logger.warning("Could not clear cache: %s", e)
    return validate_universe(tickers)


def apply_ticker_renames(tickers: List[str]) -> List[str]:
    """Apply TICKER_RENAMES: substitute old symbols with new. Dedupe."""
    seen = set()
    out = []
    for t in tickers:
        actual = TICKER_RENAMES.get(t.upper(), t)
        if actual.upper() not in seen:
            seen.add(actual.upper())
            out.append(actual)
            if actual != t:
                logger.info("Ticker %s renamed to %s", t, actual)
    return out


def check_ticker_renamed(ticker: str) -> Optional[str]:
    """
    Check if yfinance reports a different symbol (ticker was renamed).
    Returns new symbol if renamed, else None.
    """
    try:
        info = yf.Ticker(ticker).info
        actual = info.get("symbol")
        if actual and str(actual).upper() != str(ticker).upper():
            return str(actual).upper()
    except Exception:
        pass
    return None


def get_validated_universe(force_refresh: bool = False) -> List[str]:
    """
    Return validated ticker universe.
    Skips validation if cache < 7 days old unless force_refresh=True.
    """
    if force_refresh:
        valid, invalid = refresh_universe()
    else:
        valid, invalid = validate_universe()
    if invalid:
        logger.info("Skipping %d invalid tickers: %s", len(invalid), invalid[:10])
    return valid


def get_ticker_sector(ticker: str) -> str:
    """
    Get GICS sector for ticker. Checks ETF_SECTOR_OVERRIDE first (ETFs have no
    sector in yfinance), then yfinance .info, caches to JSON.
    """
    # ETFs: yfinance returns nothing; use hardcoded override
    override = ETF_SECTOR_OVERRIDE.get(ticker.upper())
    if override is not None:
        return override

    cache_path = Path(__file__).resolve().parent.parent / TICKER_SECTOR_CACHE_PATH
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache: dict = {}
    if cache_path.exists():
        try:
            with open(cache_path) as f:
                cache = json.load(f)
            if ticker in cache:
                return cache[ticker]
        except Exception:
            pass

    try:
        info = yf.Ticker(ticker).info
        sector = info.get("sector") or "Technology"
        # Normalize to GICS names
        sector_map = {
            "Technology": "Technology",
            "Healthcare": "Healthcare",
            "Financial Services": "Financials",
            "Financials": "Financials",
            "Consumer Cyclical": "Consumer Discretionary",
            "Consumer Defensive": "Consumer Staples",
            "Energy": "Energy",
            "Industrials": "Industrials",
            "Basic Materials": "Materials",
            "Materials": "Materials",
            "Real Estate": "Real Estate",
            "Utilities": "Utilities",
            "Communication Services": "Communication Services",
        }
        sector = sector_map.get(sector, sector)
        cache[ticker] = sector
        try:
            with open(cache_path, "w") as f:
                json.dump(cache, f, indent=2)
        except Exception:
            pass
        return sector
    except Exception as e:
        logger.warning("Sector lookup failed for %s: %s", ticker, e)
        return "Technology"


def fetch_professional_data(
    ticker: str,
    market_context: dict,
    rs_percentile: Optional[int] = None,
) -> pd.DataFrame:
    """
    Fetch and enrich OHLCV data with indicators.
    rs_percentile: if provided, used as RS_Rating (0-99). Otherwise placeholder 100.
    """
    try:
        import yfinance as yf
        from . import indicators
        stock = yf.Ticker(ticker)
        df = get_history(ticker, "6mo")
        if df.empty or len(df) < 20:
            return pd.DataFrame()

        df = df.copy()
        df["EMA_20"] = df["Close"].ewm(span=20, adjust=False).mean()
        df["SMA_50"] = (
            df["Close"].rolling(50).mean()
            if len(df) >= 50
            else df["Close"].rolling(20).mean()
        )
        df["SMA_200"] = (
            df["Close"].rolling(200).mean()
            if len(df) >= 200
            else df["SMA_50"]
        )
        df["RSI"] = indicators.calculate_rsi(df["Close"], 14)
        df["Volume_20MA"] = df["Volume"].rolling(20).mean()
        df["Volume_50MA"] = (
            df["Volume"].rolling(50).mean()
            if len(df) >= 50
            else df["Volume_20MA"]
        )
        df["High_20"] = df["High"].rolling(20).max()
        df["Low_20"] = df["Low"].rolling(20).min()
        df["High_50"] = (
            df["High"].rolling(50).max() if len(df) >= 50 else df["High_20"]
        )
        df["Low_50"] = (
            df["Low"].rolling(50).min() if len(df) >= 50 else df["Low_20"]
        )
        df["Base_Tightness"] = indicators.calculate_base_tightness(df, 20)
        df["RS_Rating"] = rs_percentile if rs_percentile is not None else 100
        df["Sector_RS"] = indicators.calculate_sector_rs(ticker, df, 63)
        df["Momentum_Score"] = indicators.calculate_volume_weighted_momentum(df)
        df["AD_Line"] = indicators.calculate_ad_line(df)
        df["AD_Trend"] = (
            df["AD_Line"].rolling(10).mean()
            if len(df) >= 10
            else df["AD_Line"]
        )
        df["ATR"] = indicators.calculate_atr(df, 14)
        high_lookback = min(252, len(df))
        df["High_252"] = df["High"].rolling(high_lookback).max()
        df["Pct_From_High"] = (
            (df["High_252"] - df["Close"]) / df["High_252"] * 100
        )
        df["Float_Turnover"] = indicators.calculate_float_turnover(ticker, df)
        try:
            info = stock.info
            df["Market_Cap"] = info.get("marketCap", 0)
        except Exception:
            df["Market_Cap"] = 0
        return df
    except Exception as e:
        logger.warning("fetch_professional_data failed for %s: %s", ticker, e)
        return pd.DataFrame()


def rank_by_momentum(tickers: List[str], top_n: int = 50) -> List[str]:
    """Rank tickers by momentum for auto-universe selection."""
    rankings = []
    for ticker in tickers:
        try:
            df = get_history(ticker, "3mo")
            if len(df) < 20:
                continue
            score = 0.0
            if len(df) >= 20:
                return_20d = (
                    df["Close"].iloc[-1] - df["Close"].iloc[-20]
                ) / df["Close"].iloc[-20]
                if return_20d > 0.10:
                    score += 30
                elif return_20d > 0.05:
                    score += 20
                elif return_20d > 0:
                    score += 10
            if len(df) >= 63:
                return_63d = (
                    df["Close"].iloc[-1] - df["Close"].iloc[-63]
                ) / df["Close"].iloc[-63]
                if return_63d > 0.20:
                    score += 30
                elif return_63d > 0.10:
                    score += 20
                elif return_63d > 0:
                    score += 10
            else:
                return_all = (
                    df["Close"].iloc[-1] - df["Close"].iloc[0]
                ) / df["Close"].iloc[0]
                if return_all > 0.15:
                    score += 25
                elif return_all > 0.05:
                    score += 15
            vol_ratio = df["Volume"].tail(5).mean() / df["Volume"].mean()
            if vol_ratio > 1.5:
                score += 20
            elif vol_ratio > 1.2:
                score += 10
            high_period = df["High"].max()
            pct_from_high = (
                (high_period - df["Close"].iloc[-1]) / high_period * 100
            )
            if pct_from_high < 10:
                score += 20
            elif pct_from_high < 20:
                score += 10
            rankings.append({"ticker": ticker, "momentum_score": round(score, 1)})
        except Exception:
            continue
    rankings.sort(key=lambda x: x["momentum_score"], reverse=True)
    return [r["ticker"] for r in rankings[:top_n]]
