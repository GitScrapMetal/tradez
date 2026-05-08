"""
Scanner API endpoints.
"""
from typing import Optional

from fastapi import APIRouter, HTTPException

from models.schemas import ScanRunRequest, ScanRunResponse, UniverseResponse, SetupOut
from services.scanner import run_scan_service, get_universe_tickers

router = APIRouter(prefix="/api/scan", tags=["scan"])


@router.post("/run", response_model=ScanRunResponse)
def run_scan(req: ScanRunRequest):
    """Run scanner with given config."""
    try:
        result = run_scan_service(
            universe=req.universe,
            custom_tickers=req.custom_tickers,
            strategies=req.strategies,
            filters=req.filters,
            market_mode=req.market_mode,
            use_market_context=req.use_market_context,
            account_size=req.account_size,
        )
        return ScanRunResponse(
            setups=[SetupOut(**s) for s in result["setups"]],
            top_picks=[SetupOut(**s) for s in result["top_picks"]],
            scan_stats=result["scan_stats"],
            market_context=result["market_context"],
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/universe/{universe_type}", response_model=UniverseResponse)
def get_universe(universe_type: str, tickers: Optional[str] = None):
    """Returns the list of tickers for a given universe type. For custom, pass tickers=AAPL,MSFT."""
    custom = [t.strip().upper() for t in (tickers or "").split(",") if t.strip()] if tickers else None
    tickers_list = get_universe_tickers(universe_type, custom)
    return UniverseResponse(tickers=tickers_list, count=len(tickers_list))


@router.post("/run-scheduled")
def trigger_scheduled_scan():
    """
    Manually trigger the scheduled scan (same logic as the hourly job).
    Useful for testing notifications or running an on-demand scan with alert.
    """
    try:
        from services.scheduler import run_scheduled_scan
        run_scheduled_scan(label="manual")
        return {"status": "ok", "message": "Scheduled scan triggered. Check logs for results."}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
