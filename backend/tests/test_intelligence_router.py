import json
import sqlite3
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
from main import app
from services.run_logger import open_scan_run, write_candidates

client = TestClient(app)

MARKET_CTX = {"regime": "BULL", "mode": "BULL", "vix": 17.0, "spy_vs_50ma": 2.0, "breadth": 0.6}
SIGNALS = [
    {"ticker": "NVDA", "strategy": "Pullback", "composite_score": 0.82,
     "entry": 120.0, "stop": 114.0, "target": 135.0, "risk_reward": 2.5,
     "rs_percentile": 91, "sector": "Technology", "setup_quality": "A"},
]


def test_get_signals_returns_list(db_path):
    scan_run_id = open_scan_run("hourly", MARKET_CTX, "top_momentum")
    write_candidates(scan_run_id, SIGNALS)
    resp = client.get("/api/intelligence/signals?limit=10")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_get_runs_returns_list(db_path):
    open_scan_run("hourly", MARKET_CTX, "top_momentum")
    resp = client.get("/api/intelligence/runs?limit=5")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_get_stats_returns_expected_keys(db_path):
    resp = client.get("/api/intelligence/stats")
    assert resp.status_code == 200
    data = resp.json()
    assert "scans_today" in data
    assert "alerts_today" in data
    assert "win_rate_7d" in data


def test_get_summary_returns_none_when_empty(db_path):
    resp = client.get("/api/intelligence/summary")
    assert resp.status_code == 200
    assert resp.json() is None or resp.json() == {}


def test_post_generate_summary(db_path):
    mock_resp = MagicMock()
    mock_resp.content = [MagicMock(text="Good week.")]
    with patch("services.feedback._get_client") as mock_get:
        mock_client = MagicMock()
        mock_client.messages.create.return_value = mock_resp
        mock_get.return_value = mock_client
        resp = client.post("/api/intelligence/summary/generate")
    assert resp.status_code == 200
    assert "summary_text" in resp.json()
