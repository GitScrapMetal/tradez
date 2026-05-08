"""
Market context logic - delegates to scanner package.
"""
from typing import Any, Dict

from scanner import get_market_context as _get_market_context
from scanner import determine_trading_mode, get_mode_config, MODE_CONFIGS


def get_market_context() -> Dict[str, Any]:
    """Run get_market_context() live. Returns dict for API."""
    return _get_market_context()


def suggest_market_mode() -> Dict[str, str]:
    """Calls get_market_context() then suggests mode with human-readable reason."""
    ctx = _get_market_context()
    mode = ctx.get("mode", "NEUTRAL")
    spy_vs = ctx.get("spy_vs_50ma", 0)
    vix = ctx.get("vix", 20)
    reason = f"SPY {spy_vs:+.1f}% vs 50MA, VIX {vix:.1f}"
    mode_display = mode.capitalize() if mode else "Neutral"
    return {"suggested_mode": mode_display, "reason": reason}


def get_modes_config() -> Dict[str, Any]:
    """Return full MODE_CONFIGS for frontend."""
    return MODE_CONFIGS
