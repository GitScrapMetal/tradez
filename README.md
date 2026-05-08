# SwingScanner React

A swing trading scanner and journal with a React/Vite/TypeScript frontend and FastAPI Python backend. Rebuild of the original Streamlit app (SwingScanner_Local).

---

## How It Works

### Overview

SwingScanner helps you find swing trade setups, track positions, and manage risk. It:

1. **Scans** a stock universe for pullback, breakout, reversal, and failed-breakout setups
2. **Adapts** scan filters and position sizing to current market conditions (Bull, Bear, Neutral, Choppy)
3. **Tracks** open and closed trades in a SQLite journal
4. **Reports** performance stats, cumulative P&L, and historical trends

### Market Context (Automatic)

On the Scanner page, the top section shows live market conditions:

- **Regime** — BULL, BEAR, NEUTRAL, or CHOPPY (from SPY, QQQ, VIX)
- **SPY vs 50MA** — Trend strength
- **VIX** — Volatility level
- **Breadth** — Where price sits in the 20-day range
- **Risk Multiplier** — How much to adjust position sizes (0.5x–1.5x)

When you run a scan, the backend uses this context to:

- **Bull**: Favor pullbacks and breakouts, full size
- **Bear**: Favor reversals and failed breakouts, 50% size, stricter filters
- **Neutral**: Balanced settings
- **Choppy**: Tight bases, failed breakouts, reduced size

### Scanner

- **Universe**: Top Momentum (auto), Full (150+ stocks), Mega Cap, Tech, or Custom tickers
- **Strategies**: Pullback, Breakout, Reversal, Failed Breakout (toggle each)
- **Results**: Setups with entry, stop, target, R/R, RS rating, grade (A/B/C), composite score
- **Top Picks**: Top 3 by composite score with plain-English explanations
- **Scan Presets**: One-click filters (e.g. A-grade only, quality focus)
- **Position Calculator**: Account size × risk% ÷ risk per share
- **Export for AI Review**: Copy setups to clipboard for Claude or other AI review

### Journal

- **Open Trades**: Current positions with entry, stop, target, size, current price, P&L
- **Stop & Target**: Clearly shown for each trade (red = stop, green = target)
- **Charts**: Candlestick charts for open trades (from entry date) and scan results
- **Closed Trades**: History with P&L, tax status, hold days
- **Summary**: Total realized P&L, taxes owed, net after tax

### Portfolio

- **Allocation**: Total value input + pie chart with dollar amounts per position
- **Performance**: Win rate, avg win/loss, profit factor, total realized P&L
- **Cumulative P&L**: Chart of running total over time
- **Performance by Strategy**: Win rate and avg P&L per strategy
- **Market Indices Digest**: DOW, NASDAQ, Russell 2000, S&P 500 levels

### Historical

- **All Trades**: Full table with ticker, grade, sector, strategy, mode, P&L, hold days
- **Trend Insights**: Best grade by win rate, top sector by avg P&L, sector to review
- **Win Rate by Grade**: Bar chart (A, B, C)
- **Win Rate by Sector**: Bar chart for top sectors
- **Cumulative P&L Over Time**: Same chart as Portfolio

---

## Requirements

- **Python 3.10+** (backend)
- **Node.js 18+** (frontend)
- **npm** (frontend)

---

## Installation

### First-Time Setup

**Backend:**
```bash
cd SwingScanner_React/backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

**Frontend:**
```bash
cd SwingScanner_React/frontend
npm install
```

---

## Running the App

### Option 1: One Command (Recommended)

```bash
cd SwingScanner_React
chmod +x run.sh
./run.sh
```

Starts backend and frontend, and opens the browser at **http://localhost:5173**.

### Option 2: Two Terminals

**Terminal 1 – Backend:**
```bash
cd SwingScanner_React/backend
PYTHONPATH=. .venv/bin/python -m uvicorn main:app --reload
```
Backend runs at **http://localhost:8000**.

**Terminal 2 – Frontend:**
```bash
cd SwingScanner_React/frontend
npm run dev
```
Frontend runs at **http://localhost:5173**. Open this URL in your browser if it doesn't open automatically.

---

## Project Structure

```
SwingScanner_React/
├── backend/
│   ├── main.py              # FastAPI app
│   ├── routers/             # API endpoints (scan, market, journal, portfolio)
│   ├── services/            # Business logic (scanner, journal, market, yfinance)
│   ├── models/schemas.py    # Pydantic request/response models
│   ├── db/
│   │   ├── database.py      # SQLite setup
│   │   └── trades.db        # Journal data (created on first run)
│   ├── scanner/             # Scanner engine (strategies, filters, RS)
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/             # API client (scan, market, journal, portfolio)
│   │   ├── components/      # Scanner, Journal, Charts, Market, Portfolio, shared
│   │   ├── pages/           # ScannerPage, JournalPage, PortfolioPage, HistoricalPage
│   │   ├── hooks/           # useScanner, useJournal, useMarketMode, usePortfolioValue
│   │   └── types/           # TypeScript interfaces
│   └── package.json
├── run.sh                   # Start both backend and frontend
└── README.md
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Health check |
| POST | `/api/scan/run` | Run scanner |
| GET | `/api/scan/universe/{type}` | Get tickers for universe |
| GET | `/api/market/context` | Live market context |
| GET | `/api/market/suggest-mode` | Suggested mode + reason |
| GET | `/api/market/modes` | Full mode configs |
| GET | `/api/market/indices` | DOW, NASDAQ, Russell 2000, S&P 500 |
| GET | `/api/journal/trades` | Open + closed trades |
| POST | `/api/journal/trades` | Add trade |
| PATCH | `/api/journal/trades/{id}/close` | Close trade |
| DELETE | `/api/journal/trades/{id}` | Delete trade |
| GET/POST | `/api/journal/trades/{id}/notes` | Trade notes |
| POST | `/api/portfolio/position-size` | Compute position size |
| GET | `/api/portfolio/performance` | Performance stats (incl. by_grade, by_sector) |
| GET | `/api/portfolio/charts/{ticker}` | OHLC for charting (entry_date or days) |

---

## Data

- **trades.db** — SQLite database in `backend/db/`. Contains trades (with grade, sector, market_mode), notes, and app settings. Created on first run.

---

## Stop/Target Alerts (Optional)

A separate background script in `SwingScanner_Local/` can monitor open trades and send iMessage alerts when stop or target is hit (or when price is close). It reads from the same `trades.db` used by this app. See `SwingScanner_Local/README.md` for setup.

---

## Notes

- Market data comes from **yfinance** (Yahoo Finance). Not real-time.
- The scanner engine is the same logic as SwingScanner_Local; only the UI changed.
- CORS allows `http://localhost:5173`. For other origins, update `main.py`.
- Trades added from the Scanner include grade and sector (sector fetched from yfinance).
