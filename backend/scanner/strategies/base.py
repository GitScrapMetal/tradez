"""Abstract base strategy interface."""
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any

import pandas as pd


class BaseStrategy(ABC):
    """Abstract strategy interface."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Strategy display name."""
        pass

    @abstractmethod
    def scan(
        self,
        df: pd.DataFrame,
        ticker: str,
        market_context: Dict[str, Any],
        mode_config: Dict[str, Any],
        professional_mode: bool = True,
    ) -> Optional[Dict[str, Any]]:
        """
        Scan for setups. Returns dict with entry, stop, target, etc. or None.
        """
        pass
