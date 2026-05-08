"""
Trade journal API endpoints.
"""
from fastapi import APIRouter, HTTPException

from db.database import init_db
from models.schemas import (
    JournalTradesResponse,
    AddTradeRequest,
    CloseTradeRequest,
    AddNoteRequest,
    NotesResponse,
    PriceRequest,
    PriceResponse,
)
from services.yfinance_client import get_current_prices_batch, get_sector_for_ticker
from services.journal import (
    db_load_all_trades,
    db_add_note,
    db_get_notes,
    db_delete_note,
    add_trade_entry,
    close_trade,
    db_delete_trade,
    get_journal_summary,
    compute_trailing_stops,
)

router = APIRouter(prefix="/api/journal", tags=["journal"])


@router.get("/trailing-stops")
def get_trailing_stops():
    """Compute trailing stop levels for all open trades."""
    init_db()
    trades = db_load_all_trades()
    open_trades = trades["open_trades"]
    if not open_trades:
        return {"trailing_stops": []}
    tickers = list(set(t.get("ticker") for t in open_trades if t.get("ticker")))
    prices = get_current_prices_batch(tickers)
    stops = compute_trailing_stops(open_trades, prices)
    return {"trailing_stops": stops}


@router.post("/prices", response_model=PriceResponse)
def get_trade_prices(req: PriceRequest):
    """Batch fetch current prices for open trade tickers."""
    prices = get_current_prices_batch(req.tickers)
    return PriceResponse(prices=prices)


@router.get("/trades", response_model=JournalTradesResponse)
def get_trades():
    """Returns all trades split by status."""
    init_db()
    loaded = db_load_all_trades()
    summary = get_journal_summary(loaded["open_trades"], loaded["closed_trades"])
    return JournalTradesResponse(
        open_trades=loaded["open_trades"],
        closed_trades=loaded["closed_trades"],
        summary=summary,
    )


@router.post("/trades")
def add_trade(req: AddTradeRequest):
    """Add a new trade entry."""
    init_db()
    sector = req.sector
    if not sector:
        sector = get_sector_for_ticker(req.ticker)
    trade = add_trade_entry(
        ticker=req.ticker,
        entry_price=req.entry_price,
        position_size=req.position_size,
        entry_date=req.entry_date,
        strategy=req.strategy,
        market_mode=req.market_mode,
        grade=req.grade,
        sector=sector,
        notes=req.notes,
        stop_price=req.stop_price,
        target_price=req.target_price,
    )
    return trade


@router.patch("/trades/{trade_id}/close")
def close_trade_endpoint(trade_id: str, req: CloseTradeRequest):
    """Close an open trade."""
    init_db()
    trade = close_trade(trade_id, req.exit_price, req.exit_value, req.exit_date)
    if not trade:
        raise HTTPException(status_code=404, detail="Trade not found")
    return trade


@router.delete("/trades/{trade_id}")
def delete_trade(trade_id: str):
    """Hard delete a trade record."""
    init_db()
    db_delete_trade(trade_id)
    return {"deleted": True}


@router.get("/trades/{trade_id}/notes", response_model=NotesResponse)
def get_trade_notes(trade_id: str):
    """Get notes for a trade."""
    init_db()
    notes = db_get_notes(trade_id)
    return NotesResponse(notes=notes)


@router.post("/trades/{trade_id}/notes")
def add_trade_note(trade_id: str, req: AddNoteRequest):
    """Add a note to a trade."""
    init_db()
    note_id = db_add_note(trade_id, req.note)
    if note_id is None:
        raise HTTPException(status_code=500, detail="Failed to add note")
    notes = db_get_notes(trade_id)
    created = next((n for n in notes if n["id"] == note_id), None)
    return created or {"id": note_id, "timestamp": "", "note": req.note}


@router.delete("/notes/{note_id}")
def delete_note(note_id: int):
    """Delete a note."""
    init_db()
    ok = db_delete_note(note_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Note not found")
    return {"deleted": True}
