# Agentic SwingScanner Phase 1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a run log, LLM critic (Claude Sonnet), feedback aggregator, and Intelligence UI page to the live SwingScanner React + FastAPI app.

**Architecture:** Four new Python services (run_logger, critic, outcome_resolver, feedback) wire into the existing APScheduler scan loop. A new FastAPI router exposes the data. A new React page renders it with an Intel Terminal aesthetic and three toggleable themes.

**Tech Stack:** Python 3.11+, FastAPI, SQLite, Anthropic Python SDK (claude-sonnet-4-6), APScheduler, React 18, TypeScript, Tailwind CSS, @tanstack/react-query, axios

---

## File Map

### New backend files
| Path | Responsibility |
|------|----------------|
| `backend/tests/__init__.py` | Makes tests/ a package |
| `backend/tests/conftest.py` | Pytest fixtures: in-memory DB, mock Anthropic client |
| `backend/services/run_logger.py` | Write scan_runs + signal_log rows |
| `backend/services/critic.py` | LLM critic via Anthropic SDK, fallback logic |
| `backend/services/feedback.py` | Weekly summary + on-demand summary via LLM |
| `backend/services/outcome_resolver.py` | Nightly outcome back-fill |
| `backend/routers/intelligence.py` | Five GET/POST endpoints at /api/intelligence |

### Modified backend files
| Path | Change |
|------|--------|
| `backend/db/database.py` | Add scan_runs, signal_log, performance_summaries tables |
| `backend/services/scheduler.py` | Hook run_logger + critic into run_scheduled_scan(); add two new jobs |
| `backend/requirements.txt` | Add anthropic, pytest, httpx |
| `backend/main.py` | Register intelligence router |

### New frontend files
| Path | Responsibility |
|------|----------------|
| `frontend/src/api/intelligence.ts` | Axios calls to /api/intelligence/* |
| `frontend/src/hooks/useIntelStats.ts` | React Query hook for /api/intelligence/stats |
| `frontend/src/components/Intelligence/ThemeToggle.tsx` | Three-button Intel/Tank/Tide switcher |
| `frontend/src/components/Intelligence/StatsRow.tsx` | Four header metric cards |
| `frontend/src/components/Intelligence/RegimeCard.tsx` | Live regime sidebar panel |
| `frontend/src/components/Intelligence/WeeklySummaryCard.tsx` | LLM summary + regenerate button |
| `frontend/src/components/Intelligence/CriticFeed.tsx` | Main signal evaluation feed |
| `frontend/src/pages/IntelligencePage.tsx` | Assembles all Intelligence components |

### Modified frontend files
| Path | Change |
|------|--------|
| `frontend/src/types/index.ts` | Add IntelStats, SignalLogRow, ScanRun, PerformanceSummary types |
| `frontend/src/index.css` | Add [data-theme] CSS custom property blocks |
| `frontend/src/components/layout/MainLayout.tsx` | Add Intelligence tab + page rendering |

---

## Task 1: Requirements and Test Infrastructure

**Files:**
- Modify: `backend/requirements.txt`
- Create: `backend/tests/__init__.py`
- Create: `backend/tests/conftest.py`

- [ ] **Step 1: Update requirements.txt**

Replace the entire content of `backend/requirements.txt`:

```
fastapi>=0.109.0
uvicorn[standard]>=0.27.0
pydantic>=2.0.0
pandas>=2.0.0
numpy>=1.24.0
yfinance>=0.2.0
# Scheduler
apscheduler>=3.10.0
pytz>=2024.1
# Local dev convenience
python-dotenv>=1.0.0
# Notifications
sendgrid>=6.11.0
twilio>=8.0.0
# LLM critic
anthropic>=0.25.0
# Testing
pytest>=7.4.0
httpx>=0.24.0
```

- [ ] **Step 2: Create `backend/tests/__init__.py`**

Empty file — makes the directory a Python package.

```python
```

- [ ] **Step 3: Create `backend/tests/conftest.py`**

```python
import os
import sqlite3
import pytest
from unittest.mock import MagicMock, patch


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    """In-memory test DB: patches db.database.DB_PATH and runs init_db()."""
    path = str(tmp_path / "test.db")
    monkeypatch.setenv("TRADES_DB_PATH", path)
    import db.database as db_mod
    monkeypatch.setattr(db_mod, "DB_PATH", path)
    from db.database import init_db
    init_db()
    return path


@pytest.fixture
def mock_anthropic():
    """Mock anthropic.Anthropic so no real API calls are made."""
    with patch("anthropic.Anthropic") as mock_cls:
        mock_client = MagicMock()
        mock_cls.return_value = mock_client
        yield mock_client
```

- [ ] **Step 4: Install dependencies**

```bash
cd backend && pip install anthropic pytest httpx
```

Expected: no errors.

- [ ] **Step 5: Verify pytest can discover tests**

```bash
cd backend && python -m pytest tests/ --collect-only
```

Expected: `no tests ran` (no test files yet — that's fine).

- [ ] **Step 6: Commit**

```bash
git add backend/requirements.txt backend/tests/__init__.py backend/tests/conftest.py
git commit -m "chore: add anthropic, pytest, httpx; scaffold test infrastructure"
```

---

## Task 2: DB Tables

**Files:**
- Modify: `backend/db/database.py:27-86`
- Create: `backend/tests/test_database.py`

- [ ] **Step 1: Write failing test**

Create `backend/tests/test_database.py`:

```python
import sqlite3
from db.database import init_db


def test_scan_runs_table_created(db_path):
    with sqlite3.connect(db_path) as conn:
        tables = {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()}
    assert "scan_runs" in tables


def test_signal_log_table_created(db_path):
    with sqlite3.connect(db_path) as conn:
        tables = {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()}
    assert "signal_log" in tables


def test_performance_summaries_table_created(db_path):
    with sqlite3.connect(db_path) as conn:
        tables = {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()}
    assert "performance_summaries" in tables


def test_signal_log_has_critic_columns(db_path):
    with sqlite3.connect(db_path) as conn:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(signal_log)").fetchall()}
    assert {"critic_score", "critic_verdict", "critic_reasoning", "critic_flags", "alerted"}.issubset(cols)


def test_signal_log_has_outcome_columns(db_path):
    with sqlite3.connect(db_path) as conn:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(signal_log)").fetchall()}
    assert {"outcome", "outcome_pct", "outcome_days", "outcome_recorded_at"}.issubset(cols)
```

- [ ] **Step 2: Run to verify failure**

```bash
cd backend && python -m pytest tests/test_database.py -v
```

Expected: FAIL — `scan_runs` table not found.

- [ ] **Step 3: Add new tables to `database.py`**

Inside `init_db()`, after the existing `alerts_sent` CREATE TABLE statement and before `conn.commit()`, add:

```python
        conn.execute("""
        CREATE TABLE IF NOT EXISTS scan_runs (
            id            TEXT PRIMARY KEY,
            run_at        TEXT NOT NULL,
            label         TEXT NOT NULL,
            regime        TEXT,
            mode          TEXT,
            vix           REAL,
            spy_vs_50ma   REAL,
            breadth       REAL,
            universe      TEXT,
            candidates_n  INTEGER DEFAULT 0,
            alerted_n     INTEGER DEFAULT 0,
            suppressed_n  INTEGER DEFAULT 0,
            elapsed_s     REAL
        );
        """)
        conn.execute("""
        CREATE TABLE IF NOT EXISTS signal_log (
            id               TEXT PRIMARY KEY,
            scan_run_id      TEXT NOT NULL,
            ticker           TEXT NOT NULL,
            strategy         TEXT,
            grade            TEXT,
            composite_score  REAL,
            entry            REAL,
            stop             REAL,
            target           REAL,
            risk_reward      REAL,
            rs_percentile    INTEGER,
            sector           TEXT,
            vix_regime       TEXT,
            earnings_days    INTEGER,
            gap_risk_score   INTEGER,
            critic_score     INTEGER,
            critic_verdict   TEXT,
            critic_reasoning TEXT,
            critic_flags     TEXT,
            alerted          INTEGER DEFAULT 0,
            outcome          TEXT,
            outcome_pct      REAL,
            outcome_days     INTEGER,
            outcome_recorded_at TEXT,
            FOREIGN KEY (scan_run_id) REFERENCES scan_runs(id)
        );
        """)
        conn.execute("""
        CREATE TABLE IF NOT EXISTS performance_summaries (
            id           TEXT PRIMARY KEY,
            generated_at TEXT NOT NULL,
            period_days  INTEGER NOT NULL,
            summary_text TEXT NOT NULL,
            stats_json   TEXT
        );
        """)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd backend && python -m pytest tests/test_database.py -v
```

Expected: 5 PASSED.

- [ ] **Step 5: Commit**

```bash
git add backend/db/database.py backend/tests/test_database.py
git commit -m "feat: add scan_runs, signal_log, performance_summaries tables"
```

---

## Task 3: run_logger.py

**Files:**
- Create: `backend/services/run_logger.py`
- Create: `backend/tests/test_run_logger.py`

- [ ] **Step 1: Write failing tests**

Create `backend/tests/test_run_logger.py`:

```python
import sqlite3
from datetime import datetime
from services.run_logger import open_scan_run, write_candidates, close_scan_run


MARKET_CTX = {
    "regime": "BULL",
    "mode": "BULL",
    "vix": 17.4,
    "spy_vs_50ma": 3.2,
    "breadth": 0.54,
}

SAMPLE_SIGNALS = [
    {
        "ticker": "NVDA",
        "strategy": "Pullback",
        "setup_quality": "A",
        "composite_score": 0.82,
        "entry": 120.0,
        "stop": 114.0,
        "target": 135.0,
        "risk_reward": 2.5,
        "rs_percentile": 91,
        "sector": "Technology",
        "vix_regime": "CALM",
        "days_to_earnings": None,
        "gap_risk_score": 20,
    },
    {
        "ticker": "CRWD",
        "strategy": "Breakout",
        "setup_quality": "B",
        "composite_score": 0.61,
        "entry": 85.0,
        "stop": 81.0,
        "target": 95.0,
        "risk_reward": 2.5,
        "rs_percentile": 77,
        "sector": "Technology",
        "vix_regime": "CALM",
        "days_to_earnings": 4,
        "gap_risk_score": 45,
    },
]


def test_open_scan_run_returns_uuid(db_path):
    scan_run_id = open_scan_run("hourly", MARKET_CTX, "top_momentum")
    assert isinstance(scan_run_id, str)
    assert len(scan_run_id) == 36  # uuid4


def test_open_scan_run_writes_row(db_path):
    scan_run_id = open_scan_run("hourly", MARKET_CTX, "top_momentum")
    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT label, regime, vix FROM scan_runs WHERE id=?", (scan_run_id,)
        ).fetchone()
    assert row[0] == "hourly"
    assert row[1] == "BULL"
    assert row[2] == 17.4


def test_write_candidates_inserts_rows(db_path):
    scan_run_id = open_scan_run("hourly", MARKET_CTX, "top_momentum")
    write_candidates(scan_run_id, SAMPLE_SIGNALS)
    with sqlite3.connect(db_path) as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM signal_log WHERE scan_run_id=?", (scan_run_id,)
        ).fetchone()[0]
    assert count == 2


def test_write_candidates_critic_fields_null(db_path):
    scan_run_id = open_scan_run("hourly", MARKET_CTX, "top_momentum")
    write_candidates(scan_run_id, SAMPLE_SIGNALS)
    with sqlite3.connect(db_path) as conn:
        rows = conn.execute(
            "SELECT critic_verdict FROM signal_log WHERE scan_run_id=?", (scan_run_id,)
        ).fetchall()
    assert all(r[0] is None for r in rows)


def test_close_scan_run_updates_counts(db_path):
    scan_run_id = open_scan_run("hourly", MARKET_CTX, "top_momentum")
    close_scan_run(scan_run_id, alerted_n=1, suppressed_n=1, elapsed_s=12.3)
    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT alerted_n, suppressed_n, elapsed_s FROM scan_runs WHERE id=?",
            (scan_run_id,)
        ).fetchone()
    assert row[0] == 1
    assert row[1] == 1
    assert abs(row[2] - 12.3) < 0.01


def test_write_candidates_handles_empty_list(db_path):
    scan_run_id = open_scan_run("hourly", MARKET_CTX, "top_momentum")
    write_candidates(scan_run_id, [])  # should not raise
    with sqlite3.connect(db_path) as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM signal_log WHERE scan_run_id=?", (scan_run_id,)
        ).fetchone()[0]
    assert count == 0
```

- [ ] **Step 2: Run to verify failure**

```bash
cd backend && python -m pytest tests/test_run_logger.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'services.run_logger'`

- [ ] **Step 3: Implement `backend/services/run_logger.py`**

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd backend && python -m pytest tests/test_run_logger.py -v
```

Expected: 6 PASSED.

- [ ] **Step 5: Commit**

```bash
git add backend/services/run_logger.py backend/tests/test_run_logger.py
git commit -m "feat: add run_logger service (scan_runs + signal_log writes)"
```

---

## Task 4: outcome_resolver.py

**Files:**
- Create: `backend/services/outcome_resolver.py`
- Create: `backend/tests/test_outcome_resolver.py`

- [ ] **Step 1: Write failing tests**

Create `backend/tests/test_outcome_resolver.py`:

```python
import sqlite3
from datetime import datetime, timedelta, timezone
from services.run_logger import open_scan_run, write_candidates, close_scan_run
from services.outcome_resolver import resolve_outcomes

MARKET_CTX = {"regime": "BULL", "mode": "BULL", "vix": 17.0, "spy_vs_50ma": 2.0, "breadth": 0.6}


def _insert_closed_trade(db_path, ticker, entry_date, pnl_dollar, entry_price=100.0):
    trade_id = f"t-{ticker}-{entry_date}"
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """INSERT INTO trades (id, ticker, entry_price, position_size, shares,
               entry_date, strategy, status, exit_price, exit_value, pnl_dollar)
               VALUES (?, ?, ?, ?, ?, ?, ?, 'CLOSED', ?, ?, ?)""",
            (trade_id, ticker, entry_price, 1000.0, 10.0,
             entry_date, "Pullback", entry_price * 1.05, 1050.0, pnl_dollar),
        )
        conn.commit()
    return trade_id


def _old_signal(db_path, ticker, days_old=5):
    run_at_dt = datetime.now(timezone.utc) - timedelta(days=days_old)
    run_at = run_at_dt.isoformat()
    scan_run_id = open_scan_run("hourly", MARKET_CTX, "top_momentum")
    # backdate run_at
    with sqlite3.connect(db_path) as conn:
        conn.execute("UPDATE scan_runs SET run_at=? WHERE id=?", (run_at, scan_run_id))
        conn.commit()
    write_candidates(scan_run_id, [{"ticker": ticker, "strategy": "Pullback",
                                     "composite_score": 0.8, "entry": 100.0,
                                     "stop": 95.0, "target": 112.0}])
    with sqlite3.connect(db_path) as conn:
        sig_id = conn.execute(
            "SELECT id FROM signal_log WHERE scan_run_id=?", (scan_run_id,)
        ).fetchone()[0]
        conn.execute("UPDATE signal_log SET scan_run_id=? WHERE id=?", (scan_run_id, sig_id))
        conn.commit()
    return scan_run_id


def test_win_outcome_back_filled(db_path):
    entry_date = (datetime.now() - timedelta(days=4)).strftime("%Y-%m-%d")
    _insert_closed_trade(db_path, "NVDA", entry_date, pnl_dollar=500.0)
    _old_signal(db_path, "NVDA", days_old=5)
    resolve_outcomes()
    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT outcome FROM signal_log WHERE ticker='NVDA'"
        ).fetchone()
    assert row[0] == "win"


def test_loss_outcome_back_filled(db_path):
    entry_date = (datetime.now() - timedelta(days=4)).strftime("%Y-%m-%d")
    _insert_closed_trade(db_path, "CRWD", entry_date, pnl_dollar=-200.0)
    _old_signal(db_path, "CRWD", days_old=5)
    resolve_outcomes()
    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT outcome FROM signal_log WHERE ticker='CRWD'"
        ).fetchone()
    assert row[0] == "loss"


def test_expired_outcome_after_window(db_path):
    _old_signal(db_path, "AXON", days_old=15)
    resolve_outcomes()
    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT outcome FROM signal_log WHERE ticker='AXON'"
        ).fetchone()
    assert row[0] == "expired"


def test_recent_signal_not_resolved(db_path):
    # Signal only 1 day old — too fresh, should stay NULL
    _old_signal(db_path, "PLTR", days_old=1)
    resolve_outcomes()
    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT outcome FROM signal_log WHERE ticker='PLTR'"
        ).fetchone()
    assert row[0] is None
```

- [ ] **Step 2: Run to verify failure**

```bash
cd backend && python -m pytest tests/test_outcome_resolver.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'services.outcome_resolver'`

- [ ] **Step 3: Implement `backend/services/outcome_resolver.py`**

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd backend && python -m pytest tests/test_outcome_resolver.py -v
```

Expected: 4 PASSED.

- [ ] **Step 5: Commit**

```bash
git add backend/services/outcome_resolver.py backend/tests/test_outcome_resolver.py
git commit -m "feat: add outcome_resolver service (nightly signal back-fill)"
```

---

## Task 5: critic.py

**Files:**
- Create: `backend/services/critic.py`
- Create: `backend/tests/test_critic.py`

- [ ] **Step 1: Write failing tests**

Create `backend/tests/test_critic.py`:

```python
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
```

- [ ] **Step 2: Run to verify failure**

```bash
cd backend && python -m pytest tests/test_critic.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'services.critic'`

- [ ] **Step 3: Implement `backend/services/critic.py`**

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd backend && python -m pytest tests/test_critic.py -v
```

Expected: 3 PASSED.

- [ ] **Step 5: Commit**

```bash
git add backend/services/critic.py backend/tests/test_critic.py
git commit -m "feat: add critic service (LLM signal evaluation with Sonnet + fallback)"
```

---

## Task 6: feedback.py

**Files:**
- Create: `backend/services/feedback.py`
- Create: `backend/tests/test_feedback.py`

- [ ] **Step 1: Write failing tests**

Create `backend/tests/test_feedback.py`:

```python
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
```

- [ ] **Step 2: Run to verify failure**

```bash
cd backend && python -m pytest tests/test_feedback.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'services.feedback'`

- [ ] **Step 3: Implement `backend/services/feedback.py`**

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd backend && python -m pytest tests/test_feedback.py -v
```

Expected: 3 PASSED.

- [ ] **Step 5: Commit**

```bash
git add backend/services/feedback.py backend/tests/test_feedback.py
git commit -m "feat: add feedback service (LLM weekly + on-demand performance summary)"
```

---

## Task 7: Intelligence Router

**Files:**
- Create: `backend/routers/intelligence.py`
- Create: `backend/tests/test_intelligence_router.py`
- Modify: `backend/main.py`

- [ ] **Step 1: Write failing tests**

Create `backend/tests/test_intelligence_router.py`:

```python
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
```

- [ ] **Step 2: Run to verify failure**

```bash
cd backend && python -m pytest tests/test_intelligence_router.py -v
```

Expected: FAIL — `404 Not Found` for intelligence routes.

- [ ] **Step 3: Create `backend/routers/intelligence.py`**

```python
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
```

- [ ] **Step 4: Register the router in `backend/main.py`**

Add to the imports and `app.include_router(...)` calls. Find the existing:

```python
from routers import scan, market, journal, portfolio
```

Change to:

```python
from routers import scan, market, journal, portfolio, intelligence
```

Find:

```python
app.include_router(portfolio.router)
```

Add after it:

```python
app.include_router(intelligence.router)
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
cd backend && python -m pytest tests/test_intelligence_router.py -v
```

Expected: 5 PASSED.

- [ ] **Step 6: Commit**

```bash
git add backend/routers/intelligence.py backend/tests/test_intelligence_router.py backend/main.py
git commit -m "feat: add /api/intelligence router (signals, runs, summary, stats)"
```

---

## Task 8: Scheduler Wiring

**Files:**
- Modify: `backend/services/scheduler.py`
- Create: `backend/tests/test_scheduler.py`

- [ ] **Step 1: Write failing tests**

Create `backend/tests/test_scheduler.py`:

```python
import sqlite3
from unittest.mock import MagicMock, patch
from services.scheduler import run_scheduled_scan


def test_scan_run_row_created_after_scan(db_path):
    mock_result = {
        "setups": [{"ticker": "NVDA", "strategy": "Pullback", "composite_score": 0.82,
                    "entry": 120.0, "stop": 114.0, "target": 135.0, "risk_reward": 2.5,
                    "rs_percentile": 91, "sector": "Technology", "setup_quality": "A",
                    "grade": "A"}],
        "top_picks": [],
        "scan_stats": {"scanned": 50, "found": 1, "elapsed_seconds": 8.0},
        "market_context": {"regime": "BULL", "vix": 17.0, "spy_vs_50ma": 3.0, "breadth": 0.6,
                           "mode": "BULL", "risk_multiplier": 1.2},
    }
    mock_verdict = [{"ticker": "NVDA", "score": 82, "verdict": "go",
                     "reasoning": "Good.", "flags": [], "critic_verdict": "go"}]
    with patch("services.scheduler._is_market_hours", return_value=True), \
         patch("services.scheduler.run_scan_service", return_value=mock_result), \
         patch("services.scheduler.evaluate_signals", return_value=mock_verdict), \
         patch("services.scheduler.send_scan_alert"):
        run_scheduled_scan("hourly")
    with sqlite3.connect(db_path) as conn:
        count = conn.execute("SELECT COUNT(*) FROM scan_runs").fetchone()[0]
    assert count == 1


def test_suppressed_signals_not_alerted(db_path):
    mock_result = {
        "setups": [
            {"ticker": "NVDA", "strategy": "Pullback", "composite_score": 0.82,
             "entry": 120.0, "stop": 114.0, "target": 135.0, "risk_reward": 2.5,
             "rs_percentile": 91, "sector": "Technology", "setup_quality": "A", "grade": "A"},
            {"ticker": "CRWD", "strategy": "Breakout", "composite_score": 0.61,
             "entry": 85.0, "stop": 81.0, "target": 95.0, "risk_reward": 2.5,
             "rs_percentile": 77, "sector": "Technology", "setup_quality": "B", "grade": "B"},
        ],
        "top_picks": [],
        "scan_stats": {"scanned": 50, "found": 2, "elapsed_seconds": 8.0},
        "market_context": {"regime": "BULL", "vix": 17.0, "spy_vs_50ma": 3.0, "breadth": 0.6,
                           "mode": "BULL", "risk_multiplier": 1.2},
    }
    mock_verdicts = [
        {"ticker": "NVDA", "verdict": "go", "score": 82, "reasoning": "Good.", "flags": [], "critic_verdict": "go"},
        {"ticker": "CRWD", "verdict": "suppress", "score": 44, "reasoning": "Earnings.", "flags": [], "critic_verdict": "suppress"},
    ]
    alerted_tickers = []

    def capture_alert(setups, ctx):
        alerted_tickers.extend([s["ticker"] for s in setups])

    with patch("services.scheduler._is_market_hours", return_value=True), \
         patch("services.scheduler.run_scan_service", return_value=mock_result), \
         patch("services.scheduler.evaluate_signals", return_value=mock_verdicts), \
         patch("services.scheduler.send_scan_alert", side_effect=capture_alert):
        run_scheduled_scan("hourly")

    assert "NVDA" in alerted_tickers
    assert "CRWD" not in alerted_tickers
```

- [ ] **Step 2: Run to verify failure**

```bash
cd backend && python -m pytest tests/test_scheduler.py -v
```

Expected: FAIL — `scan_runs` count is 0 (run_logger not yet called from scheduler).

- [ ] **Step 3: Modify `backend/services/scheduler.py`**

Add imports at the top (after existing imports):

```python
import os
from services import run_logger
from services.critic import evaluate_signals
```

Add env var constant near the top (after existing constants):

```python
ALERT_MAX_SIGNALS = int(os.environ.get("SCAN_ALERT_MAX_SIGNALS", "5"))
```

Replace the entire body of `run_scheduled_scan()` with:

```python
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
```

At the end of `start_scheduler()`, before `sched.start()`, add the two new jobs:

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd backend && python -m pytest tests/test_scheduler.py -v
```

Expected: 2 PASSED.

- [ ] **Step 5: Run all backend tests**

```bash
cd backend && python -m pytest tests/ -v
```

Expected: All tests PASSED.

- [ ] **Step 6: Commit**

```bash
git add backend/services/scheduler.py backend/tests/test_scheduler.py
git commit -m "feat: wire run_logger + critic into scheduler, add resolve_outcomes + weekly_summary jobs"
```

---

## Task 9: Frontend Types and API Client

**Files:**
- Modify: `frontend/src/types/index.ts`
- Create: `frontend/src/api/intelligence.ts`

- [ ] **Step 1: Add Intelligence types to `frontend/src/types/index.ts`**

Append to the end of the existing file:

```typescript
export interface SignalLogRow {
  id: string;
  scan_run_id: string;
  ticker: string;
  strategy: string | null;
  grade: string | null;
  composite_score: number | null;
  entry: number | null;
  stop: number | null;
  target: number | null;
  risk_reward: number | null;
  rs_percentile: number | null;
  sector: string | null;
  vix_regime: string | null;
  earnings_days: number | null;
  gap_risk_score: number | null;
  critic_score: number | null;
  critic_verdict: "go" | "suppress" | "fallback_threshold" | null;
  critic_reasoning: string | null;
  critic_flags: string | null;  // JSON array string
  alerted: number;
  outcome: "win" | "loss" | "expired" | null;
  outcome_pct: number | null;
  outcome_days: number | null;
  run_at: string;
  regime: string | null;
  mode: string | null;
}

export interface ScanRun {
  id: string;
  run_at: string;
  label: string;
  regime: string | null;
  mode: string | null;
  vix: number | null;
  spy_vs_50ma: number | null;
  breadth: number | null;
  universe: string | null;
  candidates_n: number;
  alerted_n: number;
  suppressed_n: number;
  elapsed_s: number | null;
}

export interface PerformanceSummary {
  id: string;
  generated_at: string;
  period_days: number;
  summary_text: string;
  stats_json: string | null;
}

export interface IntelStats {
  scans_today: number;
  alerts_today: number;
  suppressed_today: number;
  win_rate_7d: number | null;
  regime: string;
  mode: string;
  vix: number | null;
}
```

- [ ] **Step 2: Create `frontend/src/api/intelligence.ts`**

```typescript
import { api } from "./client";
import type { SignalLogRow, ScanRun, PerformanceSummary, IntelStats } from "../types";

export async function getSignals(params?: {
  limit?: number;
  run_id?: string;
  verdict?: "go" | "suppress" | "all";
  since?: string;
}): Promise<SignalLogRow[]> {
  const { data } = await api.get<SignalLogRow[]>("/api/intelligence/signals", { params });
  return data;
}

export async function getRuns(limit = 20): Promise<ScanRun[]> {
  const { data } = await api.get<ScanRun[]>("/api/intelligence/runs", { params: { limit } });
  return data;
}

export async function getSummary(): Promise<PerformanceSummary | null> {
  const { data } = await api.get<PerformanceSummary | null>("/api/intelligence/summary");
  return data;
}

export async function generateSummary(days = 7): Promise<{ summary_text: string }> {
  const { data } = await api.post<{ summary_text: string }>(
    "/api/intelligence/summary/generate",
    null,
    { params: { days } }
  );
  return data;
}

export async function getIntelStats(): Promise<IntelStats> {
  const { data } = await api.get<IntelStats>("/api/intelligence/stats");
  return data;
}
```

- [ ] **Step 3: Commit**

```bash
git add frontend/src/types/index.ts frontend/src/api/intelligence.ts
git commit -m "feat: add Intelligence TypeScript types and API client"
```

---

## Task 10: useIntelStats Hook

**Files:**
- Create: `frontend/src/hooks/useIntelStats.ts`

- [ ] **Step 1: Create `frontend/src/hooks/useIntelStats.ts`**

```typescript
import { useQuery } from "@tanstack/react-query";
import { getSignals, getIntelStats, getSummary } from "../api/intelligence";

const FIVE_MINUTES = 5 * 60 * 1000;
const ONE_MINUTE = 60 * 1000;

export function useIntelStats() {
  return useQuery({
    queryKey: ["intel-stats"],
    queryFn: getIntelStats,
    refetchInterval: FIVE_MINUTES,
    retry: false,
  });
}

export function useSignals(params?: {
  limit?: number;
  verdict?: "go" | "suppress" | "all";
  since?: string;
}) {
  return useQuery({
    queryKey: ["intel-signals", params],
    queryFn: () => getSignals(params),
    refetchInterval: ONE_MINUTE,
    retry: false,
  });
}

export function useIntelSummary() {
  return useQuery({
    queryKey: ["intel-summary"],
    queryFn: getSummary,
    retry: false,
  });
}
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/hooks/useIntelStats.ts
git commit -m "feat: add useIntelStats, useSignals, useIntelSummary hooks"
```

---

## Task 11: Theme CSS

**Files:**
- Modify: `frontend/src/index.css`

- [ ] **Step 1: Append theme custom properties to `frontend/src/index.css`**

Add at the end of the file:

```css
/* ── Intelligence page themes ─────────────────────────────────────── */

/* Default: Intel Terminal (Pip-Boy green) */
[data-theme="intel"],
:root {
  --intel-bg:          #0a1a12;
  --intel-bg2:         #0d2018;
  --intel-panel:       rgba(5, 15, 10, 0.92);
  --intel-border:      rgba(74, 222, 128, 0.18);
  --intel-border2:     rgba(74, 222, 128, 0.08);
  --intel-accent:      #4ade80;
  --intel-accent2:     rgba(74, 222, 128, 0.5);
  --intel-text-dim:    rgba(134, 239, 172, 0.6);
  --intel-text-dim2:   rgba(74, 222, 128, 0.35);
  --intel-go-bg:       rgba(34, 197, 94, 0.15);
  --intel-go-color:    #86efac;
  --intel-go-border:   rgba(34, 197, 94, 0.3);
  --intel-skip-bg:     rgba(239, 68, 68, 0.12);
  --intel-skip-color:  #fca5a5;
  --intel-skip-border: rgba(239, 68, 68, 0.25);
  --intel-score-high:  linear-gradient(180deg, #4ade80, rgba(74, 222, 128, 0.2));
  --intel-score-mid:   linear-gradient(180deg, #f59e0b, rgba(245, 158, 11, 0.2));
  --intel-score-low:   linear-gradient(180deg, rgba(239,68,68,0.7), rgba(239,68,68,0.15));
  --intel-font:        'SF Mono', 'Fira Code', 'Menlo', monospace;
  --intel-glow:        0 0 24px rgba(74, 222, 128, 0.08);
  --intel-toggle-active:        rgba(74, 222, 128, 0.15);
  --intel-toggle-active-border: rgba(74, 222, 128, 0.5);
}

/* Tank: Deep Ocean blue */
[data-theme="tank"] {
  --intel-bg:          #071a2e;
  --intel-bg2:         #0d2a45;
  --intel-panel:       rgba(14, 42, 68, 0.92);
  --intel-border:      rgba(56, 189, 248, 0.2);
  --intel-border2:     rgba(56, 189, 248, 0.08);
  --intel-accent:      #38bdf8;
  --intel-accent2:     rgba(56, 189, 248, 0.5);
  --intel-text-dim:    rgba(125, 211, 252, 0.6);
  --intel-text-dim2:   rgba(56, 189, 248, 0.35);
  --intel-go-bg:       rgba(34, 197, 94, 0.15);
  --intel-go-color:    #86efac;
  --intel-go-border:   rgba(34, 197, 94, 0.3);
  --intel-skip-bg:     rgba(239, 68, 68, 0.12);
  --intel-skip-color:  #fca5a5;
  --intel-skip-border: rgba(239, 68, 68, 0.25);
  --intel-score-high:  linear-gradient(180deg, #38bdf8, rgba(56, 189, 248, 0.2));
  --intel-score-mid:   linear-gradient(180deg, #f59e0b, rgba(245, 158, 11, 0.2));
  --intel-score-low:   linear-gradient(180deg, rgba(239,68,68,0.7), rgba(239,68,68,0.15));
  --intel-font:        -apple-system, BlinkMacSystemFont, 'Inter', sans-serif;
  --intel-glow:        0 0 24px rgba(56, 189, 248, 0.08);
  --intel-toggle-active:        rgba(56, 189, 248, 0.12);
  --intel-toggle-active-border: rgba(56, 189, 248, 0.5);
}

/* Tide: Bioluminescent purple */
[data-theme="tide"] {
  --intel-bg:          #0f0c2e;
  --intel-bg2:         #1a1040;
  --intel-panel:       rgba(10, 8, 30, 0.92);
  --intel-border:      rgba(139, 92, 246, 0.2);
  --intel-border2:     rgba(139, 92, 246, 0.08);
  --intel-accent:      #a78bfa;
  --intel-accent2:     rgba(139, 92, 246, 0.5);
  --intel-text-dim:    rgba(196, 181, 253, 0.6);
  --intel-text-dim2:   rgba(139, 92, 246, 0.35);
  --intel-go-bg:       rgba(34, 197, 94, 0.12);
  --intel-go-color:    #86efac;
  --intel-go-border:   rgba(34, 197, 94, 0.25);
  --intel-skip-bg:     rgba(239, 68, 68, 0.12);
  --intel-skip-color:  #fca5a5;
  --intel-skip-border: rgba(239, 68, 68, 0.25);
  --intel-score-high:  linear-gradient(180deg, #a78bfa, rgba(139, 92, 246, 0.2));
  --intel-score-mid:   linear-gradient(180deg, #f59e0b, rgba(245, 158, 11, 0.2));
  --intel-score-low:   linear-gradient(180deg, rgba(239,68,68,0.7), rgba(239,68,68,0.15));
  --intel-font:        -apple-system, BlinkMacSystemFont, 'Inter', sans-serif;
  --intel-glow:        0 0 24px rgba(139, 92, 246, 0.1);
  --intel-toggle-active:        rgba(139, 92, 246, 0.12);
  --intel-toggle-active-border: rgba(139, 92, 246, 0.5);
}
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/index.css
git commit -m "feat: add Intel/Tank/Tide CSS theme variables"
```

---

## Task 12: ThemeToggle Component

**Files:**
- Create: `frontend/src/components/Intelligence/ThemeToggle.tsx`

- [ ] **Step 1: Create `frontend/src/components/Intelligence/ThemeToggle.tsx`**

```tsx
import { useEffect, useState } from "react";

type Theme = "intel" | "tank" | "tide";
const STORAGE_KEY = "ss_intel_theme";

const THEMES: { id: Theme; label: string; dotColor: string }[] = [
  { id: "intel", label: "Intel", dotColor: "#4ade80" },
  { id: "tank",  label: "Tank",  dotColor: "#38bdf8" },
  { id: "tide",  label: "Tide",  dotColor: "#a78bfa" },
];

export function ThemeToggle() {
  const [theme, setTheme] = useState<Theme>(
    () => (localStorage.getItem(STORAGE_KEY) as Theme) || "intel"
  );

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem(STORAGE_KEY, theme);
  }, [theme]);

  return (
    <div
      style={{
        display: "flex",
        gap: 6,
        background: "rgba(255,255,255,0.03)",
        border: "1px solid var(--intel-border2)",
        borderRadius: 8,
        padding: 4,
      }}
    >
      {THEMES.map((t) => (
        <button
          key={t.id}
          onClick={() => setTheme(t.id)}
          style={{
            display: "flex",
            alignItems: "center",
            gap: 5,
            padding: "5px 10px",
            borderRadius: 5,
            border: theme === t.id
              ? "1px solid var(--intel-toggle-active-border)"
              : "1px solid transparent",
            background: theme === t.id ? "var(--intel-toggle-active)" : "transparent",
            color: theme === t.id ? "var(--intel-accent)" : "rgba(255,255,255,0.4)",
            fontSize: "0.65rem",
            fontWeight: 700,
            letterSpacing: "0.08em",
            textTransform: "uppercase",
            cursor: "pointer",
            transition: "all 0.2s",
          }}
        >
          <span
            style={{
              width: 7,
              height: 7,
              borderRadius: "50%",
              background: t.dotColor,
              flexShrink: 0,
            }}
          />
          {t.label}
        </button>
      ))}
    </div>
  );
}
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/components/Intelligence/ThemeToggle.tsx
git commit -m "feat: add ThemeToggle component (Intel/Tank/Tide, persists to localStorage)"
```

---

## Task 13: StatsRow and RegimeCard

**Files:**
- Create: `frontend/src/components/Intelligence/StatsRow.tsx`
- Create: `frontend/src/components/Intelligence/RegimeCard.tsx`

- [ ] **Step 1: Create `frontend/src/components/Intelligence/StatsRow.tsx`**

```tsx
import { useIntelStats } from "../../hooks/useIntelStats";

function MetricTile({
  label, value, sub,
}: { label: string; value: string | number; sub?: string }) {
  return (
    <div
      style={{
        background: "var(--intel-panel)",
        border: "1px solid var(--intel-border)",
        borderRadius: 10,
        padding: "10px 14px",
        boxShadow: "var(--intel-glow)",
      }}
    >
      <div style={{ fontSize: "0.6rem", color: "var(--intel-text-dim2)",
                    letterSpacing: "0.1em", textTransform: "uppercase", marginBottom: 4 }}>
        {label}
      </div>
      <div style={{ fontSize: "1.15rem", fontWeight: 800, color: "var(--intel-accent)",
                    fontFamily: "'SF Mono','Fira Code',monospace" }}>
        {value}
      </div>
      {sub && (
        <div style={{ fontSize: "0.62rem", color: "var(--intel-text-dim)", marginTop: 2 }}>
          {sub}
        </div>
      )}
    </div>
  );
}

export function StatsRow() {
  const { data: stats } = useIntelStats();

  const winRate = stats?.win_rate_7d != null
    ? `${stats.win_rate_7d}%`
    : "—";

  return (
    <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 10, marginBottom: 20 }}>
      <MetricTile label="Today's Scans"  value={stats?.scans_today ?? "—"} sub="scheduled runs" />
      <MetricTile label="Alerts Fired"   value={stats?.alerts_today ?? "—"}
                  sub={`${stats?.suppressed_today ?? 0} suppressed by critic`} />
      <MetricTile label="7d Win Rate"    value={winRate} sub="alerted signals only" />
      <MetricTile label="Regime"         value={stats?.regime ?? "—"}
                  sub={`VIX ${stats?.vix ?? "—"}`} />
    </div>
  );
}
```

- [ ] **Step 2: Create `frontend/src/components/Intelligence/RegimeCard.tsx`**

```tsx
import { useIntelStats } from "../../hooks/useIntelStats";

function Row({ label, value, ok }: { label: string; value: string; ok?: boolean }) {
  return (
    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center",
                  padding: "5px 0", borderBottom: "1px solid var(--intel-border2)" }}>
      <span style={{ fontSize: "0.62rem", color: "var(--intel-text-dim2)",
                     textTransform: "uppercase", letterSpacing: "0.08em" }}>
        {label}
      </span>
      <span style={{ fontSize: "0.72rem", fontWeight: 700, fontFamily: "monospace",
                     color: ok === false ? "#fde68a" : "var(--intel-accent)" }}>
        {value}
      </span>
    </div>
  );
}

export function RegimeCard() {
  const { data: stats } = useIntelStats();

  return (
    <div style={{ background: "var(--intel-panel)", border: "1px solid var(--intel-border)",
                  borderRadius: 12, overflow: "hidden", boxShadow: "var(--intel-glow)" }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between",
                    padding: "10px 14px", background: "var(--intel-toggle-active)",
                    borderBottom: "1px solid var(--intel-border2)" }}>
        <span style={{ fontSize: "0.65rem", fontWeight: 700, letterSpacing: "0.12em",
                       textTransform: "uppercase", color: "var(--intel-accent2)" }}>
          Market Regime
        </span>
        <span style={{ fontSize: "0.62rem", color: "var(--intel-text-dim2)" }}>Live</span>
      </div>
      <div style={{ padding: "12px 14px" }}>
        <Row label="Regime" value={stats?.regime ?? "—"} />
        <Row label="Mode" value={stats?.mode ?? "—"} />
        <Row label="VIX" value={stats?.vix != null ? String(stats.vix) : "—"} />
        <Row label="Critic" value="ACTIVE" />
        <div style={{ borderBottom: "none" }} />
      </div>
    </div>
  );
}
```

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/Intelligence/StatsRow.tsx frontend/src/components/Intelligence/RegimeCard.tsx
git commit -m "feat: add StatsRow and RegimeCard Intelligence components"
```

---

## Task 14: WeeklySummaryCard

**Files:**
- Create: `frontend/src/components/Intelligence/WeeklySummaryCard.tsx`

- [ ] **Step 1: Create `frontend/src/components/Intelligence/WeeklySummaryCard.tsx`**

```tsx
import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { useIntelSummary } from "../../hooks/useIntelStats";
import { generateSummary } from "../../api/intelligence";

export function WeeklySummaryCard() {
  const { data: summary } = useIntelSummary();
  const queryClient = useQueryClient();
  const [loading, setLoading] = useState(false);

  async function handleRegenerate() {
    setLoading(true);
    try {
      await generateSummary(7);
      await queryClient.invalidateQueries({ queryKey: ["intel-summary"] });
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{ background: "var(--intel-panel)", border: "1px solid var(--intel-border)",
                  borderRadius: 12, overflow: "hidden", boxShadow: "var(--intel-glow)",
                  marginBottom: 14 }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between",
                    padding: "10px 14px", background: "var(--intel-toggle-active)",
                    borderBottom: "1px solid var(--intel-border2)" }}>
        <span style={{ fontSize: "0.65rem", fontWeight: 700, letterSpacing: "0.12em",
                       textTransform: "uppercase", color: "var(--intel-accent2)" }}>
          Weekly Intelligence Summary
        </span>
        <span style={{ fontSize: "0.62rem", color: "var(--intel-text-dim2)" }}>
          {summary?.generated_at
            ? new Date(summary.generated_at).toLocaleDateString()
            : "Not yet generated"}
        </span>
      </div>
      <div style={{ padding: "12px 14px" }}>
        <p style={{ fontSize: "0.71rem", color: "var(--intel-text-dim)", lineHeight: 1.65,
                    fontStyle: "italic", margin: 0 }}>
          {summary?.summary_text ?? "No summary yet. Click Regenerate to generate one."}
        </p>
        <button
          onClick={handleRegenerate}
          disabled={loading}
          style={{
            display: "inline-block",
            marginTop: 10,
            fontSize: "0.62rem",
            color: loading ? "var(--intel-text-dim2)" : "var(--intel-accent2)",
            border: "1px solid var(--intel-border)",
            borderRadius: 5,
            padding: "4px 10px",
            cursor: loading ? "not-allowed" : "pointer",
            letterSpacing: "0.06em",
            textTransform: "uppercase",
            background: "transparent",
            transition: "background 0.2s",
          }}
        >
          {loading ? "Generating..." : "↻ Regenerate Summary"}
        </button>
      </div>
    </div>
  );
}
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/components/Intelligence/WeeklySummaryCard.tsx
git commit -m "feat: add WeeklySummaryCard with LLM summary + regenerate button"
```

---

## Task 15: CriticFeed

**Files:**
- Create: `frontend/src/components/Intelligence/CriticFeed.tsx`

- [ ] **Step 1: Create `frontend/src/components/Intelligence/CriticFeed.tsx`**

```tsx
import { useSignals } from "../../hooks/useIntelStats";
import type { SignalLogRow } from "../../types";

function VerdictBadge({ verdict }: { verdict: SignalLogRow["critic_verdict"] }) {
  if (!verdict) {
    return (
      <span style={{ fontSize: "0.58rem", fontWeight: 700, letterSpacing: "0.08em",
                     padding: "2px 7px", borderRadius: 4,
                     background: "rgba(255,255,255,0.06)", color: "rgba(255,255,255,0.4)",
                     border: "1px solid rgba(255,255,255,0.1)" }}>
        PENDING
      </span>
    );
  }
  if (verdict === "go") {
    return (
      <span style={{ fontSize: "0.58rem", fontWeight: 700, letterSpacing: "0.08em",
                     padding: "2px 7px", borderRadius: 4,
                     background: "var(--intel-go-bg)", color: "var(--intel-go-color)",
                     border: "1px solid var(--intel-go-border)" }}>
        ▲ ALERT
      </span>
    );
  }
  if (verdict === "fallback_threshold") {
    return (
      <span style={{ fontSize: "0.58rem", fontWeight: 700, letterSpacing: "0.08em",
                     padding: "2px 7px", borderRadius: 4,
                     background: "rgba(245,158,11,0.1)", color: "#fde68a",
                     border: "1px solid rgba(245,158,11,0.25)" }}>
        THRESHOLD
      </span>
    );
  }
  return (
    <span style={{ fontSize: "0.58rem", fontWeight: 700, letterSpacing: "0.08em",
                   padding: "2px 7px", borderRadius: 4,
                   background: "var(--intel-skip-bg)", color: "var(--intel-skip-color)",
                   border: "1px solid var(--intel-skip-border)" }}>
      ✕ SUPPRESSED
    </span>
  );
}

function ScoreBar({ score }: { score: number | null }) {
  const pct = score != null ? Math.max(0, Math.min(100, score)) : 0;
  const gradient = pct >= 65
    ? "var(--intel-score-high)"
    : pct >= 45
    ? "var(--intel-score-mid)"
    : "var(--intel-score-low)";

  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center",
                  gap: 3, paddingTop: 4, flexShrink: 0 }}>
      <div style={{ width: 5, borderRadius: 3,
                    background: "rgba(255,255,255,0.06)", height: 40,
                    display: "flex", alignItems: "flex-end", overflow: "hidden" }}>
        <div style={{ width: "100%", borderRadius: 3,
                      background: gradient, height: `${pct}%` }} />
      </div>
      <span style={{ fontSize: "0.58rem", color: "var(--intel-text-dim2)",
                     fontFamily: "monospace" }}>
        {score != null ? score : "—"}
      </span>
    </div>
  );
}

function PulseDot() {
  return (
    <span style={{
      display: "inline-block", width: 5, height: 5, borderRadius: "50%",
      background: "var(--intel-accent)", marginRight: 4, verticalAlign: "middle",
      animation: "pulse 1.2s ease-in-out infinite",
    }} />
  );
}

function SignalRow({ signal }: { signal: SignalLogRow }) {
  const isPending = !signal.critic_verdict;

  return (
    <div style={{ display: "grid", gridTemplateColumns: "1fr 36px", gap: 10,
                  alignItems: "start", padding: "9px 0",
                  borderBottom: "1px solid var(--intel-border2)",
                  opacity: isPending ? 0.5 : 1 }}>
      <div>
        <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 3 }}>
          <span style={{ fontSize: "0.85rem", fontWeight: 800, color: "var(--intel-text-color, #e2e8f0)",
                         fontFamily: "'SF Mono','Fira Code',monospace" }}>
            {signal.ticker}
          </span>
          <span style={{ fontSize: "0.62rem", color: "var(--intel-text-dim)" }}>
            {signal.strategy}
          </span>
          {signal.rs_percentile != null && (
            <span style={{ fontSize: "0.58rem", fontWeight: 700, letterSpacing: "0.08em",
                           padding: "2px 7px", borderRadius: 4,
                           background: "rgba(255,255,255,0.06)", color: "rgba(255,255,255,0.45)",
                           border: "1px solid rgba(255,255,255,0.1)", marginLeft: "auto" }}>
              RS {signal.rs_percentile}
            </span>
          )}
          <VerdictBadge verdict={signal.critic_verdict} />
        </div>
        <div style={{ fontSize: "0.67rem", color: "var(--intel-text-dim)",
                      fontStyle: "italic", lineHeight: 1.5, paddingLeft: 2 }}>
          {isPending ? (
            <><PulseDot />Evaluating context...</>
          ) : (
            signal.critic_reasoning ?? "No reasoning provided."
          )}
        </div>
      </div>
      <ScoreBar score={signal.critic_score} />
    </div>
  );
}

export function CriticFeed() {
  const today = new Date().toISOString().split("T")[0];
  const { data: signals = [], isLoading } = useSignals({ limit: 50, since: today });

  const panelHeaderStyle = {
    display: "flex", alignItems: "center", justifyContent: "space-between",
    padding: "10px 14px", background: "var(--intel-toggle-active)",
    borderBottom: "1px solid var(--intel-border2)",
  };

  const alerted = signals.filter((s) => s.critic_verdict === "go" || s.critic_verdict === "fallback_threshold").length;
  const suppressed = signals.filter((s) => s.critic_verdict === "suppress").length;

  return (
    <div style={{ background: "var(--intel-panel)", border: "1px solid var(--intel-border)",
                  borderRadius: 12, overflow: "hidden", boxShadow: "var(--intel-glow)" }}>
      <div style={panelHeaderStyle}>
        <div>
          <div style={{ display: "flex", gap: 5, marginBottom: 4 }}>
            {["#ef4444", "#f59e0b", "#4ade80"].map((c, i) => (
              <div key={i} style={{ width: 8, height: 8, borderRadius: "50%",
                                    background: c, opacity: 0.6 }} />
            ))}
          </div>
          <div style={{ fontSize: "0.65rem", fontWeight: 700, letterSpacing: "0.12em",
                        textTransform: "uppercase", color: "var(--intel-accent2)" }}>
            Critic Evaluation · Today
          </div>
        </div>
        <div style={{ fontSize: "0.62rem", color: "var(--intel-text-dim2)" }}>
          {signals.length} candidates · {alerted} alerted · {suppressed} suppressed
        </div>
      </div>

      <div style={{ padding: "8px 12px" }}>
        {isLoading && (
          <div style={{ fontSize: "0.72rem", color: "var(--intel-text-dim2)", padding: "16px 0" }}>
            Loading signals...
          </div>
        )}
        {!isLoading && signals.length === 0 && (
          <div style={{ fontSize: "0.72rem", color: "var(--intel-text-dim2)", padding: "16px 0" }}>
            No signals evaluated today. Next scan runs at :30 past the hour during market hours.
          </div>
        )}
        {signals.map((signal) => (
          <SignalRow key={signal.id} signal={signal} />
        ))}
      </div>

      <style>{`
        @keyframes pulse {
          0%, 100% { opacity: 0.3; transform: scale(0.9); }
          50% { opacity: 1; transform: scale(1.2); }
        }
      `}</style>
    </div>
  );
}
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/components/Intelligence/CriticFeed.tsx
git commit -m "feat: add CriticFeed component (signal rows with verdict, reasoning, score bars)"
```

---

## Task 16: IntelligencePage and Navigation

**Files:**
- Create: `frontend/src/pages/IntelligencePage.tsx`
- Modify: `frontend/src/components/layout/MainLayout.tsx`

- [ ] **Step 1: Create `frontend/src/pages/IntelligencePage.tsx`**

```tsx
import { useEffect } from "react";
import { ThemeToggle } from "../components/Intelligence/ThemeToggle";
import { StatsRow } from "../components/Intelligence/StatsRow";
import { CriticFeed } from "../components/Intelligence/CriticFeed";
import { WeeklySummaryCard } from "../components/Intelligence/WeeklySummaryCard";
import { RegimeCard } from "../components/Intelligence/RegimeCard";

export function IntelligencePage() {
  // Apply saved theme on mount
  useEffect(() => {
    const saved = localStorage.getItem("ss_intel_theme") || "intel";
    document.documentElement.setAttribute("data-theme", saved);
    return () => {
      // Reset to default theme when leaving the Intelligence page
      document.documentElement.removeAttribute("data-theme");
    };
  }, []);

  return (
    <div
      style={{
        background: "linear-gradient(160deg, var(--intel-bg) 0%, var(--intel-bg2) 100%)",
        color: "#e2e8f0",
        fontFamily: "var(--intel-font)",
        minHeight: "100vh",
        padding: 24,
        transition: "background 0.4s",
      }}
    >
      {/* Header */}
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between",
                    marginBottom: 20, paddingBottom: 14,
                    borderBottom: "1px solid var(--intel-border2)" }}>
        <div>
          <div style={{ fontSize: "0.75rem", fontWeight: 700, letterSpacing: "0.15em",
                        textTransform: "uppercase", color: "var(--intel-accent)" }}>
            Signal Intelligence
          </div>
          <div style={{ fontSize: "0.65rem", color: "var(--intel-text-dim2)", marginTop: 2,
                        letterSpacing: "0.05em" }}>
            Critic · Run Log · Performance
          </div>
        </div>
        <ThemeToggle />
      </div>

      {/* Stats row */}
      <StatsRow />

      {/* Main grid */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 340px", gap: 16 }}>
        <CriticFeed />
        <div>
          <WeeklySummaryCard />
          <RegimeCard />
        </div>
      </div>
    </div>
  );
}
```

- [ ] **Step 2: Add Intelligence tab to `frontend/src/components/layout/MainLayout.tsx`**

Add import at the top with the other page imports:

```tsx
import { IntelligencePage } from "../../pages/IntelligencePage";
```

Add the `Activity` icon to the lucide-react import (it exists in lucide-react):

```tsx
import { BarChart3, BookOpen, GraduationCap, History, PieChart, Activity } from "lucide-react";
```

Add to the `TABS` array after `{ path: "/historical", ... }`:

```tsx
  { path: "/intelligence", label: "Intelligence", icon: Activity },
```

Update the `activeTab` computation to include "intelligence":

```tsx
    const tab = path.slice(1).split("/")[0];
    return ["journal", "portfolio", "historical", "guide", "intelligence"].includes(tab)
      ? tab
      : "scanner";
```

Add the page rendering inside `<main>`, after the `guide` div:

```tsx
        <div className={activeTab === "intelligence" ? "block" : "hidden"}>
          <IntelligencePage />
        </div>
```

- [ ] **Step 3: Build frontend to verify no TypeScript errors**

```bash
cd frontend && npm run build
```

Expected: Build succeeds with 0 errors.

- [ ] **Step 4: Start the dev server and smoke-test**

```bash
cd frontend && npm run dev
```

Open `http://localhost:5173`, click **Intelligence** in the sidebar. Verify:
- Page renders with Intel Terminal green theme
- Theme toggle switches between Intel/Tank/Tide
- Stats row shows "—" placeholders (no data yet)
- CriticFeed shows "No signals evaluated today" empty state
- Summary card shows "No summary yet"
- No console errors

- [ ] **Step 5: Commit**

```bash
git add frontend/src/pages/IntelligencePage.tsx frontend/src/components/layout/MainLayout.tsx
git commit -m "feat: add IntelligencePage and Intelligence nav tab"
```

---

## Task 17: Railway Deployment Setup

**Files:**
- No code changes needed (`DB_PATH` already uses `TRADES_DB_PATH` env var in `database.py`)

- [ ] **Step 1: Verify DB_PATH env var support**

Confirm `backend/db/database.py` line 10 reads:
```python
DB_PATH = os.environ.get("TRADES_DB_PATH", str(DB_DIR / "trades.db"))
```
This is already correct — no change needed.

- [ ] **Step 2: Set Railway environment variables**

In the Railway dashboard for this project, set the following env vars:

| Variable | Value |
|----------|-------|
| `TRADES_DB_PATH` | `/data/trades.db` |
| `SCAN_SCHEDULE_ENABLED` | `true` |
| `ANTHROPIC_API_KEY` | `<your Anthropic API key>` |
| `SCAN_NOTIFY_EMAIL` | `true` |
| `ALERT_EMAIL` | `<your email>` |
| `SMTP_USER` | `<Gmail address>` |
| `SMTP_PASS` | `<Gmail app password>` |
| `APP_URL` | `<your Railway public URL>` |

- [ ] **Step 3: Deploy to Railway**

```bash
# From SwingScanner_React root:
railway up
```

Expected: Deploy succeeds, health check at `/api/health` returns `{"status":"ok"}`.

- [ ] **Step 4: Verify scheduler starts**

Check Railway logs for:
```
[scheduler] Started. Scans run Mon-Fri at :30 past the hour (9:30–15:30 ET) + 3:45 PM EOD.
```

- [ ] **Step 5: Decommission launchd scripts (macOS)**

Once Railway is running reliably, unload the local launchd agents:

```bash
launchctl unload ~/Library/LaunchAgents/com.swingscanner.alerts.plist
launchctl unload ~/Library/LaunchAgents/com.swingscanner.snapshot.plist
```

The Railway-hosted scheduler handles alerts via email/SMS from this point forward.

---

## Self-Review Checklist

### Spec coverage

| Spec requirement | Covered by task |
|-----------------|----------------|
| scan_runs table | Task 2 |
| signal_log table | Task 2 |
| performance_summaries table | Task 2 |
| run_logger.open_scan_run / write_candidates / close_scan_run | Task 3 |
| outcome_resolver.resolve_outcomes nightly | Task 4 |
| critic.evaluate_signals (Sonnet, caching, fallback) | Task 5 |
| feedback.generate_weekly_summary + on_demand | Task 6 |
| GET /api/intelligence/signals | Task 7 |
| GET /api/intelligence/runs | Task 7 |
| GET /api/intelligence/summary | Task 7 |
| POST /api/intelligence/summary/generate | Task 7 |
| GET /api/intelligence/stats | Task 7 |
| Scheduler wiring (run_logger + critic in scan loop) | Task 8 |
| New APScheduler jobs (resolve_outcomes, weekly_summary) | Task 8 |
| SCAN_ALERT_MAX_SIGNALS env var | Task 8 |
| TypeScript types for all new entities | Task 9 |
| API client intelligence.ts | Task 9 |
| useIntelStats / useSignals / useIntelSummary hooks | Task 10 |
| CSS theme variables (Intel/Tank/Tide) | Task 11 |
| ThemeToggle (localStorage persistence) | Task 12 |
| StatsRow (4 metric tiles) | Task 13 |
| RegimeCard | Task 13 |
| WeeklySummaryCard (↻ Regenerate) | Task 14 |
| CriticFeed (signal rows, verdict badges, score bars) | Task 15 |
| IntelligencePage assembly + nav wiring | Task 16 |
| Railway env vars + TRADES_DB_PATH confirmation | Task 17 |
| Legacy launchd script decommission | Task 17 |

All spec requirements covered.
