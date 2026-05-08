"""
Market context and regime detection.
"""
import logging
from typing import Dict, Any

from .data import get_history
from .config import MODE_CONFIGS
from .models import MarketContext

logger = logging.getLogger(__name__)


def classify_vix_regime(vix: float, vix_5d_ago: float) -> Dict[str, Any]:
    """Classify VIX into actionable regimes (Enhancement B1/B2)."""
    vix_direction = (
        "rising" if vix > vix_5d_ago * 1.05
        else "falling" if vix < vix_5d_ago * 0.95
        else "stable"
    )

    if vix < 15:
        regime = "COMPLACENT"
        entry_bias = "neutral"
        stop_width = "normal"
    elif vix < 20:
        regime = "CALM"
        entry_bias = "favorable"
        stop_width = "normal"
    elif vix < 25:
        regime = "ELEVATED"
        entry_bias = "cautious"
        stop_width = "wide"
    elif vix < 30:
        regime = "HIGH"
        entry_bias = "defensive"
        stop_width = "wide"
    elif vix < 40:
        regime = "FEAR"
        entry_bias = "reversal_only"
        stop_width = "extra_wide"
    else:
        regime = "PANIC"
        entry_bias = "no_entry"
        stop_width = "extra_wide"

    mult_map = {"normal": 1.0, "wide": 1.25, "extra_wide": 1.5}
    return {
        "vix_regime": regime,
        "vix_direction": vix_direction,
        "entry_bias": entry_bias,
        "stop_width_multiplier": mult_map[stop_width],
    }


def get_market_context() -> Dict[str, Any]:
    """
    Determine overall market conditions from SPY, QQQ, VIX.
    Returns dict compatible with app.py and MarketContext.
    """
    try:
        spy_df = get_history("SPY", "6mo")
        qqq_df = get_history("QQQ", "6mo")
        vix_df = get_history("^VIX", "1mo")

        if spy_df.empty or vix_df.empty:
            raise ValueError("Failed to fetch market data")

        spy_price = float(spy_df["Close"].iloc[-1])
        spy_sma20 = float(spy_df["Close"].rolling(20).mean().iloc[-1])
        spy_sma50 = float(spy_df["Close"].rolling(50).mean().iloc[-1])
        spy_sma200 = (
            float(spy_df["Close"].rolling(200).mean().iloc[-1])
            if len(spy_df) > 200
            else spy_sma50
        )

        current_vix = float(vix_df["Close"].iloc[-1])
        vix_5d_ago = (
            float(vix_df["Close"].iloc[-6]) if len(vix_df) >= 6
            else current_vix
        )
        vix_regime_info = classify_vix_regime(current_vix, vix_5d_ago)

        spy_20d_high = spy_df["High"].tail(20).max()
        spy_20d_low = spy_df["Low"].tail(20).min()
        breadth_ratio = (
            (spy_price - spy_20d_low) / (spy_20d_high - spy_20d_low)
            if spy_20d_high > spy_20d_low
            else 0.5
        )

        regime = "NEUTRAL"
        risk_multiplier = 1.0
        confidence = "MEDIUM"

        if spy_price > spy_sma20 > spy_sma50:
            if spy_price > spy_sma200 and current_vix < 20:
                regime = "STRONG_BULL"
                risk_multiplier = 1.5
                confidence = "HIGH"
            else:
                regime = "BULL"
                risk_multiplier = 1.2
                confidence = "HIGH"
        elif spy_price < spy_sma20 < spy_sma50:
            if current_vix > 30:
                regime = "STRONG_BEAR"
                risk_multiplier = 0.5
                confidence = "HIGH"
            else:
                regime = "BEAR"
                risk_multiplier = 0.7
                confidence = "MEDIUM"
        elif 20 < current_vix < 30:
            regime = "CHOPPY"
            risk_multiplier = 0.8
            confidence = "LOW"

        trend_strength = abs(spy_price - spy_sma50) / spy_sma50 * 100
        spy_vs_20ma = (spy_price - spy_sma20) / spy_sma20 * 100
        spy_vs_50ma = (spy_price - spy_sma50) / spy_sma50 * 100

        mode = determine_trading_mode({
            "regime": regime,
            "vix": current_vix,
            "spy_vs_50ma": spy_vs_50ma,
            "risk_multiplier": risk_multiplier,
        })

        return {
            "regime": regime,
            "mode": mode,  # BULL, BEAR, NEUTRAL, CHOPPY
            "risk_multiplier": risk_multiplier,
            "confidence": confidence,
            "spy_price": round(spy_price, 2),
            "spy_vs_20ma": round(spy_vs_20ma, 2),
            "spy_vs_50ma": round(spy_vs_50ma, 2),
            "vix": round(current_vix, 2),
            "vix_5d_ago": round(vix_5d_ago, 2),
            "vix_regime": vix_regime_info["vix_regime"],
            "vix_direction": vix_regime_info["vix_direction"],
            "entry_bias": vix_regime_info["entry_bias"],
            "stop_width_multiplier": vix_regime_info["stop_width_multiplier"],
            "trend_strength": round(trend_strength, 2),
            "breadth": round(breadth_ratio, 2),
            "tradeable": True,
            "data_date": spy_df.index[-1].strftime("%Y-%m-%d"),
            "data_timestamp": spy_df.index[-1],
        }
    except Exception as e:
        logger.warning("Market context analysis failed: %s", e)
        return {
            "regime": "UNKNOWN",
            "mode": "NEUTRAL",
            "risk_multiplier": 1.0,
            "confidence": "LOW",
            "spy_price": 0.0,
            "spy_vs_20ma": 0.0,
            "spy_vs_50ma": 0.0,
            "vix": 20.0,
            "vix_5d_ago": 20.0,
            "vix_regime": "CALM",
            "vix_direction": "stable",
            "entry_bias": "favorable",
            "stop_width_multiplier": 1.0,
            "trend_strength": 0.0,
            "breadth": 0.5,
            "tradeable": True,
            "data_date": "",
            "error": str(e),
        }


def determine_trading_mode(market_context: Dict[str, Any]) -> str:
    """Map market_context to a trading mode (BULL, BEAR, NEUTRAL, CHOPPY)."""
    regime = market_context.get("regime", "UNKNOWN")
    vix = market_context.get("vix", 20)
    spy_vs_50 = market_context.get("spy_vs_50ma", 0)

    if "STRONG_BULL" in regime or ("BULL" in regime and vix < 22):
        return "BULL"
    if "STRONG_BEAR" in regime or ("BEAR" in regime and vix > 28):
        return "BEAR"
    if "CHOPPY" in regime or (15 < vix < 30 and abs(spy_vs_50) < 2):
        return "CHOPPY"
    return "NEUTRAL"


def get_mode_config(market_context: Dict[str, Any]) -> Dict[str, Any]:
    """Return full mode config for the current market context."""
    mode = market_context.get("mode") or determine_trading_mode(market_context)
    config = dict(MODE_CONFIGS.get(mode, MODE_CONFIGS["NEUTRAL"]))
    config["mode"] = mode
    config["risk_multiplier"] = market_context.get("risk_multiplier", 1.0)
    return config
