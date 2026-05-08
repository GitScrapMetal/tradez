"""
Nightly outcome resolver: back-fills signal_log.outcome from closed trades.
Pure Python, no external calls.
"""
import logging
import os
from datetime import datetime, timedelta, timezone

from db.database import get_connection

logger = logging.getLogger(__name__)

MATCH_WINDOW_DAYS = int(os.environ.get("OUTCOME_MATCH_WINDOW_DAYS", "3"))
EXPIRY_DAYS = int(os.environ.get("OUTCOME_EXPIRY_DAYS", "10"))
MIN_SIGNAL_AGE_DAYS = 2


def resolve_outcomes() -> None:
    """
    For each unresolved signal_log row older than MIN_SIGNAL_AGE_DAYS:
    - Match to a closed trade (same ticker, entry_date within MATCH_WINDOW_DAYS).
    - If matched and closed: back-fill outcome win/loss + outcome_pct + outcome_days.
    - If no match and older than EXPIRY_DAYS: mark expired.
    """
    cutoff_fresh = (datetime.now(timezone.utc) - timedelta(days=MIN_SIGNAL_AGE_DAYS)).isoformat()
    cutoff_expiry = (datetime.now(timezone.utc) - timedelta(days=EXPIRY_DAYS)).isoformat()

    try:
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT sl.id, sl.ticker, sr.run_at
                FROM signal_log sl
                JOIN scan_runs sr ON sl.scan_run_id = sr.id
                WHERE sl.outcome IS NULL
                  AND sr.run_at < ?
                """,
                (cutoff_fresh,),
            ).fetchall()
    except Exception:
        logger.exception("outcome_resolver: failed to fetch unresolved signals")
        return

    resolved = 0
    expired = 0

    for sig_id, ticker, run_at_str in rows:
        try:
            run_at = datetime.fromisoformat(run_at_str.replace("Z", "+00:00"))
        except Exception:
            continue

        window_start = (run_at - timedelta(days=MATCH_WINDOW_DAYS)).strftime("%Y-%m-%d")
        window_end = (run_at + timedelta(days=MATCH_WINDOW_DAYS)).strftime("%Y-%m-%d")

        try:
            with get_connection() as conn:
                trade = conn.execute(
                    """
                    SELECT entry_date, entry_price, exit_price, pnl_dollar, exit_date
                    FROM trades
                    WHERE ticker=?
                      AND UPPER(COALESCE(status,'OPEN'))='CLOSED'
                      AND entry_date >= ?
                      AND entry_date <= ?
                    ORDER BY entry_date ASC
                    LIMIT 1
                    """,
                    (ticker, window_start, window_end),
                ).fetchone()

                if trade:
                    entry_date, entry_price, exit_price, pnl_dollar, exit_date = trade
                    outcome = "win" if (pnl_dollar or 0) > 0 else "loss"
                    outcome_pct = None
                    if entry_price and exit_price and entry_price > 0:
                        outcome_pct = round((exit_price - entry_price) / entry_price * 100, 2)
                    outcome_days = None
                    if entry_date and exit_date:
                        try:
                            d0 = datetime.strptime(entry_date, "%Y-%m-%d")
                            d1 = datetime.strptime(exit_date, "%Y-%m-%d")
                            outcome_days = max(0, (d1 - d0).days)
                        except Exception:
                            pass
                    conn.execute(
                        """
                        UPDATE signal_log
                        SET outcome=?, outcome_pct=?, outcome_days=?,
                            outcome_recorded_at=datetime('now')
                        WHERE id=?
                        """,
                        (outcome, outcome_pct, outcome_days, sig_id),
                    )
                    conn.commit()
                    resolved += 1

                elif run_at_str < cutoff_expiry:
                    conn.execute(
                        "UPDATE signal_log SET outcome='expired', outcome_recorded_at=datetime('now') WHERE id=?",
                        (sig_id,),
                    )
                    conn.commit()
                    expired += 1

        except Exception:
            logger.exception("outcome_resolver: failed to process signal %s", sig_id)

    logger.info("outcome_resolver: resolved=%d expired=%d", resolved, expired)
