# Agentic SwingScanner — Phase 1 Design

**Date:** 2026-05-08  
**Scope:** Run log, LLM critic, feedback aggregator, Intelligence UI  
**Target environment:** Railway (FastAPI + React/Vite, SQLite on `/data` volume)  
**Out of scope (future phases):** Multi-agent decomposition, Optuna re-optimization loop, regime-triggered parameter adjustment

---

## 1. Goals

Transform the existing hourly-scan pipeline from a fire-and-forget alerter into a self-logging, self-evaluating system that:

1. Records a structured log of every scan run and every candidate signal, including the market context and indicator state that caused each signal to fire.
2. Routes candidate signals through an LLM critic (Claude Sonnet) before any SMS/email alert is dispatched. The critic returns a per-signal go/suppress verdict with natural-language reasoning.
3. Back-fills signal outcomes over time so the critic has a real performance baseline — not static hardcoded win rates.
4. Generates a weekly natural-language performance summary and surfaces it on demand.
5. Exposes all of the above through a new **Intelligence** page in the React frontend, styled as an Intel Terminal (Pip-Boy aesthetic) with Tank and Tide theme variants toggleable at runtime.

Nothing in the existing scanner, strategy, or notification code is rewritten. All changes are additive.

---

## 2. Architecture

```
┌─────────────────────────────────────────────────────────┐
│  APScheduler (inside FastAPI process, Railway 24/7)     │
│                                                         │
│  ┌─────────────────── run_scheduled_scan() ──────────┐  │
│  │                                                   │  │
│  │  1. run_logger.open_scan_run()   → scan_run_id   │  │
│  │  2. run_scan_service()           → candidates    │  │
│  │  3. run_logger.write_candidates()                │  │
│  │  4. critic.evaluate_signals()    → verdicts      │  │  ← Sonnet LLM call
│  │  5. filter verdict == "go"                       │  │
│  │  6. send_scan_alert()            (unchanged)     │  │
│  │  7. run_logger.close_scan_run()                  │  │
│  └───────────────────────────────────────────────────┘  │
│                                                         │
│  weekly_summary job  (Mon 6 AM ET)                      │  ← Sonnet LLM call
│  resolve_outcomes job (nightly 9 PM ET)                 │  ← pure Python
└─────────────────────────────────────────────────────────┘
          │                        │
          ▼                        ▼
    trades.db (SQLite)       React Frontend
    /data/trades.db          IntelligencePage
    (Railway volume)         CriticFeed + Sidebar
```

---

## 3. Data Layer

### 3.1 New table: `scan_runs`

One row per scheduled scan execution.

```sql
CREATE TABLE IF NOT EXISTS scan_runs (
    id            TEXT PRIMARY KEY,        -- uuid4
    run_at        TEXT NOT NULL,           -- ISO timestamp ET
    label         TEXT NOT NULL,           -- "hourly" | "eod" | "manual"
    regime        TEXT,                    -- STRONG_BULL | BULL | NEUTRAL | CHOPPY | BEAR | STRONG_BEAR
    mode          TEXT,                    -- BULL | BEAR | NEUTRAL | CHOPPY
    vix           REAL,
    spy_vs_50ma   REAL,
    breadth       REAL,
    universe      TEXT,
    candidates_n  INTEGER DEFAULT 0,
    alerted_n     INTEGER DEFAULT 0,
    suppressed_n  INTEGER DEFAULT 0,
    elapsed_s     REAL
);
```

### 3.2 New table: `signal_log`

One row per candidate signal evaluated per scan.

```sql
CREATE TABLE IF NOT EXISTS signal_log (
    id               TEXT PRIMARY KEY,     -- uuid4
    scan_run_id      TEXT NOT NULL REFERENCES scan_runs(id),
    ticker           TEXT NOT NULL,
    strategy         TEXT,
    grade            TEXT,                 -- A | B
    composite_score  REAL,
    entry            REAL,
    stop             REAL,
    target           REAL,
    risk_reward      REAL,
    rs_percentile    INTEGER,
    sector           TEXT,
    vix_regime       TEXT,
    earnings_days    INTEGER,              -- NULL if no upcoming earnings
    gap_risk_score   INTEGER,

    -- Critic output (populated after LLM call)
    critic_score     INTEGER,              -- 0-100
    critic_verdict   TEXT,                 -- "go" | "suppress" | "fallback_threshold"
    critic_reasoning TEXT,                 -- 1-3 sentence explanation
    critic_flags     TEXT,                 -- JSON array e.g. ["earnings_risk","low_rs"]
    alerted          INTEGER DEFAULT 0,    -- 1 if SMS/email was sent

    -- Outcome (back-filled by nightly resolver)
    outcome             TEXT,              -- "win" | "loss" | "expired" | NULL
    outcome_pct         REAL,
    outcome_days        INTEGER,
    outcome_recorded_at TEXT
);
```

### 3.3 New table: `performance_summaries`

One row per generated summary. React reads the latest row on page load.

```sql
CREATE TABLE IF NOT EXISTS performance_summaries (
    id           TEXT PRIMARY KEY,         -- uuid4
    generated_at TEXT NOT NULL,            -- ISO timestamp
    period_days  INTEGER NOT NULL,         -- 7 for weekly
    summary_text TEXT NOT NULL,            -- LLM-generated paragraph(s)
    stats_json   TEXT                      -- raw aggregated stats snapshot (JSON)
);
```

### 3.4 Migration

Tables are created idempotently on FastAPI startup inside the existing `init_db()` call in `db/database.py`. No migration tool required — all `CREATE TABLE IF NOT EXISTS`.

---

## 4. Backend Services

All new files live in `SwingScanner_React/backend/services/`.

### 4.1 `run_logger.py` — pure Python

**Responsibilities:**
- `open_scan_run(label, market_ctx, universe) -> str`: Inserts a `scan_runs` row, returns `scan_run_id`.
- `write_candidates(scan_run_id, signals) -> None`: Inserts one `signal_log` row per candidate with critic fields NULL.
- `close_scan_run(scan_run_id, alerted_n, suppressed_n, elapsed_s) -> None`: Updates the `scan_runs` row.

No external calls. Wraps SQLite writes in try/except so a logging failure never kills a scan.

### 4.2 `critic.py` — Claude Sonnet via Anthropic SDK

**Responsibilities:**
- `evaluate_signals(scan_run_id, signals, market_ctx) -> List[dict]`

**LLM call design:**

- Model: `claude-sonnet-4-6`
- Prompt caching applied to: system prompt + recent outcome history (static across the scan batch)
- Dynamic (uncached) portion: the current signal batch + market context snapshot
- Response format: structured JSON — one object per signal with `ticker`, `score` (0–100), `verdict` ("go"/"suppress"), `reasoning` (string), `flags` (array of strings)

**System prompt context includes:**
- Current market regime, VIX, breadth, entry bias
- Last 30 signal outcomes from `signal_log` grouped by strategy (win rate, avg outcome %, sample size)
- Explicit instructions to reason about: earnings proximity, RS rank, ATR validity, strategy fit to regime, gap risk score, historical win rate for this strategy in this regime

**Fallback:** If the Anthropic API call fails or times out (10s timeout), fall back to `composite_score >= 0.65` threshold and mark `critic_verdict = "fallback_threshold"` in the log. Alerts continue — the critic never silently kills the pipeline.

**Cost estimate:** ~$0.03–0.08/scan with prompt caching on Sonnet. ~40 scans/week ≈ $1.50–3.50/week.

### 4.3 `feedback.py` — Claude Sonnet, on-demand + scheduled

**Responsibilities:**
- `generate_weekly_summary(days=7) -> str`: Queries `signal_log` for the past N days, aggregates stats by strategy + regime + outcome, calls Sonnet for a 3–4 sentence summary + recommendation. Inserts result into `performance_summaries`.
- `generate_on_demand_summary(days=7) -> str`: Same logic, called by the React UI's "↻ Regenerate" button via `POST /api/intelligence/summary/generate`.

**Summary includes all signals regardless of composite_score** — suppressed signals are included so the summary can reason about what the critic filtered out.

**Escalation signal:** If the 7-day win rate for any strategy drops below 35% with sample size ≥ 5, the summary flags it explicitly: "Breakout signals underperforming — recommend reducing alert threshold or pausing strategy until regime improves."

### 4.4 `outcome_resolver.py` — pure Python, nightly

**Responsibilities:**
- `resolve_outcomes() -> None`: Runs nightly at 9 PM ET.

**Logic:**
1. Find all `signal_log` rows where `outcome IS NULL` and `run_at` is older than 2 trading days.
2. For each, query `trades` for a row matching `ticker` and `entry_date` within 3 calendar days of `signal_log.run_at`.
3. If found and `status = 'CLOSED'`: back-fill `outcome` ("win" if `pnl_dollar > 0` else "loss"), `outcome_pct`, `outcome_days`.
4. If no match found and signal is older than 10 trading days: mark `outcome = 'expired'`.

Expired signals (no trade taken) are excluded from win-rate calculations in the critic's context window but included in the weekly summary count.

---

## 5. API Endpoints

New router: `SwingScanner_React/backend/routers/intelligence.py`, mounted at `/api/intelligence`.

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/intelligence/signals` | Signal log rows. Query params: `limit` (default 50), `run_id`, `verdict` (go\|suppress\|all), `since` (ISO date). |
| `GET` | `/api/intelligence/runs` | Scan run rows. Query param: `limit` (default 20). |
| `GET` | `/api/intelligence/summary` | Latest row from `performance_summaries`. |
| `POST` | `/api/intelligence/summary/generate` | Triggers `feedback.generate_on_demand_summary()`. Returns generated text. |
| `GET` | `/api/intelligence/stats` | Aggregated header stats: scans today, alerts fired today, 7d win rate, current regime. Pure DB query. |

All endpoints are read-only except `POST /summary/generate`. No auth required (same pattern as existing endpoints).

---

## 6. React Frontend

### 6.1 New page

`frontend/src/pages/IntelligencePage.tsx` — added to the existing nav.

### 6.2 New components (`frontend/src/components/Intelligence/`)

**`CriticFeed.tsx`**
- Fetches `GET /api/intelligence/signals?limit=50&since=today`.
- Polls every 60 seconds during market hours (9:30–16:00 ET weekdays), pauses outside hours.
- Renders each signal as a row: ticker + strategy + RS badge + GO/SUPPRESSED badge + critic reasoning + vertical score bar.
- Signals with `critic_verdict = NULL` (being evaluated) show a pulse dot and cursor blink.
- Signals with `critic_verdict = 'fallback_threshold'` show a neutral "THRESHOLD" badge.

**`ThemeToggle.tsx`**
- Three buttons: Intel (green, default) | Tank (blue) | Tide (purple).
- Applies CSS custom properties to the page root via `data-theme` attribute.
- Persists selection to `localStorage` key `ss_intel_theme`.

**`WeeklySummaryCard.tsx`**
- Fetches `GET /api/intelligence/summary` on mount.
- Shows generated paragraph + "↻ Regenerate" button.
- Button calls `POST /api/intelligence/summary/generate`, shows spinner, refreshes on response.

**`RegimeCard.tsx`**
- Fetches `GET /api/intelligence/stats`, refreshes every 5 minutes.
- Displays: regime, VIX + direction, SPY vs 50MA, breadth, entry bias, critic mode (ACTIVE / FALLBACK).

**`StatsRow.tsx`**
- Four metric cards: scans today, alerts fired, 7d win rate, regime label.
- Same data source as RegimeCard (shared fetch via `useIntelStats` hook).

### 6.3 Shared hook

`frontend/src/hooks/useIntelStats.ts` — fetches `/api/intelligence/stats`, used by both `StatsRow` and `RegimeCard` to avoid duplicate calls. Uses the existing `useMarketMode` hook for regime data rather than duplicating the market context fetch.

### 6.4 Theme implementation

Three theme variants defined as CSS custom property sets in `index.css`, selected via `[data-theme="intel"]` (default), `[data-theme="tank"]`, `[data-theme="tide"]`. The Intelligence page components reference only the custom properties — no hardcoded colors.

---

## 7. Scheduler Wiring

### 7.1 Modified: `scheduler.py`

`run_scheduled_scan()` wraps the existing scan call. The scan logic itself (`run_scan_service`) is unchanged.

```python
# New flow (pseudocode)
scan_run_id = run_logger.open_scan_run(label, market_ctx, universe)
result = run_scan_service(...)
run_logger.write_candidates(scan_run_id, result["setups"])
verdicts = critic.evaluate_signals(scan_run_id, result["setups"], market_ctx)
# critic.py queries signal_log internally for the last 30 outcomes to build its context
approved = [s for s, v in zip(result["setups"], verdicts) if v["verdict"] == "go"]
send_scan_alert(approved[:5], result["market_context"])   # unchanged
run_logger.close_scan_run(scan_run_id, len(approved), len(verdicts) - len(approved), elapsed)
```

**Retired:** `SCAN_ALERT_MIN_SCORE` env var. The critic verdict replaces it. If the critic call fails, fall back to `composite_score >= 0.65` (graceful degradation).

### 7.2 New APScheduler jobs

Added to `start_scheduler()`:

```python
# Nightly outcome resolver — 9 PM ET
sched.add_job(outcome_resolver.resolve_outcomes,
    CronTrigger(day_of_week="mon-fri", hour=21, minute=0, timezone=ET),
    id="resolve_outcomes", replace_existing=True)

# Weekly performance summary — Monday 6 AM ET
sched.add_job(feedback.generate_weekly_summary,
    CronTrigger(day_of_week="mon", hour=6, minute=0, timezone=ET),
    id="weekly_summary", replace_existing=True)
```

---

## 8. Railway Deployment

### 8.1 Prerequisites

The `railway.toml` and `Dockerfile` already exist and are production-ready. Required changes before deploying:

1. **DB path:** `db/database.py` must read `DB_PATH` from env, defaulting to `/data/trades.db`. Change: one line in `database.py` where `DB_PATH` is currently hardcoded.

2. **New env vars to set in Railway dashboard:**
   - `SCAN_SCHEDULE_ENABLED=true`
   - `ANTHROPIC_API_KEY=<key>` (for critic + feedback LLM calls)
   - `SCAN_NOTIFY_EMAIL=true` + SMTP or SendGrid credentials (already supported by `notifications.py`)
   - `APP_URL=<railway-public-url>` (included in alert emails)

3. **Add to `requirements.txt`:**
   - `anthropic>=0.25.0`

### 8.2 Legacy script retirement

`alert_open_trades.py` and `snapshot_open_trades.py` use `osascript` (macOS iMessage) and cannot run on Railway. Once the FastAPI backend is deployed to Railway with `SCAN_SCHEDULE_ENABLED=true`:

- Signal alerts are handled by `send_scan_alert()` in `notifications.py` (email/SMS) — already implemented.
- The daily portfolio snapshot can become a scheduled `services/portfolio.py` call in the same FastAPI process (future small addition, not in this spec).
- The launchd plists are decommissioned.

---

## 9. Implicit Assumptions Made Explicit

The following values are currently hardcoded in the codebase and should become configurable agent parameters (env vars or DB-stored config) as part of this work:

| Location | Current hardcoded value | Becomes |
|----------|------------------------|---------|
| `scheduler.py` | `SCAN_ALERT_MIN_SCORE=0.65` | Retired — replaced by critic verdict |
| `scheduler.py` | `SCAN_ALERT_MIN_GRADE="A"` | Retained as critic context hint, not a hard filter |
| `scoring.py` | `BASE_WIN_RATES` (static dict) | Still used as prior; critic augments with observed outcomes |
| `scheduler.py` | Batch size `[:5]` sent to `send_scan_alert` | `SCAN_ALERT_MAX_SIGNALS` env var (default 5) |
| `outcome_resolver.py` | 3-day match window for trade → signal | `OUTCOME_MATCH_WINDOW_DAYS` env var (default 3) |
| `outcome_resolver.py` | 10-day expiry window | `OUTCOME_EXPIRY_DAYS` env var (default 10) |

---

## 10. Out of Scope (Future Phases)

- **Multi-agent decomposition:** Separating scanner, risk-filter, and alert into distinct processes with message-passing. Architecture supports this (the critic is already a clean boundary) but it's not needed now.
- **Optuna re-optimization loop:** Feeding `signal_log` outcomes back into Optuna trials to update strategy weights. The outcome data this spec produces is the prerequisite; the Optuna integration is Phase 2.
- **Regime-triggered parameter pausing:** Automatically pausing a strategy when its win rate drops below threshold. The escalation language in the weekly summary is the human-in-the-loop version; full automation is Phase 3.
- **Portfolio snapshot via scheduler:** Replacing `snapshot_open_trades.py` with a FastAPI-scheduled endpoint. Small addition, separate ticket.
