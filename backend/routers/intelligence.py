"""
Intelligence API: exposes signal_log, scan_runs, and performance_summaries.
"""
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter

from db.database import get_connection
from services import feedback as feedback_svc

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/intelligence", tags=["intelligence"])


@router.get("/signals")
def get_signals(
    limit: int = 50,
    run_id: Optional[str] = None,
    verdict: Optional[str] = None,
    since: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Return signal_log rows, newest first."""
    clauses = []
    params: List[Any] = []

    if run_id:
        clauses.append("sl.scan_run_id = ?")
        params.append(run_id)
    if verdict and verdict != "all":
        clauses.append("sl.critic_verdict = ?")
        params.append(verdict)
    if since:
        clauses.append("sr.run_at >= ?")
        params.append(since)

    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    query = f"""
        SELECT sl.id, sl.scan_run_id, sl.ticker, sl.strategy, sl.grade,
               sl.composite_score, sl.entry, sl.stop, sl.target, sl.risk_reward,
               sl.rs_percentile, sl.sector, sl.vix_regime, sl.earnings_days,
               sl.gap_risk_score, sl.critic_score, sl.critic_verdict,
               sl.critic_reasoning, sl.critic_flags, sl.alerted,
               sl.outcome, sl.outcome_pct, sl.outcome_days,
               sr.run_at, sr.regime, sr.mode
        FROM signal_log sl
        JOIN scan_runs sr ON sl.scan_run_id = sr.id
        {where}
        ORDER BY sr.run_at DESC
        LIMIT ?
    """
    params.append(limit)

    try:
        with get_connection() as conn:
            rows = conn.execute(query, params).fetchall()
    except Exception:
        logger.exception("intelligence: failed to fetch signals")
        return []

    keys = [
        "id", "scan_run_id", "ticker", "strategy", "grade", "composite_score",
        "entry", "stop", "target", "risk_reward", "rs_percentile", "sector",
        "vix_regime", "earnings_days", "gap_risk_score", "critic_score",
        "critic_verdict", "critic_reasoning", "critic_flags", "alerted",
        "outcome", "outcome_pct", "outcome_days", "run_at", "regime", "mode",
    ]
    return [dict(zip(keys, row)) for row in rows]


@router.get("/runs")
def get_runs(limit: int = 20) -> List[Dict[str, Any]]:
    """Return scan_runs rows, newest first."""
    try:
        with get_connection() as conn:
            rows = conn.execute(
                """SELECT id, run_at, label, regime, mode, vix, spy_vs_50ma, breadth,
                          universe, candidates_n, alerted_n, suppressed_n, elapsed_s
                   FROM scan_runs ORDER BY run_at DESC LIMIT ?""",
                (limit,),
            ).fetchall()
    except Exception:
        logger.exception("intelligence: failed to fetch runs")
        return []

    keys = ["id", "run_at", "label", "regime", "mode", "vix", "spy_vs_50ma",
            "breadth", "universe", "candidates_n", "alerted_n", "suppressed_n", "elapsed_s"]
    return [dict(zip(keys, row)) for row in rows]


@router.get("/summary")
def get_summary() -> Optional[Dict[str, Any]]:
    """Return the latest performance_summaries row."""
    try:
        with get_connection() as conn:
            row = conn.execute(
                """SELECT id, generated_at, period_days, summary_text, stats_json
                   FROM performance_summaries ORDER BY generated_at DESC LIMIT 1"""
            ).fetchone()
    except Exception:
        logger.exception("intelligence: failed to fetch summary")
        return None

    if not row:
        return None
    return {
        "id": row[0], "generated_at": row[1], "period_days": row[2],
        "summary_text": row[3], "stats_json": row[4],
    }


@router.post("/summary/generate")
def generate_summary(days: int = 7) -> Dict[str, Any]:
    """Trigger on-demand LLM summary generation."""
    text = feedback_svc.generate_on_demand_summary(days=days)
    return {"summary_text": text}


@router.get("/stats")
def get_stats() -> Dict[str, Any]:
    """Aggregated stats for the Intelligence page header."""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    seven_days_ago = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()

    stats: Dict[str, Any] = {
        "scans_today": 0,
        "alerts_today": 0,
        "suppressed_today": 0,
        "win_rate_7d": None,
        "regime": "UNKNOWN",
        "mode": "NEUTRAL",
        "vix": None,
    }
    try:
        with get_connection() as conn:
            # Today's scan counts
            row = conn.execute(
                """SELECT COUNT(*), COALESCE(SUM(alerted_n),0), COALESCE(SUM(suppressed_n),0)
                   FROM scan_runs WHERE run_at >= ?""",
                (today,),
            ).fetchone()
            if row:
                stats["scans_today"] = row[0]
                stats["alerts_today"] = row[1]
                stats["suppressed_today"] = row[2]

            # Latest regime
            latest = conn.execute(
                "SELECT regime, mode, vix FROM scan_runs ORDER BY run_at DESC LIMIT 1"
            ).fetchone()
            if latest:
                stats["regime"] = latest[0] or "UNKNOWN"
                stats["mode"] = latest[1] or "NEUTRAL"
                stats["vix"] = latest[2]

            # 7-day win rate (alerted signals only)
            wr_row = conn.execute(
                """
                SELECT
                    SUM(CASE WHEN sl.outcome='win' THEN 1 ELSE 0 END) * 1.0 /
                    NULLIF(SUM(CASE WHEN sl.outcome IN ('win','loss') THEN 1 ELSE 0 END), 0)
                FROM signal_log sl
                JOIN scan_runs sr ON sl.scan_run_id = sr.id
                WHERE sr.run_at >= ?
                  AND sl.critic_verdict IN ('go', 'fallback_threshold')
                """,
                (seven_days_ago,),
            ).fetchone()
            if wr_row and wr_row[0] is not None:
                stats["win_rate_7d"] = round(wr_row[0] * 100, 1)

    except Exception:
        logger.exception("intelligence: failed to compute stats")

    return stats
