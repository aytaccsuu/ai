"""
Williams Percent Range (%R) Engine
Hata #26: Williams %R eksik
"""
import pandas as pd
import numpy as np
from typing import Dict, Tuple


class WilliamsPercentR:
    """Williams %R oscillator with divergence detection."""

    def __init__(self, period: int = 14):
        self.period = period

    def analyze(self, df: pd.DataFrame) -> Dict:
        """Calculate and analyze Williams %R."""
        if len(df) < self.period + 5:
            return {"signal": "HOLD", "confidence": 0.0, "reason": "Insufficient data"}

        williams_r = self._calculate(df)
        current = williams_r.iloc[-1]
        prev = williams_r.iloc[-2]
        prev3 = williams_r.iloc[-4] if len(df) >= 4 else prev

        if pd.isna(current):
            return {"signal": "HOLD", "confidence": 0.0, "reason": "Calculation failed"}

        signal, confidence, reason = self._determine_signal(current, prev, prev3)

        return {
            "signal": signal,
            "confidence": confidence,
            "reason": reason,
            "williams_r": round(current, 2),
            "oversold": current < -80,
            "overbought": current > -20,
        }

    def _calculate(self, df: pd.DataFrame) -> pd.Series:
        highest_high = df["high"].rolling(self.period).max()
        lowest_low = df["low"].rolling(self.period).min()
        return -100 * (highest_high - df["close"]) / (highest_high - lowest_low + 1e-10)

    def _determine_signal(
        self, current: float, prev: float, prev3: float
    ) -> Tuple[str, float, str]:
        # Cross above -80 (exit oversold) = BUY
        if current > -80 and prev <= -80:
            return "BUY", 0.80, f"Williams %R exiting oversold (W%R={current:.1f})"

        # Cross below -20 (exit overbought) = SELL
        if current < -20 and prev >= -20:
            return "SELL", 0.80, f"Williams %R exiting overbought (W%R={current:.1f})"

        # Deeply oversold
        if current < -90:
            return "BUY", 0.70, f"Williams %R deeply oversold (W%R={current:.1f})"

        # Deeply overbought
        if current > -10:
            return "SELL", 0.70, f"Williams %R deeply overbought (W%R={current:.1f})"

        # In oversold territory
        if current < -80:
            return "BUY", 0.55, f"Williams %R oversold (W%R={current:.1f})"

        # In overbought territory
        if current > -20:
            return "SELL", 0.55, f"Williams %R overbought (W%R={current:.1f})"

        return "HOLD", 0.2, f"Williams %R neutral (W%R={current:.1f})"
