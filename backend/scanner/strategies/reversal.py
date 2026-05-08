"""Reversal strategy - oversold bounce at support."""
from typing import Optional, Dict, Any

import pandas as pd

from .base import BaseStrategy


class ReversalStrategy(BaseStrategy):
    @property
    def name(self) -> str:
        return "Reversal"

    def scan(
        self,
        df: pd.DataFrame,
        ticker: str,
        market_context: Dict[str, Any],
        mode_config: Dict[str, Any],
        professional_mode: bool = True,
    ) -> Optional[Dict[str, Any]]:
        if len(df) < 10:
            return None

        latest = df.iloc[-1]
        last_10 = df.tail(10)

        if latest.get("RS_Rating", 100) < 30:
            return None

        min_rsi_recent = last_10["RSI"].min()
        oversold_recovery = min_rsi_recent < 35 and latest["RSI"] > 35
        rsi_improving = (
            latest["RSI"] > last_10["RSI"].iloc[-3] if len(last_10) >= 3 else True
        )

        at_50ma_support = (
            abs(latest["Close"] - latest["SMA_50"]) / latest["Close"] < 0.05
            if "SMA_50" in df.columns and not pd.isna(latest.get("SMA_50"))
            else False
        )
        has_200ma = "SMA_200" in df.columns and not pd.isna(latest.get("SMA_200"))
        at_200ma_support = (
            has_200ma and abs(latest["Close"] - latest["SMA_200"]) / latest["Close"] < 0.05
        )
        key_low = df["Low"].tail(50).min() if len(df) >= 50 else df["Low"].min()
        at_key_support = abs(latest["Close"] - key_low) / latest["Close"] < 0.08
        major_support = at_50ma_support or at_200ma_support or at_key_support

        accumulation = False
        if "AD_Line" in df.columns and len(df) >= 5:
            accumulation = df["AD_Line"].iloc[-1] > df["AD_Line"].iloc[-5]

        volume_above_avg = (
            latest["Volume"] > latest.get("Volume_20MA", latest["Volume"]) * 0.8
        )
        liquid = latest["Volume"] > 50000
        price_ok = latest["Close"] > 5
        recent_stability = latest["Close"] > last_10["Low"].min() * 1.01

        if (
            oversold_recovery
            and rsi_improving
            and major_support
            and volume_above_avg
            and liquid
            and price_ok
            and recent_stability
        ):
            entry = latest["Close"]
            if "ATR" in df.columns and not pd.isna(latest.get("ATR")):
                atr_stop = entry - (2.5 * latest["ATR"])
            else:
                atr_stop = entry * 0.90

            support_level = min(
                [
                    x
                    for x in [
                        latest.get("SMA_50"),
                        latest.get("SMA_200"),
                        key_low,
                    ]
                    if x is not None and not pd.isna(x)
                ]
            )
            stop = max(support_level * 0.95, atr_stop, entry * 0.88)

            base_target_pct = 0.15 if accumulation else 0.12
            target_pct = base_target_pct * market_context.get("risk_multiplier", 1.0)
            target = entry * (1 + target_pct)
            risk_pct = (entry - stop) / entry * 100
            reward_pct = target_pct * 100

            if 2 < risk_pct < 15:
                risk_reward = reward_pct / risk_pct
                if risk_reward >= 1.0:
                    support_type = (
                        "MA50"
                        if at_50ma_support
                        else "MA200"
                        if at_200ma_support
                        else "Key Level"
                    )
                    return {
                        "ticker": ticker,
                        "strategy": "Reversal",
                        "entry": round(entry, 2),
                        "stop": round(stop, 2),
                        "target": round(target, 2),
                        "risk_pct": round(risk_pct, 1),
                        "reward_pct": round(reward_pct, 1),
                        "risk_reward": round(risk_reward, 1),
                        "rsi": round(latest["RSI"], 1),
                        "rsi_low": round(min_rsi_recent, 1),
                        "rs_rating": round(latest.get("RS_Rating", 100), 1),
                        "sector_rs": round(latest.get("Sector_RS", 100), 1),
                        "momentum_score": round(latest.get("Momentum_Score", 50), 1),
                        "float_turnover": round(latest.get("Float_Turnover", 0), 2),
                        "accumulation": accumulation,
                        "support_type": support_type,
                        "setup_quality": (
                            "A"
                            if risk_reward >= 2 and min_rsi_recent < 30
                            else "B"
                        ),
                        "trail_stop_suggestion": f"Move to breakeven quickly, trail at {round(2.0 * latest.get('ATR', entry * 0.05), 2)} ATR",
                        "market_context": market_context["regime"],
                        "score": 0,
                        "_df": df,
                    }
        return None
