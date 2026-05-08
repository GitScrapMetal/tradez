import json
import sqlite3
from unittest.mock import MagicMock, patch
from services.run_logger import open_scan_run, write_candidates
from services.critic import evaluate_signals

MARKET_CTX = {"regime": "BULL", "mode": "BULL", "vix": 17.4,
              "spy_vs_50ma": 3.2, "breadth": 0.54, "entry_bias": "favorable"}

SIGNALS = [
    {"ticker": "NVDA", "strategy": "Pullback", "composite_score": 0.82,
     "entry": 120.0, "stop": 114.0, "target": 135.0, "risk_reward": 2.5,
     "rs_percentile": 91, "sector": "Technology", "days_to_earnings": None,
     "gap_risk_score": 20, "setup_quality": "A"},
    {"ticker": "CRWD", "strategy": "Breakout", "composite_score": 0.61,
     "entry": 85.0, "stop": 81.0, "target": 95.0, "risk_reward": 2.5,
     "rs_percentile": 77, "sector": "Technology", "days_to_earnings": 4,
     "gap_risk_score": 45, "setup_quality": "B"},
]


def _make_mock_response(verdicts):
    mock_resp = MagicMock()
    mock_resp.content = [MagicMock(text=json.dumps({"verdicts": verdicts}))]
    return mock_resp


def test_returns_verdict_for_each_signal(db_path):
    scan_run_id = open_scan_run("hourly", MARKET_CTX, "top_momentum")
    write_candidates(scan_run_id, SIGNALS)
    mock_verdicts = [
        {"ticker": "NVDA", "score": 82, "verdict": "go",
         "reasoning": "Strong setup.", "flags": []},
        {"ticker": "CRWD", "score": 44, "verdict": "suppress",
         "reasoning": "Earnings in 4 days.", "flags": ["earnings_risk"]},
    ]
    with patch("services.critic._get_client") as mock_get:
        mock_client = MagicMock()
        mock_client.messages.create.return_value = _make_mock_response(mock_verdicts)
        mock_get.return_value = mock_client
        verdicts = evaluate_signals(scan_run_id, SIGNALS, MARKET_CTX)
    assert len(verdicts) == 2
    assert verdicts[0]["verdict"] == "go"
    assert verdicts[1]["verdict"] == "suppress"


def test_verdicts_written_to_signal_log(db_path):
    scan_run_id = open_scan_run("hourly", MARKET_CTX, "top_momentum")
    write_candidates(scan_run_id, SIGNALS)
    mock_verdicts = [
        {"ticker": "NVDA", "score": 82, "verdict": "go", "reasoning": "Good.", "flags": []},
        {"ticker": "CRWD", "score": 44, "verdict": "suppress", "reasoning": "Bad.", "flags": ["earnings_risk"]},
    ]
    with patch("services.critic._get_client") as mock_get:
        mock_client = MagicMock()
        mock_client.messages.create.return_value = _make_mock_response(mock_verdicts)
        mock_get.return_value = mock_client
        evaluate_signals(scan_run_id, SIGNALS, MARKET_CTX)
    with sqlite3.connect(db_path) as conn:
        rows = conn.execute(
            "SELECT ticker, critic_verdict, critic_score FROM signal_log WHERE scan_run_id=?",
            (scan_run_id,)
        ).fetchall()
    verdicts_map = {r[0]: (r[1], r[2]) for r in rows}
    assert verdicts_map["NVDA"] == ("go", 82)
    assert verdicts_map["CRWD"] == ("suppress", 44)


def test_fallback_on_api_error(db_path):
    scan_run_id = open_scan_run("hourly", MARKET_CTX, "top_momentum")
    write_candidates(scan_run_id, SIGNALS)
    with patch("services.critic._get_client") as mock_get:
        mock_client = MagicMock()
        mock_client.messages.create.side_effect = Exception("API timeout")
        mock_get.return_value = mock_client
        verdicts = evaluate_signals(scan_run_id, SIGNALS, MARKET_CTX)
    # NVDA composite_score 0.82 >= 0.65 → go; CRWD 0.61 < 0.65 → suppress
    assert verdicts[0]["verdict"] == "go"
    assert verdicts[0]["critic_verdict"] == "fallback_threshold"
    assert verdicts[1]["verdict"] == "suppress"
    assert verdicts[1]["critic_verdict"] == "fallback_threshold"
