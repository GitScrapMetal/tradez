"""
Portfolio / position sizing / performance logic - ported from app.py.
"""
from typing import Any, Dict, List, Optional

import pandas as pd

from db.database import get_connection
from services.yfinance_client import (
    get_current_prices_batch,
    get_position_history_since_entry,
    get_ohlc_history,
)


def compute_position_size(
    account_size: float,
    risk_pct: float,
    entry_price: float,
    stop_price: float,
    market_mode: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Position size calculator. Ported from app.py lines 2988-3010.
    """
    warnings: List[str] = []
    if entry_price <= 0 or stop_price <= 0 or entry_price <= stop_price:
        return {
            "dollar_risk": 0.0,
            "risk_per_share": 0.0,
            "shares": 0,
            "position_size": 0.0,
            "pct_of_account": 0.0,
            "adjusted_position_size": 0.0,
            "mode_multiplier": 1.0,
            "profit_targets": {},
            "warnings": ["Enter a valid Entry Price > Stop Price (and both non-zero)."],
        }
    dollar_risk = account_size * (risk_pct / 100.0)
    risk_per_share = entry_price - stop_price
    shares = int(dollar_risk / risk_per_share) if risk_per_share > 0 else 0
    position_size = shares * entry_price
    pct_of_account = (position_size / account_size * 100.0) if account_size > 0 else 0.0
    mode_mult = 1.0
    if market_mode:
        mode_map = {"Bull": 1.0, "Bear": 0.5, "Neutral": 0.75, "Choppy": 0.5}
        mode_mult = mode_map.get(market_mode, 1.0)
    adjusted_position_size = position_size * mode_mult
    if pct_of_account > 90:
        warnings.append("Position exceeds 90% of account — consider reducing size.")
    profit_targets = {
        "five_pct": round(entry_price * 1.05, 2),
        "eight_pct": round(entry_price * 1.08, 2),
        "twelve_pct": round(entry_price * 1.12, 2),
    }
    return {
        "dollar_risk": round(dollar_risk, 2),
        "risk_per_share": round(risk_per_share, 2),
        "shares": shares,
        "position_size": round(position_size, 2),
        "pct_of_account": round(pct_of_account, 1),
        "adjusted_position_size": round(adjusted_position_size, 2),
        "mode_multiplier": mode_mult,
        "profit_targets": profit_targets,
        "warnings": warnings,
    }


def get_performance_stats(closed_trades: List[dict]) -> Dict[str, Any]:
    """Aggregated performance stats from closed trades."""
    wins = [t["pnl_dollar"] for t in closed_trades if (t.get("pnl_dollar") or 0) > 0]
    losses = [abs(t["pnl_dollar"]) for t in closed_trades if (t.get("pnl_dollar") or 0) < 0]
    total_realized = sum((t.get("pnl_dollar") or 0) for t in closed_trades)
    win_count = len(wins)
    loss_count = len(losses)
    total_trades = win_count + loss_count
    win_rate = (win_count / total_trades) if total_trades > 0 else 0.0
    avg_win = sum(wins) / len(wins) if wins else 0.0
    avg_loss = sum(losses) / len(losses) if losses else 0.0
    profit_factor = sum(wins) / sum(losses) if losses and sum(losses) > 0 else 0.0
    by_strategy: Dict[str, Dict] = {}
    by_market_mode: Dict[str, Dict] = {}
    by_grade: Dict[str, Dict] = {}
    by_sector: Dict[str, Dict] = {}
    for t in closed_trades:
        strat = t.get("strategy") or "Other"
        mode = t.get("market_mode") or "Unknown"
        grade = t.get("grade") or "—"
        sector = t.get("sector") or "Unknown"
        pnl = t.get("pnl_dollar") or 0
        if strat not in by_strategy:
            by_strategy[strat] = {"count": 0, "wins": 0, "total_pnl": 0}
        by_strategy[strat]["count"] += 1
        by_strategy[strat]["total_pnl"] += pnl
        if pnl > 0:
            by_strategy[strat]["wins"] += 1
        if mode not in by_market_mode:
            by_market_mode[mode] = {"count": 0, "wins": 0, "total_pnl": 0}
        by_market_mode[mode]["count"] += 1
        by_market_mode[mode]["total_pnl"] += pnl
        if pnl > 0:
            by_market_mode[mode]["wins"] += 1
        if grade not in by_grade:
            by_grade[grade] = {"count": 0, "wins": 0, "total_pnl": 0}
        by_grade[grade]["count"] += 1
        by_grade[grade]["total_pnl"] += pnl
        if pnl > 0:
            by_grade[grade]["wins"] += 1
        if sector not in by_sector:
            by_sector[sector] = {"count": 0, "wins": 0, "total_pnl": 0}
        by_sector[sector]["count"] += 1
        by_sector[sector]["total_pnl"] += pnl
        if pnl > 0:
            by_sector[sector]["wins"] += 1
    for k, v in by_strategy.items():
        v["win_rate"] = v["wins"] / v["count"] if v["count"] > 0 else 0
        v["avg_pnl"] = v["total_pnl"] / v["count"] if v["count"] > 0 else 0
    for k, v in by_market_mode.items():
        v["win_rate"] = v["wins"] / v["count"] if v["count"] > 0 else 0
        v["avg_pnl"] = v["total_pnl"] / v["count"] if v["count"] > 0 else 0
    for k, v in by_grade.items():
        v["win_rate"] = v["wins"] / v["count"] if v["count"] > 0 else 0
        v["avg_pnl"] = v["total_pnl"] / v["count"] if v["count"] > 0 else 0
    for k, v in by_sector.items():
        v["win_rate"] = v["wins"] / v["count"] if v["count"] > 0 else 0
        v["avg_pnl"] = v["total_pnl"] / v["count"] if v["count"] > 0 else 0
    cumulative: List[dict] = []
    running = 0.0
    for t in sorted(closed_trades, key=lambda x: x.get("exit_date", "")):
        pnl = t.get("pnl_dollar") or 0
        running += pnl
        cumulative.append({
            "date": t.get("exit_date", ""),
            "ticker": t.get("ticker", ""),
            "pnl": pnl,
            "running_total": round(running, 2),
        })
    return {
        "win_rate": round(win_rate, 2),
        "avg_win": round(avg_win, 2),
        "avg_loss": round(avg_loss, 2),
        "profit_factor": round(profit_factor, 2),
        "total_realized_pnl": round(total_realized, 2),
        "by_strategy": by_strategy,
        "by_market_mode": by_market_mode,
        "by_grade": by_grade,
        "by_sector": by_sector,
        "cumulative_pnl_series": cumulative,
    }


def get_chart_ohlc(ticker: str, entry_date: str) -> Dict[str, Any]:
    """OHLC history from entry_date to today for charting."""
    df = get_position_history_since_entry(ticker, entry_date)
    # Fallback: if empty or very few rows (e.g. yfinance failed or ticker like OXY), use fixed-period fetch
    if df.empty or len(df) < 5:
        df = get_ohlc_history(ticker, 30)
        if not df.empty:
            try:
                entry_ts = pd.Timestamp(entry_date)
                if df.index.tz is not None:
                    entry_ts = entry_ts.tz_localize(df.index.tz)
                filtered = df[df.index >= entry_ts]
                if len(filtered) >= 3:
                    df = filtered
            except Exception:
                pass
    if df.empty:
        return {"ticker": ticker, "entry_date": entry_date, "ohlc": []}
    ohlc = []
    for idx, row in df.iterrows():
        date_str = idx.strftime("%Y-%m-%d") if hasattr(idx, "strftime") else str(idx)
        ohlc.append({
            "date": date_str,
            "open": round(float(row.get("Open", 0)), 2),
            "high": round(float(row.get("High", 0)), 2),
            "low": round(float(row.get("Low", 0)), 2),
            "close": round(float(row.get("Close", 0)), 2),
            "volume": int(row.get("Volume", 0)),
        })
    return {"ticker": ticker, "entry_date": entry_date, "ohlc": ohlc}


def get_ohlc_for_ticker(ticker: str, days: int = 30) -> Dict[str, Any]:
    """OHLC history for last N days (for scan results)."""
    df = get_ohlc_history(ticker, days)
    if df.empty:
        return {"ticker": ticker, "ohlc": []}
    ohlc = []
    for idx, row in df.iterrows():
        date_str = idx.strftime("%Y-%m-%d") if hasattr(idx, "strftime") else str(idx)
        ohlc.append({
            "date": date_str,
            "open": round(float(row.get("Open", 0)), 2),
            "high": round(float(row.get("High", 0)), 2),
            "low": round(float(row.get("Low", 0)), 2),
            "close": round(float(row.get("Close", 0)), 2),
            "volume": int(row.get("Volume", 0)),
        })
    return {"ticker": ticker, "ohlc": ohlc}
