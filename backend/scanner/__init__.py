"""
Swing Trading Scanner Engine - Public API.
"""
import logging
from typing import List, Dict, Any, Optional

import pandas as pd

from .models import ScanResult, ScanConfig, MarketContext, SectorRank
from .config import PROFESSIONAL_TICKERS, SECTOR_ETFS, MODE_CONFIGS
from .market import get_market_context, determine_trading_mode, get_mode_config
from .data import (
    get_history,
    fetch_professional_data,
    get_validated_universe,
    refresh_universe,
    rank_by_momentum,
    get_ticker_sector,
    apply_ticker_renames,
)
from .sectors import rank_sectors, filter_universe_by_sector, get_hedge_suggestion
from .relative_strength import compute_universe_rs
from .intel import (
    get_earnings_intel,
    get_sector_momentum,
    compute_accumulation_score,
    compute_gap_risk_score,
)
from .scoring import (
    composite_score,
    compute_confidence,
    compute_position_size,
    compute_chase_warning,
)
from .filters import (
    apply_correlation_filter,
    apply_sector_concentration_filter,
    apply_earnings_proximity_flag,
)
from .strategies import get_strategy, STRATEGY_MAP

logger = logging.getLogger(__name__)


def _apply_sector_diversification_bonus(results: List[Dict[str, Any]]) -> None:
    """
    Boost scores for setups in underrepresented sectors when one sector dominates.
    Modifies results in-place.
    """
    if len(results) < 5:
        return

    # Count setups per sector
    sector_counts: Dict[str, int] = {}
    for r in results:
        sector = r.get("sector", "Unknown")
        sector_counts[sector] = sector_counts.get(sector, 0) + 1

    total = len(results)
    dominant_threshold = 0.40  # If any sector has >40% of results

    # Find if there's a dominant sector
    dominant_sector = None
    for sector, count in sector_counts.items():
        if count / total > dominant_threshold:
            dominant_sector = sector
            break

    if dominant_sector is None:
        return  # No concentration issue

    # Boost non-dominant sector setups by up to 10%
    for r in results:
        if r.get("sector") != dominant_sector:
            current_score = r.get("composite_score", 0)
            bonus = current_score * 0.08  # 8% boost for diversification
            r["composite_score"] = round(current_score + bonus, 4)
            r["score"] = r["composite_score"]
            # Add a note to confidence reasons
            reasons = r.get("confidence_reasons", [])
            reasons.append(f"Diversification bonus — {dominant_sector} dominates scan.")
            r["confidence_reasons"] = reasons[:6]


STRATEGY_NAMES = {
    "Pullback": "Pullback",
    "Breakout": "Breakout",
    "Reversal": "Reversal",
    "FailedBreakout": "Failed Breakout Recovery",
    "Failed Breakout Recovery": "Failed Breakout Recovery",
    "ShortSqueeze": "Short Squeeze",
    "Short Squeeze": "Short Squeeze",
    "RSDivergence": "RS Divergence",
    "RS Divergence": "RS Divergence",
}


def run_scan(config: ScanConfig) -> List[Dict[str, Any]]:
    """
    Run full scan with sector filtering, RS percentile, correlation dedup,
    and probability-informed confidence.
    Returns list of setup dicts (compatible with app.py UI).
    """
    market_context = get_market_context()
    mode = config.mode_override or market_context.get("mode", "NEUTRAL")
    market_context["mode"] = mode
    mode_config = get_mode_config(market_context)

    strategy_names = [
        STRATEGY_NAMES.get(s, s) for s in config.strategies
    ]
    strategy_set = set(strategy_names)

    sector_ranks = rank_sectors(mode)
    sector_rank_map = {r.name: r.rank for r in sector_ranks}

    if config.universe:
        universe = apply_ticker_renames(config.universe)
        custom_tickers = list(config.custom_tickers or [])
    else:
        validated = get_validated_universe()
        universe = apply_ticker_renames(rank_by_momentum(validated, top_n=50))
        custom_tickers = list(config.custom_tickers or [])

    # Pre-compute RS for full universe so sector filter can use RS>90 exception
    rs_map = compute_universe_rs(
        universe,
        benchmark_ticker="SPY",
        mode=mode,
        get_df_fn=None,
    )
    rs_percentiles = {t: pct for t, (pct, _) in rs_map.items()}

    universe = filter_universe_by_sector(
        universe,
        sector_ranks,
        mode,
        rs_percentiles=rs_percentiles,
        custom_tickers=custom_tickers,
    )

    data_cache: Dict[str, Any] = {}
    for ticker in universe:
        try:
            df = fetch_professional_data(ticker, market_context, rs_percentile=None)
            if df.empty or len(df) < 20:
                continue
            data_cache[ticker] = df
        except Exception as e:
            logger.debug("Fetch failed for %s: %s", ticker, e)

    rs_map = compute_universe_rs(
        list(data_cache.keys()),
        benchmark_ticker="SPY",
        mode=mode,
        get_df_fn=lambda t: data_cache.get(t),
    )

    for ticker, (pct, raw) in rs_map.items():
        if ticker in data_cache:
            data_cache[ticker]["RS_Rating"] = pct

    results: List[Dict[str, Any]] = []
    mode_defaults = mode_config.get("filter_defaults", {})
    min_rr = config.min_risk_reward
    max_risk = config.max_risk_pct
    grade_filter = set(config.grade_filter)

    for ticker, df in data_cache.items():
        rs_pct = rs_map.get(ticker, (50, 1.0))[0]
        if rs_pct < config.min_rs_percentile:
            continue

        try:
            sector = get_ticker_sector(ticker)
        except Exception:
            sector = "Unknown"

        for strat_name in strategy_set:
            cls = STRATEGY_MAP.get(strat_name) or STRATEGY_MAP.get(
                "Failed Breakout Recovery" if "Failed" in strat_name else strat_name
            )
            if cls is None:
                continue
            strat = cls()
            setup = strat.scan(
                df,
                ticker,
                market_context,
                mode_config,
                config.professional_mode,
            )
            if setup is None:
                continue
            if setup.get("risk_reward", 0) < min_rr:
                continue
            if setup.get("risk_pct", 0) > max_risk:
                continue
            if setup.get("setup_quality", "B") not in grade_filter:
                continue

            avg_vol = df["Volume"].tail(20).mean() * df["Close"].iloc[-1]
            if avg_vol < config.min_dollar_volume:
                continue

            try:
                ei = get_earnings_intel(ticker)
                setup["days_to_earnings"] = ei.get("days_to_earnings")
                setup["iv_proxy"] = ei.get("iv_proxy")
                setup["gap_risk"] = ei.get("gap_risk", "low")
            except Exception:
                pass
            try:
                gr = compute_gap_risk_score(df, ticker, sector)
                setup["gap_risk_score"] = gr.get("gap_risk_score", 25)
                setup["gap_risk_label"] = gr.get("gap_risk_label", "low")
                setup["avg_gap_pct"] = gr.get("avg_gap_pct", 0)
                setup["max_recent_gap_pct"] = gr.get("max_recent_gap_pct", 0)
            except Exception:
                setup["gap_risk_score"] = 25
                setup["gap_risk_label"] = "low"
            try:
                sm = get_sector_momentum(ticker)
                setup["sector_etf_momentum"] = sm.get("sector_etf_momentum", 0)
                setup["sector_trend"] = sm.get("sector_trend", "unknown")
                setup["sector_etf"] = sm.get("sector_etf", "SPY")
            except Exception:
                pass
            try:
                setup["accumulation_score"] = compute_accumulation_score(df)
            except Exception:
                setup["accumulation_score"] = 50

            # ATR validation (Enhancement B3)
            entry = setup.get("entry", 0)
            stop = setup.get("stop", 0)
            atr = float(df["ATR"].iloc[-1]) if "ATR" in df.columns and not pd.isna(df["ATR"].iloc[-1]) else entry * 0.02
            stop_width = market_context.get("stop_width_multiplier", 1.0)
            min_stop_dist = atr * 1.0 * stop_width
            if entry > stop and (entry - stop) < min_stop_dist:
                stop = entry - min_stop_dist
                setup["stop"] = round(stop, 2)
                setup["risk_pct"] = round((entry - stop) / entry * 100, 1)
                setup["risk_reward"] = round(
                    (setup.get("target", entry) - entry) / (entry - stop), 1
                )
            setup["atr_risk_multiple"] = round((entry - stop) / atr, 2) if atr > 0 else 1.5

            # Setup age (Enhancement B4) - heuristic: days since low in last 20
            try:
                low_idx = df["Low"].tail(20).idxmin()
                setup["setup_age_days"] = max(1, len(df.loc[low_idx:]))
            except Exception:
                setup["setup_age_days"] = 1

            setup["rs_percentile"] = rs_pct
            setup["rs_raw"] = rs_map.get(ticker, (0, 1.0))[1]
            setup["sector"] = sector
            setup["sector_rank"] = sector_rank_map.get(sector, 99)
            setup["mode"] = mode
            setup["market_context"] = market_context.get("regime", "UNKNOWN")

            conf, reasons = compute_confidence(
                setup, market_context, sector_ranks, sector_rank_map
            )
            setup["confidence_score"] = conf
            setup["confidence_reasons"] = reasons
            setup["confidence"] = conf

            setup["composite_score"] = composite_score(setup, mode_config)
            setup["score"] = setup["composite_score"]

            if mode == "BEAR" and setup["sector_rank"] >= len(sector_ranks) - 3:
                setup["avoid_flag"] = True
                setup["avoid_reason"] = (
                    "Long setup in weak sector during bear market. "
                    "Consider waiting or look for inverse ETF alternatives."
                )
                setup["hedge_suggestion"] = get_hedge_suggestion(sector)

            setup["earnings_warning"] = (
                setup.get("days_to_earnings") is not None
                and 0 <= setup["days_to_earnings"] <= config.warn_earnings_days
            )

            # VIX context (Enhancement B1/B2)
            setup["vix_regime"] = market_context.get("vix_regime", "")
            setup["vix_direction"] = market_context.get("vix_direction", "")

            # Chase warning (Enhancement B7)
            cw = compute_chase_warning(
                setup["entry"], setup["stop"], setup["target"], min_rr
            )
            setup["chase_tolerance_pct"] = cw["chase_tolerance_pct"]
            setup["rr_if_chased_1pct"] = cw["rr_if_chased_1pct"]
            setup["chase_warning"] = cw["chase_warning"]
            if cw["chase_warning"]:
                reasons = setup.get("confidence_reasons", [])
                reasons.append(
                    f"Tight R/R — chasing 1% kills edge (R/R drops to {cw['rr_if_chased_1pct']})"
                )
                setup["confidence_reasons"] = reasons[:6]
                setup["confidence"] = max(5, int(setup["confidence"] * 0.9))
                setup["confidence_score"] = setup["confidence"]

            # Position sizing (Enhancement B6)
            if config.account_size and config.account_size > 0:
                sizing = compute_position_size(
                    setup["entry"],
                    setup["stop"],
                    config.account_size,
                    mode_config.get("sizing_guidance", {}).get("risk_per_trade_pct", 2.0),
                    mode,
                    market_context.get("vix_regime", "CALM"),
                )
                setup["suggested_shares"] = sizing.get("shares")
                setup["position_value"] = sizing.get("position_value")
                setup["risk_dollars"] = sizing.get("risk_dollars")
                setup["position_pct_of_account"] = sizing.get("position_pct_of_account")

            results.append(setup)

    # Sector diversification bonus
    _apply_sector_diversification_bonus(results)

    results = apply_earnings_proximity_flag(results, config.warn_earnings_days)
    results = apply_correlation_filter(results)
    results = apply_sector_concentration_filter(
        results, sector_focused=bool(config.universe)
    )
    results.sort(key=lambda x: x.get("composite_score", 0), reverse=True)
    return results[: config.max_results]


__all__ = [
    "run_scan",
    "get_market_context",
    "ScanConfig",
    "ScanResult",
    "MarketContext",
    "SectorRank",
    "PROFESSIONAL_TICKERS",
    "SECTOR_ETFS",
    "MODE_CONFIGS",
    "determine_trading_mode",
    "get_mode_config",
    "get_validated_universe",
    "refresh_universe",
    "get_history",
]
