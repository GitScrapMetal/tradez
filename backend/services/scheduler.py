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

logger = logging.getLogger(__name__)

ET = pytz.timezone("America/New_York")

MARKET_OPEN = dt_time(9, 30)
MARKET_CLOSE = dt_time(16, 0)

MIN_SCORE = float(os.environ.get("SCAN_ALERT_MIN_SCORE", "0.65"))
MIN_GRADE = os.environ.get("SCAN_ALERT_MIN_GRADE", "A").upper()
UNIVERSE = os.environ.get("SCAN_UNIVERSE", "top_momentum")

_scheduler: BackgroundScheduler | None = None


def _is_market_hours() -> bool:
    now = datetime.now(ET)
    if now.weekday() >= 5:
        return False
    t = now.time()
    return MARKET_OPEN <= t <= MARKET_CLOSE


def run_scheduled_scan(label: str = "hourly") -> None:
    """
    Core scan job: fetch setups and dispatch alerts for high-quality ones.
    Skips silently if outside market hours.
    """
    if not _is_market_hours():
        logger.debug("[scheduler] %s scan skipped — outside market hours", label)
        return

    logger.info("[scheduler] Running %s scan (universe=%s)...", label, UNIVERSE)
    try:
        from services.scanner import run_scan_service
        from services.notifications import send_scan_alert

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

        logger.info(
            "[scheduler] Scan complete — checked %d tickers, found %d setups in %.1fs",
            stats.get("scanned", 0),
            stats.get("found", 0),
            stats.get("elapsed_seconds", 0),
        )

        # Filter to alert-worthy setups
        grade_ok = {"A"} if MIN_GRADE == "A" else {"A", "B"}
        favorable = [
            s for s in setups
            if s.get("composite_score", 0) >= MIN_SCORE
            and s.get("grade", "B") in grade_ok
        ]

        if favorable:
            logger.info("[scheduler] Sending alert for %d favorable setup(s).", len(favorable))
            send_scan_alert(favorable[:5], market_ctx)
        else:
            logger.info(
                "[scheduler] No alert-worthy setups (threshold=%.2f, grade=%s).",
                MIN_SCORE, MIN_GRADE,
            )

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
