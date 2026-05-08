"""
Composite score and probability-informed confidence (Flaw 4 fix).
"""
import datetime
from typing import Dict, Any, List, Tuple


# Base win rates by strategy and regime (0-100)
BASE_WIN_RATES: Dict[str, Dict[str, float]] = {
    "pullback": {"BULL": 55, "NEUTRAL": 45, "BEAR": 30, "CHOPPY": 35},
    "breakout": {"BULL": 50, "NEUTRAL": 35, "BEAR": 20, "CHOPPY": 20},
    "reversal": {"BULL": 30, "NEUTRAL": 35, "BEAR": 40, "CHOPPY": 35},
    "failed_breakout": {"BULL": 45, "NEUTRAL": 50, "BEAR": 55, "CHOPPY": 50},
    "short_squeeze": {"BULL": 30, "NEUTRAL": 38, "BEAR": 48, "CHOPPY": 43},
    "rs_divergence": {"BULL": 28, "NEUTRAL": 42, "BEAR": 52, "CHOPPY": 46},
}


def _strategy_bucket(strategy: str) -> str:
    """Normalize strategy name to bucket key."""
    s = (strategy or "").lower()
    if "failed" in s:
        return "failed_breakout"
    if "squeeze" in s:
        return "short_squeeze"
    if "divergence" in s or "rs div" in s:
        return "rs_divergence"
    if "pullback" in s:
        return "pullback"
    if "breakout" in s:
        return "breakout"
    if "reversal" in s:
        return "reversal"
    return "pullback"


def _day_of_week_factor() -> float:
    """
    Returns a multiplier (0.92 - 1.05) based on day of week.
    Tuesday-Thursday are best for swing entry.
    Monday has gap risk, Friday has weekend hold risk.
    """
    day = datetime.date.today().weekday()  # 0=Mon, 4=Fri
    factors = {
        0: 0.95,  # Monday: gap risk from weekend
        1: 1.03,  # Tuesday: historically best entry day
        2: 1.05,  # Wednesday: strong mid-week
        3: 1.03,  # Thursday: good, but Friday approaching
        4: 0.92,  # Friday: weekend hold risk, selling pressure
    }
    return factors.get(day, 1.0)


def _safe_float(v: Any, default: float = 0.0) -> float:
    """Safely convert to float with NaN handling."""
    try:
        if v is None:
            return default
        f = float(v)
        if f != f:  # NaN
            return default
        return f
    except (TypeError, ValueError):
        return default


def composite_score(setup: Dict[str, Any], mode_config: Dict[str, Any]) -> float:
    """
    Mode-aware composite score (0.0 - 1.0).
    Uses rs_percentile (0-99) for RS component, not raw ratio.
    """
    rr = min(_safe_float(setup.get("risk_reward")), 5.0) / 5.0
    rs_pct = setup.get("rs_percentile", setup.get("rs_rating", 50))
    rs = max(0.0, min(float(rs_pct), 99.0)) / 99.0
    mom = max(0.0, min(_safe_float(setup.get("momentum_score")), 100.0)) / 100.0
    conf = max(0.0, min(_safe_float(setup.get("confidence_score", setup.get("confidence"))), 100.0)) / 100.0

    grade_map = {"A": 1.0, "B": 0.7, "C": 0.4}
    grade_raw = str(setup.get("ai_quality", setup.get("setup_quality", "B")) or "B")
    grade = grade_map.get(grade_raw[:1].upper(), 0.7)

    bucket = _strategy_bucket(setup.get("strategy", ""))
    strategy_weights = mode_config.get("strategy_weights", {})
    strategy_fit = strategy_weights.get(bucket, 0.8)
    strategy_fit_norm = min(max((strategy_fit - 0.4) / 0.9, 0.0), 1.0)

    intel = 0.5
    if setup.get("earnings_warning") or setup.get("gap_risk") == "extreme":
        intel -= 0.3
    elif setup.get("gap_risk") == "high":
        intel -= 0.15
    if _safe_float(setup.get("sector_etf_momentum")) > 0:
        intel += 0.2
    elif _safe_float(setup.get("sector_etf_momentum")) < -2:
        intel -= 0.1
    if _safe_float(setup.get("accumulation_score")) > 60:
        intel += 0.15
    elif _safe_float(setup.get("accumulation_score")) < 35:
        intel -= 0.1
    if setup.get("news_catalyst_positive"):
        intel += 0.1
    elif setup.get("news_catalyst_negative"):
        intel -= 0.1
    intel = max(0.0, min(1.0, intel))

    # Volume confirmation (strategy-dependent)
    vol_ratio = _safe_float(setup.get("volume_avg_ratio", setup.get("volume_surge", 1.0)), 1.0)
    bucket = _strategy_bucket(setup.get("strategy", ""))

    if bucket in ("pullback", "reversal"):
        # For pullbacks/reversals: low volume is GOOD (sellers exhausted)
        if vol_ratio < 0.7:
            vol_confirm = 1.0  # Ideal: quiet pullback
        elif vol_ratio < 1.0:
            vol_confirm = 0.7  # OK: slightly below average
        elif vol_ratio < 1.5:
            vol_confirm = 0.4  # Warning: volume not declining
        else:
            vol_confirm = 0.2  # Bad: heavy volume on pullback = distribution
    else:
        # For breakouts/failed breakouts: high volume is GOOD (conviction)
        if vol_ratio > 1.5:
            vol_confirm = 1.0  # Ideal: volume surge on breakout
        elif vol_ratio > 1.0:
            vol_confirm = 0.7  # OK: above average
        elif vol_ratio > 0.7:
            vol_confirm = 0.4  # Warning: weak volume breakout
        else:
            vol_confirm = 0.2  # Bad: no volume = likely false breakout

    score = (
        rr * 0.22
        + rs * 0.18
        + mom * 0.13
        + strategy_fit_norm * 0.13
        + grade * 0.10
        + intel * 0.09
        + vol_confirm * 0.10
        + conf * 0.05
    )
    score = score * _day_of_week_factor()
    return round(score, 4)


def compute_confidence(
    setup: Dict[str, Any],
    market_context: Dict[str, Any],
    sector_ranks: List[Any],
    sector_rank_map: Dict[str, int],
) -> Tuple[int, List[str]]:
    """
    Probability-informed confidence (0-100).
    Never output 0 or 100.
    """
    mode = market_context.get("mode", "NEUTRAL")
    vix = _safe_float(market_context.get("vix"), 20)
    bucket = _strategy_bucket(setup.get("strategy", ""))
    rates = BASE_WIN_RATES.get(bucket, BASE_WIN_RATES["pullback"])
    base_rate = rates.get(mode, rates.get("NEUTRAL", 40))

    alignment = 1.0
    reasons: List[str] = []

    sector = setup.get("sector", "")
    if sector == "_BROAD_MARKET":
        alignment *= 1.0  # Sector-neutral, no penalty or bonus
        reasons.append("Broad market ETF.")
    else:
        rank = sector_rank_map.get(sector, 99)
        n_sectors = len(sector_ranks) if sector_ranks else 11
        if rank <= 3:
            alignment *= 1.2
            reasons.append("Sector in top 3 ranked.")
        elif rank >= n_sectors - 2:
            alignment *= 0.6
            reasons.append("Sector in bottom 3.")
        else:
            reasons.append("Sector mid-ranked.")

    rs_pct = setup.get("rs_percentile", setup.get("rs_rating", 50))
    if rs_pct > 80:
        alignment *= 1.15
        reasons.append("RS percentile > 80.")
    elif rs_pct < 30:
        alignment *= 0.7
        reasons.append("RS percentile < 30.")

    vol_ratio = setup.get("volume_surge", setup.get("volume_avg_ratio", 1))
    if _safe_float(vol_ratio, 1.0) > 1.5:
        alignment *= 1.1
        reasons.append("Volume above average.")

    quality = 1.0
    grade = str(setup.get("setup_quality", setup.get("ai_quality", "B")))[:1].upper()
    if grade == "A":
        quality *= 1.2
        reasons.append("Grade A setup.")
    elif grade == "C":
        quality *= 0.8
        reasons.append("Grade C setup.")

    rr = _safe_float(setup.get("risk_reward"))
    if rr > 2.5:
        quality *= 1.1
    elif rr < 1.5:
        quality *= 0.85

    risk = 1.0
    if setup.get("earnings_warning") or setup.get("days_to_earnings", 99) is not None:
        days = setup.get("days_to_earnings")
        if days is not None and days <= 5:
            risk *= 0.5
            reasons.append("Earnings within 5 days.")
    if vix > 30:
        risk *= 0.7
        reasons.append("VIX > 30.")
    elif vix > 25:
        risk *= 0.85
    if setup.get("gap_risk") == "extreme":
        risk *= 0.6
        reasons.append("Extreme gap risk.")

    # VIX regime / entry_bias (Enhancement B1)
    entry_bias = market_context.get("entry_bias", "favorable")
    if entry_bias == "reversal_only" and bucket in ("pullback", "breakout"):
        risk *= 0.5
        reasons.append("VIX high — only reversals/failed breakouts favored.")
    elif entry_bias == "no_entry":
        risk *= 0.1
        reasons.append("VIX in panic territory — wait for stabilization.")

    # VIX direction (Enhancement B2)
    vix_direction = market_context.get("vix_direction", "stable")
    if vix_direction == "rising":
        risk *= 0.85
        reasons.append("VIX is rising — fear still building.")
    elif vix_direction == "falling":
        risk *= 1.10
        reasons.append("VIX is falling — favorable entry window.")

    # ATR risk multiple (Enhancement B3)
    atr_mult = _safe_float(setup.get("atr_risk_multiple"), 1.5)
    if atr_mult > 0:
        if atr_mult < 1.0:
            quality *= 0.7
            reasons.append("Stop too tight vs volatility — noise stop-out risk.")
        elif atr_mult > 3.0:
            quality *= 0.85
            reasons.append("Stop very wide — position size will be small.")

    # Setup age (Enhancement B4)
    setup_age = setup.get("setup_age_days", 1)
    if setup_age >= 3:
        quality *= 1.1
        reasons.append(f"Setup building {setup_age} days — confirmed pattern.")
    elif setup_age <= 1:
        quality *= 0.9
        reasons.append("Setup just appeared — needs confirmation.")

    # Gap risk score (Enhancement B5)
    gap_risk_score = setup.get("gap_risk_score", 25)
    if gap_risk_score >= 70:
        risk *= 0.6
        reasons.append(f"Extreme overnight gap risk ({gap_risk_score}/100).")
    elif gap_risk_score >= 50:
        risk *= 0.8
        reasons.append(f"Elevated gap risk ({gap_risk_score}/100).")

    raw = base_rate * alignment * quality * risk
    confidence = min(95, max(5, round(raw)))
    return confidence, reasons[:5]


def compute_position_size(
    entry: float,
    stop: float,
    account_size: float,
    risk_per_trade_pct: float,
    mode: str,
    vix_regime: str,
) -> Dict[str, Any]:
    """Position sizing (Enhancement B6)."""
    risk_per_share = entry - stop
    if risk_per_share <= 0:
        return {"shares": 0, "position_value": 0, "risk_dollars": 0}

    adjusted_risk_pct = risk_per_trade_pct
    if mode == "BEAR":
        adjusted_risk_pct *= 0.75
    elif mode == "CHOPPY":
        adjusted_risk_pct *= 0.85
    if vix_regime in ("FEAR", "PANIC"):
        adjusted_risk_pct *= 0.5
    elif vix_regime == "HIGH":
        adjusted_risk_pct *= 0.75

    max_risk_dollars = account_size * (adjusted_risk_pct / 100)
    shares = int(max_risk_dollars / risk_per_share)
    position_value = shares * entry
    max_position_pct = 15.0
    if position_value > account_size * (max_position_pct / 100):
        shares = int((account_size * max_position_pct / 100) / entry)
        position_value = shares * entry

    return {
        "shares": shares,
        "position_value": round(position_value, 2),
        "risk_dollars": round(shares * risk_per_share, 2),
        "risk_pct_actual": round((shares * risk_per_share) / account_size * 100, 2),
        "position_pct_of_account": round(position_value / account_size * 100, 1),
        "adjusted_risk_per_trade": round(adjusted_risk_pct, 2),
    }


def compute_chase_warning(
    entry: float,
    stop: float,
    target: float,
    min_rr: float,
) -> Dict[str, Any]:
    """Chase/slippage warning (Enhancement B7)."""
    risk = entry - stop
    if risk <= 0:
        return {"chase_tolerance_pct": 0, "rr_if_chased_1pct": 0, "chase_warning": False}
    current_rr = (target - entry) / risk
    chase_1pct_entry = entry * 1.01
    rr_if_chased = (target - chase_1pct_entry) / (chase_1pct_entry - stop)
    chase_tolerance = ((current_rr / min_rr) - 1) * 100 if min_rr > 0 else 0
    return {
        "chase_tolerance_pct": round(chase_tolerance, 1),
        "rr_if_chased_1pct": round(rr_if_chased, 2),
        "chase_warning": rr_if_chased < min_rr,
    }
