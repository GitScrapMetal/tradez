"""
Portfolio / position sizing / performance API endpoints.
"""
from fastapi import APIRouter, Query

from db.database import init_db
from models.schemas import PositionSizeRequest, PositionSizeResponse, PerformanceResponse
from services.journal import db_load_all_trades
from services.portfolio import (
    compute_position_size,
    get_performance_stats,
    get_chart_ohlc,
    get_ohlc_for_ticker,
)

router = APIRouter(prefix="/api/portfolio", tags=["portfolio"])


@router.post("/position-size", response_model=PositionSizeResponse)
def position_size(req: PositionSizeRequest):
    """Compute position size from account size, risk %, entry, stop."""
    result = compute_position_size(
        account_size=req.account_size,
        risk_pct=req.risk_pct,
        entry_price=req.entry_price,
        stop_price=req.stop_price,
        market_mode=req.market_mode,
    )
    return PositionSizeResponse(**result)


@router.get("/strategy-calibration")
def get_strategy_calibration():
    """
    Returns personal win rate multipliers per strategy.
    Requires >= 5 closed trades per strategy to activate.
    """
    init_db()
    trades = db_load_all_trades()
    closed = trades["closed_trades"]

    strategy_stats = {}
    for t in closed:
        strat = (t.get("strategy") or "Other").strip()
        if strat not in strategy_stats:
            strategy_stats[strat] = {"wins": 0, "total": 0}
        strategy_stats[strat]["total"] += 1
        if (t.get("pnl_dollar") or 0) > 0:
            strategy_stats[strat]["wins"] += 1

    calibration = {}
    for strat, stats in strategy_stats.items():
        if stats["total"] < 5:
            calibration[strat] = {
                "multiplier": 1.0,
                "win_rate": None,
                "sample_size": stats["total"],
                "active": False,
            }
        else:
            wr = stats["wins"] / stats["total"]
            multiplier = 0.6 + (wr * 1.0)  # Linear: 0% -> 0.6, 50% -> 1.1, 70% -> 1.3
            multiplier = max(0.7, min(1.3, multiplier))  # Clamp
            calibration[strat] = {
                "multiplier": round(multiplier, 2),
                "win_rate": round(wr, 2),
                "sample_size": stats["total"],
                "active": True,
            }

    return {"calibration": calibration}


@router.get("/performance", response_model=PerformanceResponse)
def get_performance():
    """Returns aggregated performance stats across all closed trades."""
    init_db()
    loaded = db_load_all_trades()
    stats = get_performance_stats(loaded["closed_trades"])
    return PerformanceResponse(**stats)


@router.get("/charts/{ticker}")
def get_charts(
    ticker: str,
    entry_date: str = Query(None, description="Entry date YYYY-MM-DD (for open trades)"),
    days: int = Query(30, description="Days of history when entry_date not provided"),
):
    """OHLC price history. Use entry_date for open trades, or days for scan results."""
    if entry_date:
        return get_chart_ohlc(ticker, entry_date)
    return get_ohlc_for_ticker(ticker, days)
