"""
Trading journal logic - ported from app.py. Pure Python, no Streamlit.
"""
from datetime import datetime
from typing import Dict, List, Optional

from db.database import get_connection, init_db


def _normalize_trade(d: dict) -> dict:
    """Normalize stop/target keys for compatibility."""
    d = dict(d or {})
    if d.get("stop") is None and d.get("stop_price") is not None:
        d["stop"] = d.get("stop_price")
    if d.get("target") is None and d.get("target_price") is not None:
        d["target"] = d.get("target_price")
    return d


def db_save_trade(trade: dict) -> None:
    """INSERT OR REPLACE a trade row."""
    trade = dict(trade or {})
    if trade.get("stop_price") is None and trade.get("stop") is not None:
        trade["stop_price"] = trade.get("stop")
    if trade.get("target_price") is None and trade.get("target") is not None:
        trade["target_price"] = trade.get("target")
    cols = [
        "id", "ticker", "entry_price", "position_size", "shares", "entry_date",
        "strategy", "notes", "status", "exit_price", "exit_value", "exit_date",
        "pnl_dollar", "pnl_percent", "taxes", "tax_status",
        "stop_price", "target_price", "grade", "sector", "market_mode",
    ]
    values = [trade.get(c) for c in cols]
    placeholders = ", ".join(["?"] * len(cols))
    with get_connection() as conn:
        conn.execute(
            f"INSERT OR REPLACE INTO trades ({', '.join(cols)}) VALUES ({placeholders})",
            values,
        )
        conn.commit()


def db_load_all_trades() -> Dict[str, List[dict]]:
    """Load trades from SQLite into open/closed lists."""
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM trades").fetchall()
    open_trades: List[dict] = []
    closed_trades: List[dict] = []
    for r in rows:
        d = _normalize_trade(dict(r))
        status = (d.get("status") or "OPEN").upper()
        if status == "CLOSED":
            closed_trades.append(d)
        else:
            open_trades.append(d)
    return {"open_trades": open_trades, "closed_trades": closed_trades}


def db_add_note(trade_id: str, note: str) -> Optional[int]:
    """Append a timestamped note for a trade. Returns note id."""
    ts = datetime.now().isoformat()
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO trade_notes (trade_id, timestamp, note) VALUES (?, ?, ?)",
            (trade_id, ts, note),
        )
        conn.commit()
        return cur.lastrowid


def db_get_notes(trade_id: str) -> List[dict]:
    """Return notes for a trade (id, timestamp, note)."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, timestamp, note FROM trade_notes WHERE trade_id = ? ORDER BY timestamp DESC",
            (trade_id,),
        ).fetchall()
    return [{"id": r["id"], "timestamp": r["timestamp"], "note": r["note"]} for r in rows]


def db_delete_note(note_id: int) -> bool:
    """Delete a note by id."""
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM trade_notes WHERE id = ?", (note_id,))
        conn.commit()
        return cur.rowcount > 0


def db_set_setting(key: str, value: str) -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO app_settings (key, value) VALUES (?, ?)",
            (key, str(value)),
        )
        conn.commit()


def db_get_setting(key: str, default: Optional[str] = None) -> Optional[str]:
    with get_connection() as conn:
        row = conn.execute("SELECT value FROM app_settings WHERE key = ?", (key,)).fetchone()
    if row and row[0] is not None:
        return str(row[0])
    return default


def db_delete_trade(trade_id: str) -> None:
    """Delete a trade (and its notes) from SQLite."""
    with get_connection() as conn:
        conn.execute("DELETE FROM trade_notes WHERE trade_id = ?", (trade_id,))
        conn.execute("DELETE FROM trades WHERE id = ?", (trade_id,))
        conn.commit()


def add_trade_entry(
    ticker: str,
    entry_price: float,
    position_size: float,
    entry_date: str,
    strategy: str = "",
    notes: str = "",
    stop_price: Optional[float] = None,
    target_price: Optional[float] = None,
    market_mode: Optional[str] = None,
    grade: Optional[str] = None,
    sector: Optional[str] = None,
) -> dict:
    """Add a new trade entry to the journal."""
    trade = {
        "id": f"{ticker.upper()}_{datetime.now().strftime('%Y%m%d%H%M%S%f')}",
        "ticker": ticker.upper(),
        "entry_price": entry_price,
        "position_size": position_size,
        "shares": position_size / entry_price if entry_price > 0 else 0,
        "entry_date": entry_date,
        "strategy": strategy,
        "notes": notes,
        "stop": stop_price,
        "target": target_price,
        "stop_price": stop_price,
        "target_price": target_price,
        "status": "OPEN",
        "exit_price": None,
        "exit_value": None,
        "exit_date": None,
        "pnl_dollar": None,
        "pnl_percent": None,
        "taxes": None,
        "tax_status": None,
        "grade": grade,
        "sector": sector,
        "market_mode": market_mode,
    }
    db_save_trade(trade)
    if notes and str(notes).strip():
        db_add_note(trade["id"], str(notes).strip())
    return trade


def close_trade(trade_id: str, exit_price: float, exit_value: float, exit_date: str) -> Optional[dict]:
    """Close an open trade and calculate P&L."""
    loaded = db_load_all_trades()
    trade = None
    for t in loaded["open_trades"]:
        if str(t.get("id")) == str(trade_id):
            trade = dict(t)
            break
    if not trade:
        return None
    trade["exit_price"] = exit_price
    trade["exit_value"] = exit_value
    trade["exit_date"] = exit_date
    trade["status"] = "CLOSED"
    trade["pnl_dollar"] = exit_value - trade["position_size"]
    trade["pnl_percent"] = (trade["pnl_dollar"] / trade["position_size"]) * 100 if trade["position_size"] else 0
    entry_dt = datetime.strptime(trade["entry_date"], "%Y-%m-%d")
    exit_dt = datetime.strptime(exit_date, "%Y-%m-%d")
    holding_days = (exit_dt - entry_dt).days
    if holding_days > 365:
        tax_rate = 0.15
        trade["tax_status"] = "Long-term"
    else:
        tax_rate = 0.24
        trade["tax_status"] = "Short-term"
    trade["taxes"] = trade["pnl_dollar"] * tax_rate if trade["pnl_dollar"] > 0 else 0
    db_save_trade(trade)
    return trade


def compute_trailing_stops(open_trades: List[dict], current_prices: Dict[str, float]) -> List[dict]:
    """
    For each open trade with a current price, compute trailing stop levels.

    Rules:
    - If unrealized gain >= 1R (where R = entry - stop), move stop to breakeven (entry price)
    - If unrealized gain >= 2R, move stop to 1R above entry
    - If unrealized gain >= 3R, move stop to 2R above entry
    - Never move the stop DOWN (only tighten)

    Returns list of dicts: {trade_id, ticker, original_stop, trailing_stop, r_multiple, action}
    """
    results: List[dict] = []
    for trade in open_trades:
        ticker = (trade.get("ticker") or "").strip().upper()
        current = current_prices.get(ticker)
        if current is None:
            continue

        entry = float(trade.get("entry_price") or 0)
        original_stop = trade.get("stop_price") or trade.get("stop")
        if original_stop is not None:
            original_stop = float(original_stop)
        if not entry or original_stop is None or entry <= original_stop:
            continue

        r = entry - original_stop  # 1R = risk per share
        gain = current - entry
        r_multiple = gain / r if r > 0 else 0

        trailing_stop = original_stop  # Start with original
        action = "hold"

        if r_multiple >= 3:
            trailing_stop = entry + (2 * r)
            action = "trail_2r"
        elif r_multiple >= 2:
            trailing_stop = entry + (1 * r)
            action = "trail_1r"
        elif r_multiple >= 1:
            trailing_stop = entry
            action = "breakeven"

        # Never move stop down
        trailing_stop = max(trailing_stop, original_stop)

        results.append({
            "trade_id": trade.get("id"),
            "ticker": ticker,
            "entry": entry,
            "current_price": current,
            "original_stop": original_stop,
            "trailing_stop": round(trailing_stop, 2),
            "r_multiple": round(r_multiple, 2),
            "action": action,
            "gain_pct": round((gain / entry) * 100, 2) if entry > 0 else 0,
        })

    return results


def get_journal_summary(open_trades: List[dict], closed_trades: List[dict]) -> dict:
    """Compute summary stats from trades."""
    total_realized_pnl = sum((t.get("pnl_dollar") or 0) for t in closed_trades)
    total_taxes_owed = sum((t.get("taxes") or 0) for t in closed_trades)
    total_unrealized = 0.0  # Would need current prices to compute
    return {
        "total_realized_pnl": total_realized_pnl,
        "total_unrealized_pnl": total_unrealized,
        "total_taxes_owed": total_taxes_owed,
    }
