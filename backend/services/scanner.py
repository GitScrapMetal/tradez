"""
Scanner logic - delegates to scanner package. Maps API params to ScanConfig.
"""
import time
from typing import Any, Dict, List, Optional

from scanner import run_scan, get_market_context, ScanConfig
from scanner.config import PROFESSIONAL_TICKERS
from scanner.data import rank_by_momentum

# Universe presets
TECH_TICKERS = [
    t for t in PROFESSIONAL_TICKERS
    if t in [
        "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA",
        "AVGO", "ORCL", "CRM", "ADBE", "CSCO", "AMD", "INTC", "QCOM",
        "NOW", "INTU", "PANW", "MU", "AMAT", "LRCX", "SNPS", "CDNS",
        "SHOP", "SQ", "ROKU", "SNAP", "UBER", "COIN", "PLTR", "NET",
        "DDOG", "SNOW", "MDB", "OKTA", "ZM", "CRWD", "ZS", "WDAY",
    ]
]

# Defensive / safe-haven universe — works well in bear/choppy markets
DEFENSIVE_TICKERS = [
    # Utilities
    "NEE", "SO", "DUK", "AEP", "EXC", "SRE", "D", "PCG", "ED", "XEL", "XLU",
    # Consumer Staples
    "WMT", "PG", "KO", "PEP", "COST", "MCD", "TGT", "LOW", "ROST", "TJX",
    "DG", "DLTR", "ORLY", "AZO", "CVS", "XLP",
    # Healthcare
    "UNH", "JNJ", "LLY", "PFE", "ABBV", "MRK", "TMO", "ABT", "DHR", "BMY",
    "AMGN", "GILD", "ISRG", "SYK", "BSX", "VRTX", "REGN", "ELV", "CI", "XLV",
    # Gold & precious metals
    "GLD", "GDX", "GDXJ", "IAU", "SLV", "RGLD", "WPM", "AEM", "KGC", "AG", "PAAS",
    # Energy (defensive in inflationary bear markets)
    "XOM", "CVX", "COP", "EOG", "DVN", "MRO", "FANG", "XLE",
]

# International ETF universe — non-US markets often outperform in US-led selloffs
INTERNATIONAL_TICKERS = [
    "EFA", "EWJ", "EWG", "EWU", "EWC", "EWA", "FXI", "EEM", "INDA", "EWT", "EWZ",
    # Global commodity / energy exposure through country ETFs
    "GLD", "GDX", "SLV", "XLE", "XLB",
]

# Bear market leaders: high-RS names + defensives + international
BEAR_LEADER_TICKERS = list(dict.fromkeys(DEFENSIVE_TICKERS + INTERNATIONAL_TICKERS + [
    # Quality mega-caps that tend to lead in recoveries
    "AAPL", "MSFT", "GOOGL", "BRK-B", "V", "MA", "UNH", "JNJ",
    # Dividend growth stocks
    "HD", "LOW", "JPM", "AXP", "CB", "PGR",
]))

UNIVERSE_MAP = {
    "top_momentum": None,
    "full": PROFESSIONAL_TICKERS,
    "mega_cap": PROFESSIONAL_TICKERS[:30],
    "tech": TECH_TICKERS,
    "defensive": DEFENSIVE_TICKERS,
    "international": INTERNATIONAL_TICKERS,
    "bear_leaders": BEAR_LEADER_TICKERS,
    "custom": None,
}


def get_universe_tickers(universe_type: str, custom_tickers: Optional[List[str]] = None) -> List[str]:
    """Resolve universe type to ticker list."""
    if universe_type == "custom" and custom_tickers:
        return [t.strip().upper() for t in custom_tickers if t and t.strip()]
    preset = UNIVERSE_MAP.get(universe_type)
    if preset is not None:
        return list(preset)
    if universe_type == "top_momentum":
        return rank_by_momentum(PROFESSIONAL_TICKERS, top_n=50)
    return list(PROFESSIONAL_TICKERS)


def run_scan_service(
    universe: str = "top_momentum",
    custom_tickers: Optional[List[str]] = None,
    strategies: Optional[Dict[str, bool]] = None,
    filters: Optional[Dict[str, Any]] = None,
    market_mode: Optional[str] = None,
    use_market_context: bool = True,
    account_size: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Run full scan. Ported from app.py scan flow.
    Returns setups, top_picks, scan_stats, market_context.
    """
    strategies = strategies or {
        "pullback": True,
        "breakout": True,
        "reversal": False,
        "failed_breakout": True,
    }
    filters = filters or {}
    strat_list = [k for k, v in strategies.items() if v]
    if not strat_list:
        strat_list = ["Pullback", "Breakout", "FailedBreakout"]
    else:
        strat_map = {
            "pullback": "Pullback",
            "breakout": "Breakout",
            "reversal": "Reversal",
            "failed_breakout": "FailedBreakout",
            "short_squeeze": "ShortSqueeze",
            "rs_divergence": "RSDivergence",
        }
        strat_list = [strat_map.get(s, s) for s in strat_list]

    universe_tickers = get_universe_tickers(universe, custom_tickers)
    if universe == "custom" and custom_tickers:
        config_universe = None
        config_custom = universe_tickers
    elif universe == "top_momentum":
        config_universe = None
        config_custom = None
    else:
        config_universe = universe_tickers
        config_custom = None

    market_ctx = get_market_context()
    mode = market_mode or market_ctx.get("mode", "NEUTRAL")

    config = ScanConfig(
        strategies=strat_list,
        universe=config_universe,
        mode_override=mode,
        custom_tickers=config_custom,
        account_size=account_size,
        min_risk_reward=float(filters.get("min_risk_reward", 1.5)),
        min_rs_percentile=int(filters.get("min_rs_rating", 50)),
        max_risk_pct=float(filters.get("max_risk_per_trade", 8.0)),
        grade_filter=list(filters.get("grades", ["A", "B"])),
        professional_mode=bool(filters.get("strict_mode", False)),
        warn_earnings_days=int(filters.get("warn_earnings_days", 7)),
        min_dollar_volume=float(filters.get("min_dollar_volume", 20_000_000)),
        max_results=int(filters.get("max_results", 15)),
        max_base_tightness=float(filters.get("max_base_tightness", 25.0)),
        min_float_turnover=float(filters.get("min_float_turnover", 0.1)),
    )

    t0 = time.time()
    setups = run_scan(config)
    elapsed = time.time() - t0

    # Build API response shape
    slim = []
    for s in setups:
        slim.append({
            "ticker": s.get("ticker", ""),
            "strategy": s.get("strategy", ""),
            "grade": s.get("setup_quality", s.get("ai_quality", "B")),
            "composite_score": round(float(s.get("composite_score", 0)), 3),
            "entry": round(float(s.get("entry", 0)), 2),
            "stop": round(float(s.get("stop", 0)), 2),
            "target": round(float(s.get("target", 0)), 2),
            "risk_reward": round(float(s.get("risk_reward", 0)), 1),
            "risk_pct": round(float(s.get("risk_pct", 0)), 1),
            "rs_rating": int(s.get("rs_percentile", s.get("rs_rating", 50))),
            "momentum_score": round(float(s.get("momentum_score", 0)), 0),
            "base_tightness": round(float(s.get("base_tightness", 0)), 1),
            "float_turnover": round(float(s.get("float_turnover", 0)), 1),
            "est_hold_days": int(s.get("est_hold_days", 7)),
            "rationale": "; ".join(s.get("confidence_reasons", [])[:3]) or "Strong setup.",
        })

    # Personal calibration (if sufficient trade history exists)
    try:
        from services.journal import db_load_all_trades

        all_trades = db_load_all_trades()
        closed = all_trades.get("closed_trades", [])
        if len(closed) >= 10:
            strat_stats: Dict[str, Dict[str, Any]] = {}
            for t in closed:
                strat = (t.get("strategy") or "").strip()
                if strat:
                    strat_stats.setdefault(strat, {"wins": 0, "total": 0})
                    strat_stats[strat]["total"] += 1
                    if (t.get("pnl_dollar") or 0) > 0:
                        strat_stats[strat]["wins"] += 1

            for s in slim:
                strat_key = (s.get("strategy") or "").strip()
                stats = strat_stats.get(strat_key)
                if stats and stats["total"] >= 5:
                    wr = stats["wins"] / stats["total"]
                    mult = max(0.7, min(1.3, 0.6 + wr))
                    s["composite_score"] = round(s["composite_score"] * mult, 3)
                    if mult > 1.05:
                        s["rationale"] = (
                            s.get("rationale", "") + f" Your {strat_key} win rate: {round(wr * 100)}%."
                        )
    except Exception:
        pass  # Graceful fallback — don't break scan if journal fails

    slim.sort(key=lambda x: x["composite_score"], reverse=True)
    top_picks = slim[:3]
    scan_stats = {
        "scanned": len(universe_tickers),
        "found": len(setups),
        "elapsed_seconds": round(elapsed, 1),
    }
    mc = {
        "regime": market_ctx.get("regime", "UNKNOWN"),
        "spy_vs_50ma": round(float(market_ctx.get("spy_vs_50ma", 0)), 1),
        "vix": round(float(market_ctx.get("vix", 20)), 1),
        "breadth": round(float(market_ctx.get("breadth", 0.5)), 2),
        "risk_multiplier": round(float(market_ctx.get("risk_multiplier", 1.0)), 1),
    }
    return {
        "setups": slim,
        "top_picks": top_picks,
        "scan_stats": scan_stats,
        "market_context": mc,
    }
