"""Breakout strategy - new highs on volume."""
from typing import Optional, Dict, Any

import pandas as pd

from .base import BaseStrategy


class BreakoutStrategy(BaseStrategy):
    @property
    def name(self) -> str:
        return "Breakout"

    def scan(
        self,
        df: pd.DataFrame,
        ticker: str,
        market_context: Dict[str, Any],
        mode_config: Dict[str, Any],
        professional_mode: bool = True,
    ) -> Optional[Dict[str, Any]]:
        if len(df) < 20:
            return None

        latest = df.iloc[-1]
        last_20 = df.tail(20)

        if market_context["regime"] in ["STRONG_BEAR"] and market_context.get("risk_multiplier", 1) < 0.5:
            return None

        if latest.get("RS_Rating", 100) < 70:
            return None
        if latest.get("Sector_RS", 100) < 80:
            return None
        if latest.get("Base_Tightness", 100) > 20:
            return None

        resistance_level = latest["High_20"]
        breaking_out = latest["Close"] > resistance_level * 0.995
        new_high = latest["Close"] == last_20["Close"].max()

        if latest.get("Pct_From_High", 100) > 10:
            return None

        strong_momentum = latest["RSI"] > 55 and latest.get("Momentum_Score", 0) > 40
        volume_surge = latest["Volume"] > latest.get("Volume_20MA", latest["Volume"]) * 1.3
        liquid = latest["Volume"] > 200000
        price_ok = latest["Close"] > 10

        if (breaking_out or new_high) and strong_momentum and volume_surge and liquid and price_ok:
            entry = latest["Close"]
            if "ATR" in df.columns and not pd.isna(latest.get("ATR")):
                atr_stop = entry - (1.5 * latest["ATR"])
            else:
                atr_stop = entry * 0.94
            consolidation_low = last_20["Low"].min()
            stop = max(consolidation_low * 0.97, atr_stop, entry * 0.92)

            bt = latest.get("Base_Tightness", 10)
            if bt < 10:
                base_target_pct = 0.12
            elif bt < 15:
                base_target_pct = 0.10
            else:
                base_target_pct = 0.08
            target_pct = base_target_pct * market_context.get("risk_multiplier", 1.0)
            target = entry * (1 + target_pct)
            risk_pct = (entry - stop) / entry * 100
            reward_pct = target_pct * 100

            if 1 < risk_pct < 10:
                risk_reward = reward_pct / risk_pct
                vol_ratio = (
                    latest["Volume"] / latest.get("Volume_20MA", latest["Volume"])
                    if latest.get("Volume_20MA", 0) > 0
                    else 1
                )
                return {
                    "ticker": ticker,
                    "strategy": "Breakout",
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
                    "base_tightness": round(latest.get("Base_Tightness", 0), 1),
                    "float_turnover": round(latest.get("Float_Turnover", 0), 2),
                    "volume_surge": round(vol_ratio, 1),
                    "setup_quality": "A" if risk_reward >= 2 and vol_ratio > 1.5 else "B",
                    "trail_stop_suggestion": f"Trail at {round(1.5 * latest.get('ATR', entry * 0.03), 2)} ATR",
                    "market_context": market_context["regime"],
                    "score": 0,
                    "_df": df,
                }
        return None
