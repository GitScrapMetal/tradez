"""
RS Divergence (Bear Market Leader) strategy.

Identifies stocks that are genuinely outperforming the market during a
downturn — trading above both the 20 EMA and 50 SMA while the overall
market is in a BEAR or CHOPPY regime. These relative-strength leaders
often lead the next bull phase.

Entry criteria:
  • Regime is BEAR, STRONG_BEAR, CHOPPY, or NEUTRAL (activated in weak markets)
  • RS Rating >= 65 (top 35% vs benchmark)
  • Price above 20 EMA AND above 50 SMA
  • Price within 5% above the 20 EMA (pullback entry, not extended)
  • Volume contracting (ratio < 1.4x avg) — healthy consolidation, not distribution
  • RSI in 38–68 range (not overbought or collapsing)

Stop: max(20 EMA * 0.97, 50 SMA * 0.97, entry - 2 ATR)
Target: entry * (1 + 8% × risk_multiplier), min 6%, max 12%
Grade A: R/R >= 2.0, RS >= 80, RSI < 62, volume contracting
"""
from typing import Any, Dict, Optional

import pandas as pd

from .base import BaseStrategy


class RSDivergenceStrategy(BaseStrategy):
    @property
    def name(self) -> str:
        return "RS Divergence"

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
        close = float(latest["Close"])
        regime = market_context.get("regime", "NEUTRAL")

        # Specifically for weak-market environments
        if regime not in ("BEAR", "STRONG_BEAR", "CHOPPY", "NEUTRAL"):
            return None

        # Must be a genuine RS leader
        rs_rating = float(latest.get("RS_Rating", 50))
        if rs_rating < 65:
            return None

        # Price above both 20 EMA and 50 SMA (holding up in a down market)
        if "EMA_20" not in df.columns or "SMA_50" not in df.columns:
            return None
        ema_20 = latest["EMA_20"]
        sma_50 = latest.get("SMA_50")
        if pd.isna(ema_20) or pd.isna(sma_50):
            return None
        ema_20 = float(ema_20)
        sma_50 = float(sma_50)

        if close <= ema_20 or close <= sma_50:
            return None

        # Not extended above EMA — looking for a tight pullback/consolidation
        price_vs_ema_pct = (close - ema_20) / ema_20 * 100
        if price_vs_ema_pct > 5.0:
            return None

        # Volume contracting — healthy, not being distributed out the door
        vol_5d = float(df["Volume"].tail(5).mean())
        vol_20ma = float(latest.get("Volume_20MA", df["Volume"].tail(20).mean()))
        vol_ratio = vol_5d / vol_20ma if vol_20ma > 0 else 1.0
        if vol_ratio > 1.5:
            return None  # Expanding volume at resistance — potential distribution

        # RSI healthy range (not overbought, not collapsing)
        rsi = latest.get("RSI")
        if rsi is None or pd.isna(rsi):
            return None
        rsi = float(rsi)
        if rsi > 68 or rsi < 38:
            return None

        # Liquidity
        if float(latest["Volume"]) < 200_000 or close < 10:
            return None

        # --- Trade math ---
        atr = (
            float(df["ATR"].iloc[-1])
            if "ATR" in df.columns and not pd.isna(df["ATR"].iloc[-1])
            else close * 0.025
        )
        risk_mult = float(market_context.get("risk_multiplier", 0.7))

        stop = max(ema_20 * 0.97, sma_50 * 0.97, close - 2.0 * atr)

        # Conservative target in bear market
        raw_target_pct = 0.08 * max(risk_mult, 0.6)
        raw_target_pct = max(0.06, min(raw_target_pct, 0.12))
        target = close * (1 + raw_target_pct)

        risk_pct = (close - stop) / close * 100
        reward_pct = (target - close) / close * 100

        if risk_pct <= 0.5 or risk_pct > 10:
            return None
        risk_reward = reward_pct / risk_pct
        if risk_reward < 1.2:
            return None

        accumulation = False
        if "AD_Line" in df.columns and len(df) >= 5:
            accumulation = float(df["AD_Line"].iloc[-1]) > float(df["AD_Line"].iloc[-5])

        return {
            "ticker": ticker,
            "strategy": "RS Divergence",
            "entry": round(close, 2),
            "stop": round(stop, 2),
            "target": round(target, 2),
            "risk_pct": round(risk_pct, 1),
            "reward_pct": round(reward_pct, 1),
            "risk_reward": round(risk_reward, 1),
            "rsi": round(rsi, 1),
            "rs_rating": round(rs_rating, 1),
            "sector_rs": round(float(latest.get("Sector_RS", 50)), 1),
            "momentum_score": round(float(latest.get("Momentum_Score", 50)), 1),
            "float_turnover": round(float(latest.get("Float_Turnover", 0)), 2),
            "volume_avg_ratio": round(vol_ratio, 2),
            "accumulation": accumulation,
            "setup_quality": (
                "A"
                if risk_reward >= 2.0 and rs_rating >= 80 and rsi < 62 and vol_ratio < 0.9
                else "B"
            ),
            "trail_stop_suggestion": (
                f"Trail stop at 20 EMA ({round(ema_20, 2)}). "
                "These leaders reward patience — widen stop on confirmation."
            ),
            "market_context": regime,
            "score": 0,
            "_df": df,
        }
