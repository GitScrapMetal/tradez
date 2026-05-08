import sqlite3
from datetime import datetime, timedelta, timezone
from services.run_logger import open_scan_run, write_candidates, close_scan_run
from services.outcome_resolver import resolve_outcomes

MARKET_CTX = {"regime": "BULL", "mode": "BULL", "vix": 17.0, "spy_vs_50ma": 2.0, "breadth": 0.6}


def _insert_closed_trade(db_path, ticker, entry_date, pnl_dollar, entry_price=100.0):
    trade_id = f"t-{ticker}-{entry_date}"
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """INSERT INTO trades (id, ticker, entry_price, position_size, shares,
               entry_date, strategy, status, exit_price, exit_value, pnl_dollar)
               VALUES (?, ?, ?, ?, ?, ?, ?, 'CLOSED', ?, ?, ?)""",
            (trade_id, ticker, entry_price, 1000.0, 10.0,
             entry_date, "Pullback", entry_price * 1.05, 1050.0, pnl_dollar),
        )
        conn.commit()
    return trade_id


def _old_signal(db_path, ticker, days_old=5):
    run_at_dt = datetime.now(timezone.utc) - timedelta(days=days_old)
    run_at = run_at_dt.isoformat()
    scan_run_id = open_scan_run("hourly", MARKET_CTX, "top_momentum")
    # backdate run_at
    with sqlite3.connect(db_path) as conn:
        conn.execute("UPDATE scan_runs SET run_at=? WHERE id=?", (run_at, scan_run_id))
        conn.commit()
    write_candidates(scan_run_id, [{"ticker": ticker, "strategy": "Pullback",
                                     "composite_score": 0.8, "entry": 100.0,
                                     "stop": 95.0, "target": 112.0}])
    with sqlite3.connect(db_path) as conn:
        sig_id = conn.execute(
            "SELECT id FROM signal_log WHERE scan_run_id=?", (scan_run_id,)
        ).fetchone()[0]
        conn.execute("UPDATE signal_log SET scan_run_id=? WHERE id=?", (scan_run_id, sig_id))
        conn.commit()
    return scan_run_id


def test_win_outcome_back_filled(db_path):
    entry_date = (datetime.now() - timedelta(days=4)).strftime("%Y-%m-%d")
    _insert_closed_trade(db_path, "NVDA", entry_date, pnl_dollar=500.0)
    _old_signal(db_path, "NVDA", days_old=5)
    resolve_outcomes()
    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT outcome FROM signal_log WHERE ticker='NVDA'"
        ).fetchone()
    assert row[0] == "win"


def test_loss_outcome_back_filled(db_path):
    entry_date = (datetime.now() - timedelta(days=4)).strftime("%Y-%m-%d")
    _insert_closed_trade(db_path, "CRWD", entry_date, pnl_dollar=-200.0)
    _old_signal(db_path, "CRWD", days_old=5)
    resolve_outcomes()
    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT outcome FROM signal_log WHERE ticker='CRWD'"
        ).fetchone()
    assert row[0] == "loss"


def test_expired_outcome_after_window(db_path):
    _old_signal(db_path, "AXON", days_old=15)
    resolve_outcomes()
    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT outcome FROM signal_log WHERE ticker='AXON'"
        ).fetchone()
    assert row[0] == "expired"


def test_recent_signal_not_resolved(db_path):
    # Signal only 1 day old — too fresh, should stay NULL
    _old_signal(db_path, "PLTR", days_old=1)
    resolve_outcomes()
    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT outcome FROM signal_log WHERE ticker='PLTR'"
        ).fetchone()
    assert row[0] is None
