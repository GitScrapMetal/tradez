"""
All yfinance calls isolated here. Used by scanner, journal, portfolio services.
"""
from typing import Any, Dict, List, Optional

import pandas as pd
import yfinance as yf


def get_history(ticker: str, period: str) -> pd.DataFrame:
    """Fetch yfinance history."""
    try:
        return yf.Ticker(ticker).history(period=period)
    except Exception:
        return pd.DataFrame()


def get_current_prices_batch(tickers: List[str]) -> Dict[str, float]:
    """Fetch current prices for multiple tickers in one API call."""
    if not tickers:
        return {}
    tickers = list(set(t.upper() for t in tickers if t))
    result: Dict[str, float] = {}
    try:
        df = yf.download(
            tickers,
            period="1d",
            progress=False,
            threads=True,
            auto_adjust=True,
        )
        if df.empty:
            return result
        if isinstance(df.columns, pd.MultiIndex):
            for t in tickers:
                try:
                    if ("Close", t) in df.columns:
                        result[t] = float(df[("Close", t)].iloc[-1])
                    elif "Close" in df.columns and hasattr(df["Close"], "columns") and t in df["Close"].columns:
                        result[t] = float(df["Close"][t].iloc[-1])
                except (KeyError, IndexError, TypeError):
                    continue
        elif "Close" in df.columns:
            result[tickers[0]] = float(df["Close"].iloc[-1])
    except Exception:
        pass
    return result


def get_position_history_since_entry(ticker: str, entry_date: str) -> pd.DataFrame:
    """Fetch daily OHLCV since entry date, with minimum 30-day lookback for usable charts."""
    from datetime import datetime

    try:
        entry_dt = datetime.strptime(entry_date, "%Y-%m-%d").date()
        today = datetime.now().date()
        days_since_entry = (today - entry_dt).days
        # Always request at least 30 days so charts have enough candles
        lookback_days = max(days_since_entry, 30)
        period = "1mo" if lookback_days <= 31 else "3mo" if lookback_days <= 93 else "6mo"
        df = yf.Ticker(ticker).history(period=period)
        if df.empty:
            return df
        # Filter to entry_date onwards
        try:
            entry_ts = pd.Timestamp(entry_date)
            if df.index.tz is not None:
                entry_ts = entry_ts.tz_localize(df.index.tz)
            df = df[df.index >= entry_ts]
        except Exception:
            pass
        return df
    except Exception:
        return pd.DataFrame()


def get_ohlc_history(ticker: str, days: int = 30) -> pd.DataFrame:
    """Fetch daily OHLCV for the last N days (for scan results, no entry date)."""
    try:
        period = "1mo" if days <= 31 else "3mo" if days <= 93 else "6mo"
        return yf.Ticker(ticker).history(period=period)
    except Exception:
        return pd.DataFrame()


def get_sector_for_ticker(ticker: str) -> Optional[str]:
    """Fetch sector for a ticker from yfinance info."""
    try:
        info = yf.Ticker(ticker).info
        return info.get("sector") or info.get("industry") or None
    except Exception:
        return None


def get_market_indices() -> List[Dict[str, Any]]:
    """Fetch current levels and daily change for DOW, NASDAQ, Russell 2000, S&P 500."""
    symbols = [
        ("^DJI", "DOW"),
        ("^IXIC", "NASDAQ"),
        ("^RUT", "Russell 2000"),
        ("^GSPC", "S&P 500"),
    ]
    result: List[Dict[str, Any]] = []
    try:
        for symbol, name in symbols:
            try:
                t = yf.Ticker(symbol)
                hist = t.history(period="5d")
                if hist.empty or len(hist) < 2:
                    result.append({"name": name, "symbol": symbol, "price": None, "change": None, "change_pct": None})
                    continue
                close = float(hist["Close"].iloc[-1])
                prev = float(hist["Close"].iloc[-2])
                change = close - prev
                change_pct = (change / prev * 100) if prev else 0
                result.append({
                    "name": name,
                    "symbol": symbol,
                    "price": round(close, 2),
                    "change": round(change, 2),
                    "change_pct": round(change_pct, 2),
                })
            except Exception:
                result.append({"name": name, "symbol": symbol, "price": None, "change": None, "change_pct": None})
    except Exception:
        pass
    return result
