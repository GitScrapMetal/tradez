import sqlite3
from db.database import init_db


def test_scan_runs_table_created(db_path):
    with sqlite3.connect(db_path) as conn:
        tables = {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()}
    assert "scan_runs" in tables


def test_signal_log_table_created(db_path):
    with sqlite3.connect(db_path) as conn:
        tables = {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()}
    assert "signal_log" in tables


def test_performance_summaries_table_created(db_path):
    with sqlite3.connect(db_path) as conn:
        tables = {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()}
    assert "performance_summaries" in tables


def test_signal_log_has_critic_columns(db_path):
    with sqlite3.connect(db_path) as conn:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(signal_log)").fetchall()}
    assert {"critic_score", "critic_verdict", "critic_reasoning", "critic_flags", "alerted"}.issubset(cols)


def test_signal_log_has_outcome_columns(db_path):
    with sqlite3.connect(db_path) as conn:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(signal_log)").fetchall()}
    assert {"outcome", "outcome_pct", "outcome_days", "outcome_recorded_at"}.issubset(cols)
