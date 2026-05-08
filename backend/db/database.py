"""
SQLite database initialization and connection helpers.
"""
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_DIR = Path(__file__).resolve().parent
DB_PATH = os.environ.get("TRADES_DB_PATH", str(DB_DIR / "trades.db"))


def get_db_path() -> str:
    return DB_PATH


@contextmanager
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_db() -> None:
    """Initialize SQLite DB (idempotent)."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS trades (
            id TEXT PRIMARY KEY,
            ticker TEXT NOT NULL,
            entry_price REAL,
            position_size REAL,
            shares REAL,
            entry_date TEXT,
            strategy TEXT,
            notes TEXT,
            status TEXT DEFAULT 'OPEN',
            exit_price REAL,
            exit_value REAL,
            exit_date TEXT,
            pnl_dollar REAL,
            pnl_percent REAL,
            taxes REAL,
            tax_status TEXT
        );
        """)
        conn.execute("""
        CREATE TABLE IF NOT EXISTS trade_notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            trade_id TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            note TEXT NOT NULL,
            FOREIGN KEY (trade_id) REFERENCES trades(id)
        );
        """)
        conn.execute("""
        CREATE TABLE IF NOT EXISTS app_settings (
            key TEXT PRIMARY KEY,
            value TEXT
        );
        """)
        conn.execute("""
        CREATE TABLE IF NOT EXISTS alerts_sent (
            trade_id TEXT NOT NULL,
            alert_type TEXT NOT NULL,
            level REAL,
            price REAL,
            timestamp TEXT NOT NULL,
            PRIMARY KEY (trade_id, alert_type)
        );
        """)
        conn.execute("""
        CREATE TABLE IF NOT EXISTS scan_runs (
            id            TEXT PRIMARY KEY,
            run_at        TEXT NOT NULL,
            label         TEXT NOT NULL,
            regime        TEXT,
            mode          TEXT,
            vix           REAL,
            spy_vs_50ma   REAL,
            breadth       REAL,
            universe      TEXT,
            candidates_n  INTEGER DEFAULT 0,
            alerted_n     INTEGER DEFAULT 0,
            suppressed_n  INTEGER DEFAULT 0,
            elapsed_s     REAL
        );
        """)
        conn.execute("""
        CREATE TABLE IF NOT EXISTS signal_log (
            id               TEXT PRIMARY KEY,
            scan_run_id      TEXT NOT NULL,
            ticker           TEXT NOT NULL,
            strategy         TEXT,
            grade            TEXT,
            composite_score  REAL,
            entry            REAL,
            stop             REAL,
            target           REAL,
            risk_reward      REAL,
            rs_percentile    INTEGER,
            sector           TEXT,
            vix_regime       TEXT,
            earnings_days    INTEGER,
            gap_risk_score   INTEGER,
            critic_score     INTEGER,
            critic_verdict   TEXT,
            critic_reasoning TEXT,
            critic_flags     TEXT,
            alerted          INTEGER DEFAULT 0,
            outcome          TEXT,
            outcome_pct      REAL,
            outcome_days     INTEGER,
            outcome_recorded_at TEXT,
            FOREIGN KEY (scan_run_id) REFERENCES scan_runs(id)
        );
        """)
        conn.execute("""
        CREATE TABLE IF NOT EXISTS performance_summaries (
            id           TEXT PRIMARY KEY,
            generated_at TEXT NOT NULL,
            period_days  INTEGER NOT NULL,
            summary_text TEXT NOT NULL,
            stats_json   TEXT
        );
        """)
        cols = [r[1] for r in conn.execute("PRAGMA table_info(trades);").fetchall()]
        if "stop_price" not in cols:
            conn.execute("ALTER TABLE trades ADD COLUMN stop_price REAL;")
        if "target_price" not in cols:
            conn.execute("ALTER TABLE trades ADD COLUMN target_price REAL;")
        if "grade" not in cols:
            conn.execute("ALTER TABLE trades ADD COLUMN grade TEXT;")
        if "sector" not in cols:
            conn.execute("ALTER TABLE trades ADD COLUMN sector TEXT;")
        if "market_mode" not in cols:
            conn.execute("ALTER TABLE trades ADD COLUMN market_mode TEXT;")
        conn.commit()


