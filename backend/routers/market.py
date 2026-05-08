"""
Market context API endpoints.
"""
from fastapi import APIRouter

from models.schemas import MarketContextResponse, SuggestModeResponse
from services.market import get_market_context, suggest_market_mode, get_modes_config
from services.yfinance_client import get_market_indices

router = APIRouter(prefix="/api/market", tags=["market"])


@router.get("/context", response_model=MarketContextResponse)
def market_context():
    """Runs get_market_context() live."""
    ctx = get_market_context()
    return MarketContextResponse(
        regime=ctx.get("regime", "UNKNOWN"),
        spy_vs_50ma=round(float(ctx.get("spy_vs_50ma", 0)), 1),
        vix=round(float(ctx.get("vix", 20)), 1),
        breadth=round(float(ctx.get("breadth", 0.5)), 2),
        risk_multiplier=round(float(ctx.get("risk_multiplier", 1.0)), 1),
        tradeable=ctx.get("tradeable", True),
        data_date=ctx.get("data_date", ""),
    )


@router.get("/suggest-mode", response_model=SuggestModeResponse)
def suggest_mode():
    """Calls get_market_context() then suggest_market_mode()."""
    out = suggest_market_mode()
    return SuggestModeResponse(**out)


@router.get("/modes")
def get_modes():
    """Returns full MARKET_MODES config for frontend."""
    return get_modes_config()


@router.get("/indices")
def market_indices():
    """Returns DOW, NASDAQ, Russell 2000, S&P 500 with price and daily change."""
    return {"indices": get_market_indices()}
