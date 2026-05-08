"""Failed breakout recovery strategy."""
from typing import Optional, Dict, Any

import pandas as pd

from .base import BaseStrategy


class FailedBreakoutStrategy(BaseStrategy):
    @property
    def name(self) -> str:
        return "Failed Breakout Recovery"

    def scan(
        self,
        df: pd.DataFrame,
        ticker: str,
        market_context: Dict[str, Any],
        mode_config: Dict[str, Any],
        professional_mode: bool = True,
    ) -> Optional[Dict[str, Any]]:
        if len(df) < 30:
            return None

        latest = df.iloc[-1]
        last_10 = df.tail(10)

        recent_high = last_10["High"].max()
        recent_high_idx = last_10["High"].idxmax()

        prior_slice = df.loc[:recent_high_idx]
        prior_20_high = (
            prior_slice.tail(21)["High"].iloc[:-1].max()
            if len(prior_slice) > 21
            else 0
        )
        was_breakout = recent_high > prior_20_high * 1.002

        if not was_breakout:
            return None

        pullback_slice = df.loc[recent_high_idx:]
        pullback_low = pullback_slice["Low"].min() if len(pullback_slice) > 0 else recent_high
        pullback_pct = (recent_high - pullback_low) / recent_high * 100

        if not (3 <= pullback_pct <= 20):
            return None

        recovery = (
            (latest["Close"] - pullback_low) / (recent_high - pullback_low)
            if recent_high > pullback_low
            else 0
        )
        if recovery < 0.2 or recovery > 0.95:
            return None

        if latest.get("RS_Rating", 100) < 60:
            return None
        if latest.get("Momentum_Score", 0) < 20:
            return None

        recent_vol = df["Volume"].tail(3).mean()
        if recent_vol < latest.get("Volume_20MA", recent_vol) * 0.8:
            return None

        entry = latest["Close"]
        stop = pullback_low * 0.97
        target = recent_high * 1.03
        risk_pct = (entry - stop) / entry * 100
        reward_pct = (target - entry) / entry * 100

        if 0.5 < risk_pct < 12 and reward_pct > 0:
            risk_reward = reward_pct / risk_pct
            if risk_reward >= 1.2:
                return {
                    "ticker": ticker,
                    "strategy": "Failed Breakout Recovery",
                    "entry": round(entry, 2),
                    "stop": round(stop, 2),
                    "target": round(target, 2),
                    "risk_pct": round(risk_pct, 1),
                    "reward_pct": round(reward_pct, 1),
                    "risk_reward": round(risk_reward, 1),
                    "rsi": round(latest["RSI"], 1),
                    "rs_rating": round(latest.get("RS_Rating", 100), 1),
                    "sector_rs": round(latest.get("Sector_RS", 100), 1),
                    "momentum_score": round(latest.get("Momentum_Score", 50), 1),
                    "pullback_depth": round(pullback_pct, 1),
                    "recovery_pct": round(recovery * 100, 1),
                    "setup_quality": (
                        "A"
                        if risk_reward >= 2 and latest.get("RS_Rating", 100) > 70
                        else "B"
                    ),
                    "trail_stop_suggestion": f"Move to breakeven at {round(recent_high * 0.98, 2)}",
                    "market_context": market_context["regime"],
                    "score": 0,
                    "_df": df,
                }
        return None
