"""
Pydantic models for all request/response shapes.
"""
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# --- Scan ---
class ScanRunRequest(BaseModel):
    universe: str = "top_momentum"
    custom_tickers: Optional[List[str]] = None
    strategies: Dict[str, bool] = Field(default_factory=lambda: {"pullback": True, "breakout": True, "reversal": False, "failed_breakout": True})
    filters: Dict[str, Any] = Field(default_factory=dict)
    market_mode: Optional[str] = None
    use_market_context: bool = True
    account_size: Optional[float] = None


class SetupOut(BaseModel):
    ticker: str
    strategy: str
    grade: str
    composite_score: float
    entry: float
    stop: float
    target: float
    risk_reward: float
    risk_pct: float = 0.0
    rs_rating: int
    momentum_score: float
    base_tightness: float
    float_turnover: float
    est_hold_days: int
    rationale: str


class ScanRunResponse(BaseModel):
    setups: List[SetupOut]
    top_picks: List[SetupOut]
    scan_stats: Dict[str, Any]
    market_context: Dict[str, Any]


class UniverseResponse(BaseModel):
    tickers: List[str]
    count: int


# --- Market ---
class MarketContextResponse(BaseModel):
    regime: str
    spy_vs_50ma: float
    vix: float
    breadth: float
    risk_multiplier: float
    tradeable: bool = True
    data_date: str = ""


class SuggestModeResponse(BaseModel):
    suggested_mode: str
    reason: str


# --- Journal ---
class JournalTradesResponse(BaseModel):
    open_trades: List[Dict[str, Any]]
    closed_trades: List[Dict[str, Any]]
    summary: Dict[str, Any]


class AddTradeRequest(BaseModel):
    ticker: str
    entry_price: float
    position_size: float
    entry_date: str
    strategy: str = ""
    market_mode: Optional[str] = None
    grade: Optional[str] = None
    sector: Optional[str] = None
    notes: str = ""
    stop_price: Optional[float] = None
    target_price: Optional[float] = None


class CloseTradeRequest(BaseModel):
    exit_price: float
    exit_value: float
    exit_date: str


class PriceRequest(BaseModel):
    tickers: List[str]


class PriceResponse(BaseModel):
    prices: Dict[str, Optional[float]]


class AddNoteRequest(BaseModel):
    note: str


class NotesResponse(BaseModel):
    notes: List[Dict[str, Any]]


# --- Portfolio ---
class PositionSizeRequest(BaseModel):
    account_size: float
    risk_pct: float = 2.0
    entry_price: float
    stop_price: float
    market_mode: Optional[str] = None


class PositionSizeResponse(BaseModel):
    dollar_risk: float
    risk_per_share: float
    shares: int
    position_size: float
    pct_of_account: float
    adjusted_position_size: float
    mode_multiplier: float
    profit_targets: Dict[str, float]
    warnings: List[str]


class PerformanceResponse(BaseModel):
    win_rate: float
    avg_win: float
    avg_loss: float
    profit_factor: float
    total_realized_pnl: float
    by_strategy: Dict[str, Any]
    by_market_mode: Dict[str, Any]
    by_grade: Dict[str, Any] = {}
    by_sector: Dict[str, Any] = {}
    cumulative_pnl_series: List[Dict[str, Any]]
