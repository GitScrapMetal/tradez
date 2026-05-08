"""
Short Squeeze Setup strategy.

Finds beaten-down stocks (>25% below 52-week high) that are showing the
early signs of a squeeze: price crossing back above the 20 EMA on elevated
volume with RSI recovering from an oversold level.

Works best in BEAR, CHOPPY, and high-VIX environments where heavily shorted
names are vulnerable to violent reversals on positive catalysts or simply
lack of sellers at support.

Entry criteria:
  • Drawdown from 52-week high >= 25% (heavily shorted candidate)
  • Price crossed above 20 EMA in the last 5 sessions
  • Not extended (< 5% above 20 EMA)
  • RSI was < 40 recently, now recovering (> 42)
  • Volume >= 1.3x 20-day average (conviction surge)
  • VIX >= 22 OR regime is BEAR / CHOPPY / STRONG_BEAR

Stop: max(20 EMA * 0.97, entry - 2.5 ATR)
Target: lower of 95% of 50-day high or entry + 12%
Grade A: R/R >= 2.0, volume >= 1.8x, drawdown >= 35%
"""
from typing import Any, Dict, Optional

import pandas as pd

from .base import BaseStrategy


class ShortSqueezeStrategy(BaseStrategy):
    @property
    def name(self) -> str:
        return "Short Squeeze"

    def scan(
        self,
        df: pd.DataFrame,
        ticker: str,
        market_context: Dict[str, Any],
        mode_config: Dict[str, Any],
        professional_mode: bool = True,
    ) -> Optional[Dict[str, Any]]:
        if len(df) < 50:
            return None

        latest = df.iloc[-1]
        close = float(latest["Close"])

        # Only run in bear / choppy / high-VIX environments
        vix = float(market_context.get("vix", 20))
        regime = market_context.get("regime", "NEUTRAL")
        if vix < 22 and regime not in ("BEAR", "CHOPPY", "STRONG_BEAR"):
            return None

        # Stock must be meaningfully beaten down (heavy short interest proxy)
        high_52w = float(df["High"].tail(252).max() if len(df) >= 252 else df["High"].max())
        drawdown = (high_52w - close) / high_52w * 100
        if drawdown < 25:
            return None

        # 20 EMA cross from below (squeeze trigger)
        if "EMA_20" not in df.columns:
            return None
        ema_20 = float(latest["EMA_20"])
        if pd.isna(ema_20):
            return None

        last_5 = df.tail(5)
        was_below = any(
            float(last_5["Close"].iloc[i]) < float(last_5["EMA_20"].iloc[i])
            for i in range(len(last_5) - 1)
        )
        is_above = close > ema_20
        if not (was_below and is_above):
            return None

        # Not extended above EMA (don't chase the initial pop)
        price_vs_ema_pct = (close - ema_20) / ema_20 * 100
        if price_vs_ema_pct > 5.0:
            return None

        # RSI recovering from oversold
        if "RSI" not in df.columns:
            return None
        rsi_now = float(latest["RSI"])
        min_rsi_10d = float(df["RSI"].tail(10).min())
        if pd.isna(rsi_now) or min_rsi_10d >= 40 or rsi_now < 42:
            return None

        # Volume confirmation
        vol_20ma = float(latest.get("Volume_20MA", df["Volume"].tail(20).mean()))
        vol_ratio = float(latest["Volume"]) / vol_20ma if vol_20ma > 0 else 1.0
        if vol_ratio < 1.3:
            return None

        # Liquidity
        if float(latest["Volume"]) < 100_000 or close < 5:
            return None

        # RS not in absolute gutter (some squeeze plays are still in weak RS)
        if float(latest.get("RS_Rating", 50)) < 20:
            return None

        # --- Trade math ---
        atr = (
            float(df["ATR"].iloc[-1])
            if "ATR" in df.columns and not pd.isna(df["ATR"].iloc[-1])
            else close * 0.03
        )
        stop = max(ema_20 * 0.97, close - 2.5 * atr, close * 0.88)

        high_50d = float(df["High"].tail(50).max() if len(df) >= 50 else high_52w)
        squeeze_target = min(high_50d * 0.95, close * 1.15)
        target = max(close * 1.08, squeeze_target)

        risk_pct = (close - stop) / close * 100
        reward_pct = (target - close) / close * 100

        if risk_pct <= 0 or risk_pct > 12:
            return None
        risk_reward = reward_pct / risk_pct
        if risk_reward < 1.5:
            return None

        return {
            "ticker": ticker,
            "strategy": "Short Squeeze",
            "entry": round(close, 2),
            "stop": round(stop, 2),
            "target": round(target, 2),
            "risk_pct": round(risk_pct, 1),
            "reward_pct": round(reward_pct, 1),
            "risk_reward": round(risk_reward, 1),
            "rsi": round(rsi_now, 1),
            "rsi_low": round(min_rsi_10d, 1),
            "rs_rating": round(float(latest.get("RS_Rating", 50)), 1),
            "sector_rs": round(float(latest.get("Sector_RS", 50)), 1),
            "momentum_score": round(float(latest.get("Momentum_Score", 30)), 1),
            "float_turnover": round(float(latest.get("Float_Turnover", 0)), 2),
            "volume_avg_ratio": round(vol_ratio, 2),
            "drawdown_from_high": round(drawdown, 1),
            "setup_quality": (
                "A"
                if risk_reward >= 2.0 and vol_ratio >= 1.8 and drawdown >= 35
                else "B"
            ),
            "trail_stop_suggestion": (
                f"Trail at 20 EMA ({round(ema_20, 2)}). "
                "Move stop to breakeven on 3%+ gain — squeezes can reverse fast."
            ),
            "market_context": regime,
            "score": 0,
            "_df": df,
        }
