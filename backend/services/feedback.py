"""
Feedback service: generates LLM performance summaries from signal_log outcomes.
"""
import json
import logging
import os
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict

import anthropic

from db.database import get_connection

logger = logging.getLogger(__name__)

MODEL = "claude-sonnet-4-6"
UNDERPERFORM_WIN_RATE = float(os.environ.get("FEEDBACK_UNDERPERFORM_THRESHOLD", "0.35"))
UNDERPERFORM_MIN_SAMPLE = int(os.environ.get("FEEDBACK_UNDERPERFORM_MIN_SAMPLE", "5"))

SYSTEM_PROMPT = """You are a trading performance analyst for a swing trading signal system. \
Summarize the signal performance data provided in 3-4 sentences. Be direct and actionable. \
Mention which strategies performed well and which underperformed. \
If any strategy has a win rate below 35% with at least 5 samples, explicitly flag it \
with a recommendation to reduce its weight or pause it until conditions improve. \
End with one forward-looking sentence about what to watch for."""


def _get_client() -> anthropic.Anthropic:
    return anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))


def _aggregate_signal_stats(days: int = 7) -> Dict[str, Any]:
    """
    Aggregate signal_log by strategy for the past `days` days.
    Includes ALL signals regardless of composite_score.
    Returns dict keyed by strategy with wins, losses, suppressed, total, avg_win_pct.
    """
    since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    stats: Dict[str, Any] = {}
    try:
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT sl.strategy, sl.critic_verdict, sl.outcome, sl.outcome_pct
                FROM signal_log sl
                JOIN scan_runs sr ON sl.scan_run_id = sr.id
                WHERE sr.run_at >= ?
                """,
                (since,),
            ).fetchall()
    except Exception:
        logger.exception("feedback: failed to aggregate stats")
        return {}

    for strategy, verdict, outcome, pct in rows:
        if not strategy:
            continue
        s = stats.setdefault(strategy, {"wins": 0, "losses": 0, "suppressed": 0,
                                        "win_pcts": [], "total_alerted": 0})
        if verdict == "suppress":
            s["suppressed"] += 1
        else:
            s["total_alerted"] += 1
            if outcome == "win":
                s["wins"] += 1
                if pct is not None:
                    s["win_pcts"].append(pct)
            elif outcome == "loss":
                s["losses"] += 1

    for s in stats.values():
        resolved = s["wins"] + s["losses"]
        s["win_rate"] = round(s["wins"] / resolved, 2) if resolved > 0 else None
        s["avg_win_pct"] = round(sum(s["win_pcts"]) / len(s["win_pcts"]), 1) if s["win_pcts"] else None
        del s["win_pcts"]

    return stats


def _build_stats_text(stats: Dict[str, Any], days: int) -> str:
    lines = [f"Signal performance summary — past {days} days:"]
    for strat, s in stats.items():
        resolved = s["wins"] + s["losses"]
        wr_str = f"{round(s['win_rate']*100)}%" if s["win_rate"] is not None else "unresolved"
        lines.append(
            f"  {strat}: {s['wins']}W/{s['losses']}L ({wr_str} win rate), "
            f"{s['suppressed']} suppressed, avg win {s['avg_win_pct'] or 'n/a'}%"
        )
        if s["win_rate"] is not None and s["win_rate"] < UNDERPERFORM_WIN_RATE and resolved >= UNDERPERFORM_MIN_SAMPLE:
            lines.append(f"    ⚠ {strat} win rate below {int(UNDERPERFORM_WIN_RATE*100)}% threshold — flag for review")
    return "\n".join(lines)


def _store_summary(text: str, stats: Dict[str, Any], days: int) -> None:
    try:
        with get_connection() as conn:
            conn.execute(
                """INSERT INTO performance_summaries (id, generated_at, period_days, summary_text, stats_json)
                   VALUES (?, ?, ?, ?, ?)""",
                (str(uuid.uuid4()), datetime.now(timezone.utc).isoformat(),
                 days, text, json.dumps(stats)),
            )
            conn.commit()
    except Exception:
        logger.exception("feedback: failed to store summary")


def _generate(days: int) -> str:
    stats = _aggregate_signal_stats(days)
    if not stats:
        summary = "No resolved signal data available for this period."
        _store_summary(summary, {}, days)
        return summary

    stats_text = _build_stats_text(stats, days)
    try:
        client = _get_client()
        response = client.messages.create(
            model=MODEL,
            max_tokens=512,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": stats_text}],
        )
        summary = response.content[0].text.strip()
    except Exception:
        logger.exception("feedback: LLM call failed")
        summary = stats_text  # fallback: return raw stats

    _store_summary(summary, stats, days)
    return summary


def generate_weekly_summary(days: int = 7) -> str:
    """Called by APScheduler every Monday 6 AM ET."""
    logger.info("feedback: generating weekly summary (days=%d)", days)
    return _generate(days)


def generate_on_demand_summary(days: int = 7) -> str:
    """Called by POST /api/intelligence/summary/generate."""
    logger.info("feedback: generating on-demand summary (days=%d)", days)
    return _generate(days)
