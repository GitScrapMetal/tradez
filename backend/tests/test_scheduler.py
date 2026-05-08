import sqlite3
from unittest.mock import MagicMock, patch
from services.scheduler import run_scheduled_scan


def test_scan_run_row_created_after_scan(db_path):
    mock_result = {
        "setups": [{"ticker": "NVDA", "strategy": "Pullback", "composite_score": 0.82,
                    "entry": 120.0, "stop": 114.0, "target": 135.0, "risk_reward": 2.5,
                    "rs_percentile": 91, "sector": "Technology", "setup_quality": "A",
                    "grade": "A"}],
        "top_picks": [],
        "scan_stats": {"scanned": 50, "found": 1, "elapsed_seconds": 8.0},
        "market_context": {"regime": "BULL", "vix": 17.0, "spy_vs_50ma": 3.0, "breadth": 0.6,
                           "mode": "BULL", "risk_multiplier": 1.2},
    }
    mock_verdict = [{"ticker": "NVDA", "score": 82, "verdict": "go",
                     "reasoning": "Good.", "flags": [], "critic_verdict": "go"}]
    with patch("services.scheduler._is_market_hours", return_value=True), \
         patch("services.scheduler.run_scan_service", return_value=mock_result), \
         patch("services.scheduler.evaluate_signals", return_value=mock_verdict), \
         patch("services.scheduler.send_scan_alert"):
        run_scheduled_scan("hourly")
    with sqlite3.connect(db_path) as conn:
        count = conn.execute("SELECT COUNT(*) FROM scan_runs").fetchone()[0]
    assert count == 1


def test_suppressed_signals_not_alerted(db_path):
    mock_result = {
        "setups": [
            {"ticker": "NVDA", "strategy": "Pullback", "composite_score": 0.82,
             "entry": 120.0, "stop": 114.0, "target": 135.0, "risk_reward": 2.5,
             "rs_percentile": 91, "sector": "Technology", "setup_quality": "A", "grade": "A"},
            {"ticker": "CRWD", "strategy": "Breakout", "composite_score": 0.61,
             "entry": 85.0, "stop": 81.0, "target": 95.0, "risk_reward": 2.5,
             "rs_percentile": 77, "sector": "Technology", "setup_quality": "B", "grade": "B"},
        ],
        "top_picks": [],
        "scan_stats": {"scanned": 50, "found": 2, "elapsed_seconds": 8.0},
        "market_context": {"regime": "BULL", "vix": 17.0, "spy_vs_50ma": 3.0, "breadth": 0.6,
                           "mode": "BULL", "risk_multiplier": 1.2},
    }
    mock_verdicts = [
        {"ticker": "NVDA", "verdict": "go", "score": 82, "reasoning": "Good.", "flags": [], "critic_verdict": "go"},
        {"ticker": "CRWD", "verdict": "suppress", "score": 44, "reasoning": "Earnings.", "flags": [], "critic_verdict": "suppress"},
    ]
    alerted_tickers = []

    def capture_alert(setups, ctx):
        alerted_tickers.extend([s["ticker"] for s in setups])

    with patch("services.scheduler._is_market_hours", return_value=True), \
         patch("services.scheduler.run_scan_service", return_value=mock_result), \
         patch("services.scheduler.evaluate_signals", return_value=mock_verdicts), \
         patch("services.scheduler.send_scan_alert", side_effect=capture_alert):
        run_scheduled_scan("hourly")

    assert "NVDA" in alerted_tickers
    assert "CRWD" not in alerted_tickers
