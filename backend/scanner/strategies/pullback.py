"""Pullback strategy - buy dips to 20 EMA / 50 MA."""
from typing import Optional, Dict, Any

import pandas as pd

from .base import BaseStrategy


class PullbackStrategy(BaseStrategy):
    @property
    def name(self) -> str:
        return "Pullback"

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

        if market_context["regime"] in ["STRONG_BEAR"] and market_context.get("risk_multiplier", 1) < 0.4:
            return None

        if professional_mode:
            if latest.get("RS_Rating", 100) < 65:
                return None
            if latest.get("Sector_RS", 100) < 75:
                return None
        else:
            if latest.get("RS_Rating", 100) < 50:
                return None

        if latest.get("Momentum_Score", 0) < 25:
            return None
        if latest.get("Base_Tightness", 100) > 25:
            return None

        has_50ma = not pd.isna(latest.get("SMA_50"))
        if has_50ma:
            uptrend = latest["Close"] > latest["SMA_50"] * 0.97
        else:
            uptrend = df["Close"].iloc[-1] > df["Close"].iloc[-10]

        base_tolerance_20ema = 0.06 if professional_mode else 0.10
        base_tolerance_50ma = 0.08 if professional_mode else 0.12
        risk_mult = market_context.get("risk_multiplier", 1.0)
        tolerance_20ema = base_tolerance_20ema * (1 + (1 - risk_mult) * 0.5)
        tolerance_50ma = base_tolerance_50ma * (1 + (1 - risk_mult) * 0.5)

        near_20ema = abs(latest["Close"] - latest["EMA_20"]) / latest["Close"] < tolerance_20ema
        near_50ma = (
            abs(latest["Close"] - latest["SMA_50"]) / latest["Close"] < tolerance_50ma
            if has_50ma
            else False
        )
        pullback_from_high = (
            0.02
            < (latest["High_20"] - latest["Close"]) / latest["High_20"]
            < 0.20
        )
        at_support = near_20ema or near_50ma or pullback_from_high

        if market_context["regime"] in ["STRONG_BULL", "BULL"]:
            rsi_range = (40, 70) if professional_mode else (35, 75)
        else:
            rsi_range = (35, 65) if professional_mode else (30, 70)
        rsi_healthy = rsi_range[0] <= latest["RSI"] <= rsi_range[1]

        min_volume = 100000 if professional_mode else 50000
        liquid = latest["Volume"] > min_volume
        avg_volume = latest.get("Volume_20MA", latest["Volume"])
        volume_threshold = 0.5 if professional_mode else 0.3
        volume_ok = latest["Volume"] > avg_volume * volume_threshold if avg_volume > 0 else True
        price_ok = latest["Close"] > 5

        if uptrend and at_support and rsi_healthy and liquid and volume_ok and price_ok:
            entry = latest["Close"]
            if "ATR" in df.columns and not pd.isna(latest.get("ATR")):
                atr_stop = entry - (2.0 * latest["ATR"])
            else:
                atr_stop = entry * 0.94
            ema_support = latest["EMA_20"] * 0.97
            ma_support = latest["SMA_50"] * 0.96 if has_50ma else ema_support
            swing_low = df["Low"].tail(10).min() * 0.99
            stop = max(ema_support, ma_support, swing_low, atr_stop, entry * 0.92)

            base_target_pct = 0.08 if latest.get("Momentum_Score", 0) < 60 else 0.10
            target_pct = base_target_pct * market_context.get("risk_multiplier", 1.0)
            target = entry * (1 + target_pct)
            risk_pct = (entry - stop) / entry * 100
            reward_pct = target_pct * 100

            if 0.5 < risk_pct < 10:
                risk_reward = reward_pct / risk_pct
                return {
                    "ticker": ticker,
                    "strategy": "Pullback",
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
                    "volume_avg_ratio": round(
                        latest["Volume"] / avg_volume if avg_volume > 0 else 1, 1
                    ),
                    "trend_strength": (
                        "Strong"
                        if "SMA_200" in df.columns and not pd.isna(latest.get("SMA_200")) and latest["Close"] > latest["SMA_200"]
                        else "Good"
                    ),
                    "setup_quality": (
                        "A"
                        if risk_reward >= 2 and latest.get("Sector_RS", 100) > 100
                        else "B"
                    ),
                    "trail_stop_suggestion": f"Trail at {round(1.5 * latest.get('ATR', entry * 0.04), 2)} ATR",
                    "market_context": market_context["regime"],
                    "score": 0,
                    "_df": df,
                }
        return None
