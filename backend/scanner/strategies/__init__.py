"""Strategy modules for pullback, breakout, reversal, failed breakout, short squeeze, RS divergence."""
from .base import BaseStrategy
from .pullback import PullbackStrategy
from .breakout import BreakoutStrategy
from .reversal import ReversalStrategy
from .failed_breakout import FailedBreakoutStrategy
from .short_squeeze import ShortSqueezeStrategy
from .rs_divergence import RSDivergenceStrategy

STRATEGY_MAP = {
    "Pullback": PullbackStrategy,
    "Breakout": BreakoutStrategy,
    "Reversal": ReversalStrategy,
    "FailedBreakout": FailedBreakoutStrategy,
    "Failed Breakout Recovery": FailedBreakoutStrategy,
    "ShortSqueeze": ShortSqueezeStrategy,
    "Short Squeeze": ShortSqueezeStrategy,
    "RSDivergence": RSDivergenceStrategy,
    "RS Divergence": RSDivergenceStrategy,
}


def get_strategy(name: str) -> BaseStrategy:
    """Get strategy instance by name."""
    cls = STRATEGY_MAP.get(name)
    if cls is None:
        raise ValueError(f"Unknown strategy: {name}")
    return cls()
