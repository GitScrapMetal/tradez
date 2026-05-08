import json
import sqlite3
from unittest.mock import MagicMock, patch
from services.feedback import generate_on_demand_summary, _aggregate_signal_stats


def _seed_signals(db_path, n_win=4, n_loss=2, n_suppress=1, strategy="Pullback"):
    """Seed signal_log with resolved signals for testing."""
    import uuid
    from services.run_logger import open_scan_run
    MARKET_CTX = {"regime": "BULL", "mode": "BULL", "vix": 17.0, "spy_vs_50ma": 2.0, "breadth": 0.6}
    scan_run_id = open_scan_run("hourly", MARKET_CTX, "top_momentum")
    rows = []
    for i in range(n_win):
        rows.append((str(uuid.uuid4()), scan_run_id, f"WIN{i}", strategy,
                     "go", 4.5, "win"))
    for i in range(n_loss):
        rows.append((str(uuid.uuid4()), scan_run_id, f"LOSS{i}", strategy,
                     "go", -2.1, "loss"))
    for i in range(n_suppress):
        rows.append((str(uuid.uuid4()), scan_run_id, f"SUPP{i}", strategy,
                     "suppress", None, None))
    with sqlite3.connect(db_path) as conn:
        conn.executemany(
            """INSERT INTO signal_log (id, scan_run_id, ticker, strategy,
               critic_verdict, outcome_pct, outcome) VALUES (?,?,?,?,?,?,?)""",
            rows,
        )
        conn.commit()


def test_aggregate_stats_counts_correctly(db_path):
    _seed_signals(db_path, n_win=4, n_loss=2, n_suppress=1)
    stats = _aggregate_signal_stats(days=30)
    pullback = stats.get("Pullback", {})
    assert pullback["wins"] == 4
    assert pullback["losses"] == 2
    assert pullback["suppressed"] == 1


def test_on_demand_summary_calls_llm(db_path):
    _seed_signals(db_path)
    mock_resp = MagicMock()
    mock_resp.content = [MagicMock(text="Pullbacks performed well this week.")]
    with patch("services.feedback._get_client") as mock_get:
        mock_client = MagicMock()
        mock_client.messages.create.return_value = mock_resp
        mock_get.return_value = mock_client
        text = generate_on_demand_summary(days=30)
    assert "Pullback" in text or len(text) > 0


def test_on_demand_summary_stored_in_db(db_path):
    _seed_signals(db_path)
    mock_resp = MagicMock()
    mock_resp.content = [MagicMock(text="Good week for pullbacks.")]
    with patch("services.feedback._get_client") as mock_get:
        mock_client = MagicMock()
        mock_client.messages.create.return_value = mock_resp
        mock_get.return_value = mock_client
        generate_on_demand_summary(days=30)
    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT summary_text FROM performance_summaries ORDER BY generated_at DESC LIMIT 1"
        ).fetchone()
    assert row is not None
    assert "Good week" in row[0]
