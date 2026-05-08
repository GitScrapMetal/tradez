"""
LLM critic: evaluates candidate signals via Claude Sonnet before alerts fire.
Falls back to composite_score threshold if the API call fails.
"""
import json
import logging
import os
from typing import Any, Dict, List

import anthropic

from db.database import get_connection

logger = logging.getLogger(__name__)

FALLBACK_THRESHOLD = float(os.environ.get("SCAN_ALERT_FALLBACK_SCORE", "0.65"))
MODEL = "claude-sonnet-4-6"
TIMEOUT = 30

SYSTEM_PROMPT = """You are a swing trading signal critic. You evaluate candidate trade setups \
and decide whether each warrants an alert to the trader.

For each signal, return a JSON verdict with:
- ticker: the ticker symbol
- score: integer 0-100 (confidence this is worth alerting on)
- verdict: "go" or "suppress"
- reasoning: 1-3 sentence explanation
- flags: array of risk labels (e.g. ["earnings_risk", "low_rs", "high_vix", "weak_regime_fit"])

Reason about: earnings proximity (suppress if within 5 days), RS percentile (penalize <40), \
gap risk score (penalize >60), strategy fit to current regime, historical win rate for this \
strategy in this regime from the performance data provided.

Suppress if score < 55. Approve if score >= 55.

Return ONLY valid JSON in this exact format:
{"verdicts": [{"ticker": "X", "score": N, "verdict": "go"|"suppress", "reasoning": "...", "flags": [...]}]}"""


def _get_client() -> anthropic.Anthropic:
    return anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))


def _fetch_recent_outcomes() -> str:
    """Query last 30 resolved signal_log rows and return formatted stats string."""
    try:
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT strategy,
                       COUNT(*) as total,
                       SUM(CASE WHEN outcome='win' THEN 1 ELSE 0 END) as wins,
                       ROUND(AVG(outcome_pct), 1) as avg_pct
                FROM (
                    SELECT strategy, outcome, outcome_pct
                    FROM signal_log
                    WHERE outcome IS NOT NULL AND outcome != 'expired'
                    ORDER BY rowid DESC
                    LIMIT 30
                ) recent
                GROUP BY strategy
                """
            ).fetchall()
    except Exception:
        return "No outcome history available yet."

    if not rows:
        return "No outcome history available yet — using prior probabilities only."

    lines = ["Recent signal performance (last 30 resolved):"]
    for strat, total, wins, avg_pct in rows:
        wr = round((wins / total) * 100) if total > 0 else 0
        lines.append(f"  {strat}: {wins}/{total} wins ({wr}% win rate), avg outcome {avg_pct}%")
    return "\n".join(lines)


def _write_verdicts(scan_run_id: str, verdicts: List[Dict[str, Any]]) -> None:
    """Update signal_log rows with critic output."""
    try:
        with get_connection() as conn:
            for v in verdicts:
                conn.execute(
                    """
                    UPDATE signal_log
                    SET critic_score=?, critic_verdict=?, critic_reasoning=?, critic_flags=?
                    WHERE scan_run_id=? AND ticker=?
                    """,
                    (
                        v.get("score"),
                        v.get("critic_verdict", v.get("verdict")),
                        v.get("reasoning"),
                        json.dumps(v.get("flags", [])),
                        scan_run_id,
                        v.get("ticker"),
                    ),
                )
            conn.commit()
    except Exception:
        logger.exception("critic: failed to write verdicts to signal_log")


def _fallback_verdicts(signals: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Fallback: threshold-based verdict when LLM call fails."""
    return [
        {
            "ticker": s.get("ticker", ""),
            "score": int(s.get("composite_score", 0) * 100),
            "verdict": "go" if s.get("composite_score", 0) >= FALLBACK_THRESHOLD else "suppress",
            "reasoning": "Critic unavailable — fallback threshold applied.",
            "flags": ["fallback"],
            "critic_verdict": "fallback_threshold",
        }
        for s in signals
    ]


def evaluate_signals(
    scan_run_id: str,
    signals: List[Dict[str, Any]],
    market_ctx: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """
    Evaluate signals via Claude Sonnet. Returns list of verdict dicts.
    Falls back to composite_score >= FALLBACK_THRESHOLD on any error.
    critic.py queries signal_log internally for the last 30 outcomes to build its context.
    """
    if not signals:
        return []

    outcome_context = _fetch_recent_outcomes()

    signal_lines = [
        f"{i+1}. {s.get('ticker')} | {s.get('strategy')} | "
        f"grade={s.get('setup_quality','?')} | score={s.get('composite_score',0):.2f} | "
        f"RS={s.get('rs_percentile','?')} | earnings_days={s.get('days_to_earnings','none')} | "
        f"gap_risk={s.get('gap_risk_score','?')}"
        for i, s in enumerate(signals)
    ]
    market_summary = (
        f"Market: regime={market_ctx.get('regime')} mode={market_ctx.get('mode')} "
        f"VIX={market_ctx.get('vix')} entry_bias={market_ctx.get('entry_bias','unknown')}"
    )
    user_text = f"{market_summary}\n\nSignals to evaluate:\n" + "\n".join(signal_lines)

    try:
        client = _get_client()
        response = client.messages.create(
            model=MODEL,
            max_tokens=1024,
            timeout=TIMEOUT,
            system=[
                {
                    "type": "text",
                    "text": SYSTEM_PROMPT,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": outcome_context,
                            "cache_control": {"type": "ephemeral"},
                        },
                        {"type": "text", "text": user_text},
                    ],
                }
            ],
        )
        raw = response.content[0].text.strip()
        data = json.loads(raw)
        verdicts = data.get("verdicts", [])

        # Ensure every input signal has a verdict (LLM may skip some)
        ticker_to_verdict = {v["ticker"]: v for v in verdicts}
        result = []
        for s in signals:
            t = s.get("ticker", "")
            v = ticker_to_verdict.get(t, {
                "ticker": t,
                "score": int(s.get("composite_score", 0) * 100),
                "verdict": "go" if s.get("composite_score", 0) >= FALLBACK_THRESHOLD else "suppress",
                "reasoning": "No verdict returned by critic.",
                "flags": [],
            })
            v["critic_verdict"] = v.get("verdict")
            result.append(v)

        _write_verdicts(scan_run_id, result)
        return result

    except Exception:
        logger.exception("critic: LLM call failed — using fallback threshold")
        fallback = _fallback_verdicts(signals)
        _write_verdicts(scan_run_id, fallback)
        return fallback
