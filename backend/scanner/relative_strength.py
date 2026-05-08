"""
Percentile-ranked Relative Strength (Flaw 1 fix).
Replaces raw ratio with 0-99 percentile across universe.
"""
from typing import List, Dict, Tuple
import numpy as np

from .data import get_history


# Timeframe weights by mode
BEAR_WEIGHTS = {"21d": 0.40, "63d": 0.30, "126d": 0.20, "252d": 0.10}
BULL_WEIGHTS = {"21d": 0.20, "63d": 0.40, "126d": 0.25, "252d": 0.15}
NEUTRAL_WEIGHTS = {"21d": 0.30, "63d": 0.35, "126d": 0.20, "252d": 0.15}


def _get_returns(df, benchmark_df, periods: Dict[str, int]) -> Dict[str, Tuple[float, float]]:
    """Get stock and benchmark returns for each period."""
    results = {}
    for name, days in periods.items():
        if len(df) < days or len(benchmark_df) < days:
            continue
        stock_ret = (df["Close"].iloc[-1] - df["Close"].iloc[-days]) / df["Close"].iloc[-days]
        bench_ret = (
            benchmark_df["Close"].iloc[-1] - benchmark_df["Close"].iloc[-days]
        ) / benchmark_df["Close"].iloc[-days]
        results[name] = (float(stock_ret), float(bench_ret))
    return results


def compute_raw_rs(
    ticker: str,
    df,
    benchmark_df,
    mode: str = "NEUTRAL",
) -> Tuple[float, float]:
    """
    Compute weighted RS ratio and raw ratio for a single ticker.
    Returns (weighted_rs_ratio, raw_63d_ratio).
    If benchmark return is between -1% and +1%, use absolute stock return instead of ratio.
    """
    periods = {"21d": 21, "63d": 63, "126d": 126, "252d": 252}
    returns = _get_returns(df, benchmark_df, periods)
    if not returns:
        return 1.0, 1.0

    if mode in ("BEAR", "CHOPPY"):
        weights = BEAR_WEIGHTS
    elif mode == "BULL":
        weights = BULL_WEIGHTS
    else:
        weights = NEUTRAL_WEIGHTS

    weighted_sum = 0.0
    weight_total = 0.0
    raw_63 = 1.0

    for name, (stock_ret, bench_ret) in returns.items():
        w = weights.get(name, 0)
        if w <= 0:
            continue
        if name == "63d":
            raw_63 = (stock_ret / bench_ret) if bench_ret != 0 else 1.0
        if -0.01 <= bench_ret <= 0.01:
            weighted_sum += stock_ret * w
        else:
            ratio = stock_ret / bench_ret if bench_ret != 0 else 1.0
            weighted_sum += ratio * w
        weight_total += w

    if weight_total <= 0:
        return 1.0, raw_63
    weighted_rs = weighted_sum / weight_total
    return weighted_rs, raw_63


def compute_rs_percentiles(
    ticker_returns: Dict[str, float],
    ticker_raw: Dict[str, float],
) -> Dict[str, Tuple[int, float]]:
    """
    Percentile-rank weighted RS across universe.
    ticker_returns: {ticker: weighted_rs_ratio} for ranking
    ticker_raw: {ticker: raw_63d_ratio} for debugging
    Returns: {ticker: (percentile_0_99, raw_ratio)}
    """
    if not ticker_returns:
        return {}

    values = list(ticker_returns.values())
    tickers = list(ticker_returns.keys())
    arr = np.array(values)
    # Handle inf/nan
    arr = np.where(np.isfinite(arr), arr, np.nan)
    valid = ~np.isnan(arr)
    if not np.any(valid):
        return {t: (50, values[i]) for i, t in enumerate(tickers)}

    percentiles = np.zeros(len(tickers))
    valid_arr = arr[valid]
    for i in range(len(tickers)):
        if np.isnan(arr[i]):
            percentiles[i] = 50
        else:
            pct = (np.sum(valid_arr < arr[i]) + 0.5 * np.sum(valid_arr == arr[i])) / len(
                valid_arr
            ) * 100
            percentiles[i] = min(99, max(1, pct))

    return {
        t: (int(round(percentiles[i])), ticker_raw.get(t, values[i]))
        for i, t in enumerate(tickers)
    }


def compute_universe_rs(
    tickers: List[str],
    benchmark_ticker: str = "SPY",
    mode: str = "NEUTRAL",
    get_df_fn=None,
) -> Dict[str, Tuple[int, float]]:
    """
    Compute RS percentile for each ticker in universe.
    get_df_fn(ticker) -> df, or None to use get_history.
    Returns {ticker: (rs_percentile_0_99, rs_raw)}.
    """
    benchmark_df = get_history(benchmark_ticker, "1y")
    if benchmark_df.empty or len(benchmark_df) < 63:
        return {t: (50, 1.0) for t in tickers}

    ticker_returns: Dict[str, float] = {}
    ticker_raw: Dict[str, float] = {}
    for ticker in tickers:
        try:
            if get_df_fn:
                df = get_df_fn(ticker)
            else:
                df = get_history(ticker, "1y")
            if df.empty or len(df) < 21:
                continue
            weighted_rs, raw_63 = compute_raw_rs(
                ticker, df, benchmark_df, mode
            )
            ticker_returns[ticker] = weighted_rs
            ticker_raw[ticker] = raw_63
        except Exception:
            continue

    if not ticker_returns:
        return {}

    return compute_rs_percentiles(ticker_returns, ticker_raw)
