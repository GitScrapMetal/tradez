"""
Data models for the swing trading scanner engine.
"""
from dataclasses import dataclass, field
from typing import Optional, List
from datetime import datetime


@dataclass
class MarketContext:
    """Market regime and conditions for scan filtering."""
    regime: str                    # STRONG_BULL, BULL, NEUTRAL, CHOPPY, BEAR, STRONG_BEAR
    mode: str                      # BULL, BEAR, NEUTRAL, CHOPPY
    spy_price: float
    spy_vs_20ma: float
    spy_vs_50ma: float
    vix: float
    trend_strength: float
    breadth: float
    risk_multiplier: float
    confidence: str
    data_date: str
    tradeable: bool = True
    # VIX regime (Enhancement B1/B2)
    vix_regime: str = ""
    vix_direction: str = ""
    vix_5d_ago: float = 0.0
    stop_width_multiplier: float = 1.0
    entry_bias: str = ""


@dataclass
class SectorRank:
    """Sector rotation ranking for filtering."""
    name: str
    etf: str
    rank: int                      # 1 = best
    score: float
    return_20d: float
    return_63d: float
    trend: str                     # "bullish", "bearish", "mixed"
    volume_trend: str              # "rising", "falling", "flat"


@dataclass
class ScanResult:
    """Single scan result with all metrics."""
    ticker: str
    strategy: str
    entry: float
    stop: float
    target: float
    risk_pct: float
    reward_pct: float
    risk_reward: float
    rsi: float
    rs_percentile: int             # 0-99, percentile-ranked
    rs_raw: float                  # Original ratio for debugging
    sector: str
    sector_rank: int
    momentum_score: float
    composite_score: float         # 0.0-1.0
    confidence: int                # 0-100, probability-informed
    confidence_reasons: List[str]
    setup_quality: str             # A, B, C
    market_context: str
    mode: str
    # Intel fields
    earnings_date: Optional[str] = None
    earnings_warning: bool = False
    days_to_earnings: Optional[int] = None
    iv_proxy: Optional[float] = None
    gap_risk: str = "unknown"
    accumulation_score: Optional[int] = None
    # Correlation/dedup fields
    similar_tickers: List[str] = field(default_factory=list)
    # Safety fields
    avoid_flag: bool = False
    avoid_reason: str = ""
    hedge_suggestion: str = ""
    # Trail stop
    trail_stop_suggestion: str = ""
    # VIX context (Enhancement B1/B2)
    vix_regime: str = ""
    vix_direction: str = ""
    # ATR validation (Enhancement B3)
    atr_risk_multiple: float = 0.0
    # Setup confirmation (Enhancement B4)
    setup_age_days: int = 1
    # Gap risk (Enhancement B5)
    gap_risk_score: int = 0
    gap_risk_label: str = "unknown"
    avg_gap_pct: float = 0.0
    max_recent_gap_pct: float = 0.0
    # Position sizing (Enhancement B6)
    suggested_shares: Optional[int] = None
    position_value: Optional[float] = None
    risk_dollars: Optional[float] = None
    position_pct_of_account: Optional[float] = None
    # Chase warning (Enhancement B7)
    chase_tolerance_pct: float = 0.0
    rr_if_chased_1pct: float = 0.0
    chase_warning: bool = False
    # Raw data for charting (not serialized)
    _df: Optional[object] = field(default=None, repr=False)

    def to_dict(self) -> dict:
        """Convert to dict for UI compatibility (app.py expects dicts)."""
        d = {
            "ticker": self.ticker,
            "strategy": self.strategy,
            "entry": self.entry,
            "stop": self.stop,
            "target": self.target,
            "risk_pct": self.risk_pct,
            "reward_pct": self.reward_pct,
            "risk_reward": self.risk_reward,
            "rsi": self.rsi,
            "rs_percentile": self.rs_percentile,
            "rs_rating": self.rs_percentile,  # Alias for UI
            "rs_raw": self.rs_raw,
            "sector": self.sector,
            "sector_rank": self.sector_rank,
            "momentum_score": self.momentum_score,
            "composite_score": self.composite_score,
            "score": self.composite_score,  # Alias for UI
            "confidence": self.confidence,
            "confidence_score": self.confidence,  # Alias for UI
            "confidence_reasons": self.confidence_reasons,
            "setup_quality": self.setup_quality,
            "market_context": self.market_context,
            "mode": self.mode,
            "earnings_date": self.earnings_date,
            "earnings_warning": self.earnings_warning,
            "days_to_earnings": self.days_to_earnings,
            "iv_proxy": self.iv_proxy,
            "gap_risk": self.gap_risk,
            "accumulation_score": self.accumulation_score,
            "similar_tickers": self.similar_tickers,
            "avoid_flag": self.avoid_flag,
            "avoid_reason": self.avoid_reason,
            "hedge_suggestion": self.hedge_suggestion,
            "trail_stop_suggestion": self.trail_stop_suggestion,
        }
        if self._df is not None:
            d["_df"] = self._df
        return d


@dataclass
class ScanConfig:
    """Configuration for a scan run."""
    strategies: List[str]           # ["Pullback", "Breakout", "Reversal", "FailedBreakout"]
    universe: Optional[List[str]]   # None = auto-select by momentum
    mode_override: Optional[str]    # None = auto-detect
    custom_tickers: Optional[List[str]] = None  # User watchlist - bypass sector filter
    account_size: Optional[float] = None  # For position sizing (Enhancement B6)
    min_risk_reward: float = 1.5
    min_rs_percentile: int = 30
    max_risk_pct: float = 8.0
    grade_filter: List[str] = field(default_factory=lambda: ["A", "B"])
    professional_mode: bool = False
    warn_earnings_days: int = 7
    min_dollar_volume: float = 20_000_000
    max_results: int = 15
    max_base_tightness: float = 25.0
    min_float_turnover: float = 0.1
