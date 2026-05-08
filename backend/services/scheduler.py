"""
Background scheduler: runs scans hourly during US market hours and alerts on favorable setups.

Schedule (all times Eastern):
  • 9:30 AM – 3:30 PM  Mon-Fri, on the :30 mark  (7 scans/day)
  • 3:45 PM            End-of-day wrap-up scan

Env vars:
  SCAN_SCHEDULE_ENABLED  — true/false
  SCAN_UNIVERSE          — top_momentum | full | defensive | bear_leaders | international
  SCAN_ALERT_MIN_SCORE   — float 0.0–1.0  (default 0.65)
  SCAN_ALERT_MIN_GRADE   — A or B         (default A)
"""
import logging
import os
from datetime import datetime, time as dt_time

import pytz
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from services.scanner import run_scan_service
from services.notifications import send_scan_alert
from services import run_logger
from services.critic import evaluate_signals

logger = logging.getLogger(__name__)

ET = pytz.timezone("America/New_York")

MARKET_OPEN = dt_time(9, 30)
MARKET_CLOSE = dt_time(16, 0)

MIN_SCORE = float(os.environ.get("SCAN_ALERT_MIN_SCORE", "0.65"))
MIN_GRADE = os.environ.get("SCAN_ALERT_MIN_GRADE", "A").upper()
UNIVERSE = os.environ.get("SCAN_UNIVERSE", "top_momentum")
ALERT_MAX_SIGNALS = int(os.environ.get("SCAN_ALERT_MAX_SIGNALS", "5"))

_scheduler: BackgroundScheduler | None = None


def _is_market_hours() -> bool:
    now = datetime.now(ET)
    if now.weekday() >= 5:
        return False
    t = now.time()
    return MARKET_OPEN <= t <= MARKET_CLOSE


def run_scheduled_scan(label: str = "hourly") -> None:
    """
    Core scan job: fetch setups, run LLM critic, dispatch alerts for approved signals.
    Skips silently if outside market hours.
    """
    if not _is_market_hours():
        logger.debug("[scheduler] %s scan skipped — outside market hours", label)
        return

    logger.info("[scheduler] Running %s scan (universe=%s)...", label, UNIVERSE)
    import time as _time
    t0 = _time.time()

    try:
        result = run_scan_service(
            universe=UNIVERSE,
            strategies={
                "pullback": True,
                "breakout": True,
                "reversal": True,
                "failed_breakout": True,
                "short_squeeze": True,
                "rs_divergence": True,
            },
            filters={
                "grades": ["A", "B"],
                "min_risk_reward": 1.5,
                "max_results": 20,
            },
        )

        setups = result.get("setups", [])
        market_ctx = result.get("market_context", {})
        stats = result.get("scan_stats", {})

        # Open scan run log
        scan_run_id = run_logger.open_scan_run(label, market_ctx, UNIVERSE)
        run_logger.write_candidates(scan_run_id, setups)

        # LLM critic evaluation
        verdicts = evaluate_signals(scan_run_id, setups, market_ctx)

        # Filter to critic-approved signals
        approved = [
            s for s, v in zip(setups, verdicts)
            if v.get("verdict") == "go"
        ]

        elapsed = _time.time() - t0
        run_logger.close_scan_run(
            scan_run_id,
            alerted_n=len(approved),
            suppressed_n=len(verdicts) - len(approved),
            elapsed_s=round(elapsed, 1),
        )

        logger.info(
            "[scheduler] Scan complete — checked %d tickers, found %d setups, "
            "%d approved by critic, %d suppressed (%.1fs)",
            stats.get("scanned", 0),
            stats.get("found", 0),
            len(approved),
            len(verdicts) - len(approved),
            elapsed,
        )

        if approved:
            logger.info("[scheduler] Sending alert for %d approved setup(s).", len(approved))
            send_scan_alert(approved[:ALERT_MAX_SIGNALS], market_ctx)
        else:
            logger.info("[scheduler] No alert-worthy setups after critic evaluation.")

    except Exception:
        logger.exception("[scheduler] Scan job failed")


def start_scheduler() -> BackgroundScheduler:
    """
    Start the APScheduler background scheduler.
    Called once from FastAPI startup.
    """
    global _scheduler

    if _scheduler and _scheduler.running:
        logger.warning("[scheduler] Already running, skipping re-start.")
        return _scheduler

    sched = BackgroundScheduler(timezone=ET)

    # Hourly scans: 9:30, 10:30, 11:30, 12:30, 13:30, 14:30, 15:30 ET
    sched.add_job(
        lambda: run_scheduled_scan("hourly"),
        CronTrigger(day_of_week="mon-fri", hour="9-15", minute="30", timezone=ET),
        id="scan_hourly",
        replace_existing=True,
    )

    # End-of-day wrap-up at 3:45 PM ET
    sched.add_job(
        lambda: run_scheduled_scan("eod"),
        CronTrigger(day_of_week="mon-fri", hour="15", minute="45", timezone=ET),
        id="scan_eod",
        replace_existing=True,
    )

    from services import outcome_resolver, feedback as feedback_svc

    # Nightly outcome resolver — 9 PM ET Mon-Fri
    sched.add_job(
        outcome_resolver.resolve_outcomes,
        CronTrigger(day_of_week="mon-fri", hour=21, minute=0, timezone=ET),
        id="resolve_outcomes",
        replace_existing=True,
    )

    # Weekly performance summary — Monday 6 AM ET
    sched.add_job(
        feedback_svc.generate_weekly_summary,
        CronTrigger(day_of_week="mon", hour=6, minute=0, timezone=ET),
        id="weekly_summary",
        replace_existing=True,
    )

    sched.start()
    _scheduler = sched
    logger.info(
        "[scheduler] Started. Scans run Mon-Fri at :30 past the hour (9:30–15:30 ET) + 3:45 PM EOD."
    )
    return sched


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("[scheduler] Stopped.")
    _scheduler = None
