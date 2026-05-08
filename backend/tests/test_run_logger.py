import sqlite3
from datetime import datetime
from services.run_logger import open_scan_run, write_candidates, close_scan_run


MARKET_CTX = {
    "regime": "BULL",
    "mode": "BULL",
    "vix": 17.4,
    "spy_vs_50ma": 3.2,
    "breadth": 0.54,
}

SAMPLE_SIGNALS = [
    {
        "ticker": "NVDA",
        "strategy": "Pullback",
        "setup_quality": "A",
        "composite_score": 0.82,
        "entry": 120.0,
        "stop": 114.0,
        "target": 135.0,
        "risk_reward": 2.5,
        "rs_percentile": 91,
        "sector": "Technology",
        "vix_regime": "CALM",
        "days_to_earnings": None,
        "gap_risk_score": 20,
    },
    {
        "ticker": "CRWD",
        "strategy": "Breakout",
        "setup_quality": "B",
        "composite_score": 0.61,
        "entry": 85.0,
        "stop": 81.0,
        "target": 95.0,
        "risk_reward": 2.5,
        "rs_percentile": 77,
        "sector": "Technology",
        "vix_regime": "CALM",
        "days_to_earnings": 4,
        "gap_risk_score": 45,
    },
]


def test_open_scan_run_returns_uuid(db_path):
    scan_run_id = open_scan_run("hourly", MARKET_CTX, "top_momentum")
    assert isinstance(scan_run_id, str)
    assert len(scan_run_id) == 36  # uuid4


def test_open_scan_run_writes_row(db_path):
    scan_run_id = open_scan_run("hourly", MARKET_CTX, "top_momentum")
    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT label, regime, vix FROM scan_runs WHERE id=?", (scan_run_id,)
        ).fetchone()
    assert row[0] == "hourly"
    assert row[1] == "BULL"
    assert row[2] == 17.4


def test_write_candidates_inserts_rows(db_path):
    scan_run_id = open_scan_run("hourly", MARKET_CTX, "top_momentum")
    write_candidates(scan_run_id, SAMPLE_SIGNALS)
    with sqlite3.connect(db_path) as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM signal_log WHERE scan_run_id=?", (scan_run_id,)
        ).fetchone()[0]
    assert count == 2


def test_write_candidates_critic_fields_null(db_path):
    scan_run_id = open_scan_run("hourly", MARKET_CTX, "top_momentum")
    write_candidates(scan_run_id, SAMPLE_SIGNALS)
    with sqlite3.connect(db_path) as conn:
        rows = conn.execute(
            "SELECT critic_verdict FROM signal_log WHERE scan_run_id=?", (scan_run_id,)
        ).fetchall()
    assert all(r[0] is None for r in rows)


def test_close_scan_run_updates_counts(db_path):
    scan_run_id = open_scan_run("hourly", MARKET_CTX, "top_momentum")
    close_scan_run(scan_run_id, alerted_n=1, suppressed_n=1, elapsed_s=12.3)
    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT alerted_n, suppressed_n, elapsed_s FROM scan_runs WHERE id=?",
            (scan_run_id,)
        ).fetchone()
    assert row[0] == 1
    assert row[1] == 1
    assert abs(row[2] - 12.3) < 0.01


def test_write_candidates_handles_empty_list(db_path):
    scan_run_id = open_scan_run("hourly", MARKET_CTX, "top_momentum")
    write_candidates(scan_run_id, [])  # should not raise
    with sqlite3.connect(db_path) as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM signal_log WHERE scan_run_id=?", (scan_run_id,)
        ).fetchone()[0]
    assert count == 0
