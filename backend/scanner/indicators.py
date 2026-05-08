"""
Technical indicators: RSI, ATR, momentum, A/D line, base tightness.
"""
from typing import Optional

import pandas as pd

from .data import get_history, get_ticker_sector
from .config import SECTOR_ETFS


def calculate_rsi(prices: pd.Series, period: int = 14) -> pd.Series:
    """Professional RSI calculation."""
    delta = prices.diff()
    gain = (delta.clip(lower=0)).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))


def calculate_volume_weighted_momentum(df: pd.DataFrame) -> float:
    """Calculate momentum weighted by volume surges."""
    try:
        score = 0.0
        latest = df.iloc[-1]

        if len(df) >= 20:
            return_20d = (latest["Close"] - df["Close"].iloc[-20]) / df["Close"].iloc[-20]
            avg_vol_20d = df["Volume"].tail(20).mean()
            vol_weight = min(
                latest["Volume"] / avg_vol_20d if avg_vol_20d > 0 else 1.0, 3.0
            )
            if return_20d > 0.10:
                score += 40 * vol_weight / 3
            elif return_20d > 0.05:
                score += 25 * vol_weight / 3
            elif return_20d > 0:
                score += 15 * vol_weight / 3

        if len(df) >= 63:
            return_63d = (
                latest["Close"] - df["Close"].iloc[-63]
            ) / df["Close"].iloc[-63]
            if return_63d > 0.25:
                score += 30
            elif return_63d > 0.15:
                score += 20
            elif return_63d > 0.05:
                score += 10

        if "Volume_20MA" in df.columns and latest.get("Volume_20MA", 0) > 0:
            if latest["Volume"] > latest["Volume_20MA"] * 1.5:
                score += 20
            elif latest["Volume"] > latest["Volume_20MA"] * 1.2:
                score += 10

        if "Pct_From_High" in df.columns:
            pct = latest.get("Pct_From_High", 100)
            if pct < 10:
                score += 10
            elif pct < 20:
                score += 5

        return min(max(score, 0.0), 100.0)
    except Exception:
        return 0.0


def calculate_base_tightness(df: pd.DataFrame, lookback: int = 20) -> float:
    """Calculate how tight the consolidation is."""
    try:
        recent = df.tail(lookback)
        high = recent["High"].max()
        low = recent["Low"].min()
        tightness = (high - low) / low * 100 if low > 0 else 100.0
        return float(tightness)
    except Exception:
        return 100.0


def calculate_ad_line(df: pd.DataFrame) -> pd.Series:
    """Calculate Accumulation/Distribution Line."""
    try:
        clv = (
            (df["Close"] - df["Low"]) - (df["High"] - df["Close"])
        ) / (df["High"] - df["Low"])
        clv = clv.fillna(0)
        ad = (clv * df["Volume"]).cumsum()
        return ad
    except Exception:
        return pd.Series(index=df.index, data=0.0)


def calculate_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """Calculate Average True Range."""
    try:
        high_low = df["High"] - df["Low"]
        high_close = abs(df["High"] - df["Close"].shift())
        low_close = abs(df["Low"] - df["Close"].shift())
        ranges = pd.concat([high_low, high_close, low_close], axis=1)
        true_range = ranges.max(axis=1)
        atr = true_range.rolling(period).mean()
        return atr
    except Exception:
        return pd.Series(index=df.index, data=df["Close"] * 0.02)


def calculate_sector_rs(ticker: str, df: pd.DataFrame, period: int = 63) -> float:
    """Calculate relative strength vs sector ETF."""
    try:
        sector = get_ticker_sector(ticker)
        sector_etf = SECTOR_ETFS.get(sector, "SPY")
        sector_df = get_history(sector_etf, "6mo")
        if len(df) >= period and len(sector_df) >= period:
            stock_return = (
                df["Close"].iloc[-1] - df["Close"].iloc[-period]
            ) / df["Close"].iloc[-period]
            sector_return = (
                sector_df["Close"].iloc[-1] - sector_df["Close"].iloc[-period]
            ) / sector_df["Close"].iloc[-period]
            if sector_return != 0:
                return float((stock_return / sector_return) * 100)
        return 100.0
    except Exception:
        return 100.0


def calculate_float_turnover(ticker: str, df: pd.DataFrame) -> float:
    """Calculate float turnover rate."""
    try:
        import yfinance as yf
        info = yf.Ticker(ticker).info
        float_shares = info.get("floatShares", info.get("sharesOutstanding", 0))
        if float_shares > 0 and "Volume_20MA" in df.columns:
            avg_vol = (
                df["Volume_20MA"].iloc[-1]
                if not pd.isna(df["Volume_20MA"].iloc[-1])
                else df["Volume"].tail(20).mean()
            )
            return float(avg_vol / float_shares * 100)
        return 0.0
    except Exception:
        return 0.0
