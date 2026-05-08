"""
Run logger: writes scan_runs and signal_log rows. Pure Python, no external calls.
All DB writes are wrapped in try/except so a logging failure never kills a scan.
"""
import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List

from db.database import get_connection

logger = logging.getLogger(__name__)


def open_scan_run(label: str, market_ctx: Dict[str, Any], universe: str) -> str:
    """Insert a scan_runs row. Returns the new scan_run_id."""
    scan_run_id = str(uuid.uuid4())
    run_at = datetime.now(timezone.utc).isoformat()
    try:
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO scan_runs
                    (id, run_at, label, regime, mode, vix, spy_vs_50ma, breadth, universe,
                     candidates_n, alerted_n, suppressed_n)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, 0)
                """,
                (
                    scan_run_id,
                    run_at,
                    label,
                    market_ctx.get("regime"),
                    market_ctx.get("mode"),
                    market_ctx.get("vix"),
                    market_ctx.get("spy_vs_50ma"),
                    market_ctx.get("breadth"),
                    universe,
                ),
            )
            conn.commit()
    except Exception:
        logger.exception("run_logger: failed to open scan_run")
    return scan_run_id


def write_candidates(scan_run_id: str, signals: List[Dict[str, Any]]) -> None:
    """Insert one signal_log row per candidate. Critic fields are NULL."""
    if not signals:
        return
    rows = [
        (
            str(uuid.uuid4()),
            scan_run_id,
            s.get("ticker", ""),
            s.get("strategy"),
            s.get("setup_quality", s.get("grade")),
            s.get("composite_score"),
            s.get("entry"),
            s.get("stop"),
            s.get("target"),
            s.get("risk_reward"),
            s.get("rs_percentile", s.get("rs_rating")),
            s.get("sector"),
            s.get("vix_regime"),
            s.get("days_to_earnings"),
            s.get("gap_risk_score"),
        )
        for s in signals
    ]
    try:
        with get_connection() as conn:
            conn.executemany(
                """
                INSERT INTO signal_log
                    (id, scan_run_id, ticker, strategy, grade, composite_score,
                     entry, stop, target, risk_reward, rs_percentile, sector,
                     vix_regime, earnings_days, gap_risk_score)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )
            conn.execute(
                "UPDATE scan_runs SET candidates_n=? WHERE id=?",
                (len(signals), scan_run_id),
            )
            conn.commit()
    except Exception:
        logger.exception("run_logger: failed to write candidates for scan_run %s", scan_run_id)


def close_scan_run(
    scan_run_id: str, alerted_n: int, suppressed_n: int, elapsed_s: float
) -> None:
    """Update the scan_runs row with final counts and elapsed time."""
    try:
        with get_connection() as conn:
            conn.execute(
                """
                UPDATE scan_runs
                SET alerted_n=?, suppressed_n=?, elapsed_s=?
                WHERE id=?
                """,
                (alerted_n, suppressed_n, elapsed_s, scan_run_id),
            )
            conn.commit()
    except Exception:
        logger.exception("run_logger: failed to close scan_run %s", scan_run_id)
