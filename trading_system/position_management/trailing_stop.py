"""
Trailing Stop Manager
Hata #10: Trailing stop yok - fixed stop-loss sadece var
"""
from typing import Dict, Optional, Tuple
from enum import Enum


class TrailingStopType(Enum):
    PERCENTAGE = "percentage"     # Fixed % trailing
    ATR_BASED = "atr_based"       # ATR multiplier
    CHANDELIER = "chandelier"     # Chandelier Exit
    PARABOLIC = "parabolic"       # Parabolic SAR-based


class TrailingStopManager:
    """
    Advanced trailing stop with multiple methods:
    - Percentage-based
    - ATR-based (volatility-adjusted)
    - Chandelier Exit
    - Breakeven activation
    """

    def __init__(
        self,
        method: TrailingStopType = TrailingStopType.ATR_BASED,
        trail_pct: float = 2.0,       # For percentage method
        atr_multiplier: float = 2.5,   # For ATR method
        chandelier_period: int = 22,
        breakeven_trigger_pct: float = 1.0,  # Move to BE after +1%
    ):
        self.method = method
        self.trail_pct = trail_pct
        self.atr_multiplier = atr_multiplier
        self.chandelier_period = chandelier_period
        self.breakeven_trigger_pct = breakeven_trigger_pct

    def update(
        self,
        position: Dict,
        current_price: float,
        atr: Optional[float] = None,
        highest_since_entry: Optional[float] = None,
        lowest_since_entry: Optional[float] = None,
    ) -> Dict:
        """
        Update trailing stop for a position.

        Returns:
            Dict with new stop_price, should_close, reason
        """
        side = position.get("side", "LONG")
        entry_price = position["entry_price"]
        current_stop = position.get("stop_loss", None)

        if highest_since_entry is None:
            highest_since_entry = max(entry_price, current_price)
        if lowest_since_entry is None:
            lowest_since_entry = min(entry_price, current_price)

        # Calculate new trailing stop
        new_stop = self._calculate_new_stop(
            side, current_price, entry_price,
            atr, highest_since_entry, lowest_since_entry
        )

        # Breakeven logic: if in profit, move stop to entry
        be_triggered = self._check_breakeven(side, current_price, entry_price)
        if be_triggered and current_stop is not None:
            if side == "LONG" and current_stop < entry_price:
                new_stop = max(new_stop, entry_price * 1.001)  # 0.1% above entry
            elif side == "SHORT" and current_stop > entry_price:
                new_stop = min(new_stop, entry_price * 0.999)

        # Only trail in favorable direction (never widen stop)
        if current_stop is not None:
            if side == "LONG":
                new_stop = max(new_stop, current_stop)  # Only move up
            else:
                new_stop = min(new_stop, current_stop)  # Only move down

        # Check if stop is hit
        should_close = False
        reason = ""
        if side == "LONG" and current_price <= new_stop:
            should_close = True
            reason = f"Trailing stop hit: price {current_price:.4f} <= stop {new_stop:.4f}"
        elif side == "SHORT" and current_price >= new_stop:
            should_close = True
            reason = f"Trailing stop hit: price {current_price:.4f} >= stop {new_stop:.4f}"

        return {
            "new_stop": round(new_stop, 6),
            "should_close": should_close,
            "reason": reason,
            "be_triggered": be_triggered,
            "method": self.method.value,
        }

    def _calculate_new_stop(
        self,
        side: str,
        current_price: float,
        entry_price: float,
        atr: Optional[float],
        highest: float,
        lowest: float,
    ) -> float:
        if self.method == TrailingStopType.PERCENTAGE:
            return self._percentage_stop(side, current_price, highest, lowest)
        elif self.method == TrailingStopType.ATR_BASED and atr:
            return self._atr_stop(side, highest, lowest, atr)
        elif self.method == TrailingStopType.CHANDELIER and atr:
            return self._chandelier_stop(side, highest, lowest, atr)
        else:
            # Fallback to percentage
            return self._percentage_stop(side, current_price, highest, lowest)

    def _percentage_stop(
        self, side: str, current_price: float, highest: float, lowest: float
    ) -> float:
        if side == "LONG":
            return highest * (1 - self.trail_pct / 100)
        else:
            return lowest * (1 + self.trail_pct / 100)

    def _atr_stop(
        self, side: str, highest: float, lowest: float, atr: float
    ) -> float:
        if side == "LONG":
            return highest - atr * self.atr_multiplier
        else:
            return lowest + atr * self.atr_multiplier

    def _chandelier_stop(
        self, side: str, highest: float, lowest: float, atr: float
    ) -> float:
        """Chandelier Exit = Highest High - ATR*multiplier (for longs)"""
        if side == "LONG":
            return highest - atr * self.atr_multiplier
        else:
            return lowest + atr * self.atr_multiplier

    def _check_breakeven(
        self, side: str, current_price: float, entry_price: float
    ) -> bool:
        if side == "LONG":
            return current_price >= entry_price * (1 + self.breakeven_trigger_pct / 100)
        else:
            return current_price <= entry_price * (1 - self.breakeven_trigger_pct / 100)

    def calculate_initial_stop(
        self,
        side: str,
        entry_price: float,
        atr: Optional[float] = None,
        max_loss_pct: float = 1.5,
    ) -> float:
        """Calculate initial stop-loss at entry."""
        if atr and self.method == TrailingStopType.ATR_BASED:
            if side == "LONG":
                return entry_price - atr * self.atr_multiplier
            else:
                return entry_price + atr * self.atr_multiplier
        else:
            if side == "LONG":
                return entry_price * (1 - max_loss_pct / 100)
            else:
                return entry_price * (1 + max_loss_pct / 100)
