"""
Commodity Channel Index (CCI) Engine
Hata #25: CCI tamamen eksik
"""
import pandas as pd
import numpy as np
from typing import Dict, Tuple


class CCIEngine:
    """Commodity Channel Index with signal detection."""

    def __init__(self, period: int = 20, constant: float = 0.015):
        self.period = period
        self.constant = constant

    def analyze(self, df: pd.DataFrame) -> Dict:
        """Calculate and analyze CCI."""
        if len(df) < self.period + 5:
            return {"signal": "HOLD", "confidence": 0.0, "reason": "Insufficient data"}

        cci = self._calculate_cci(df)
        current = cci.iloc[-1]
        prev = cci.iloc[-2]

        if pd.isna(current):
            return {"signal": "HOLD", "confidence": 0.0, "reason": "CCI calculation failed"}

        signal, confidence, reason = self._determine_signal(current, prev)

        return {
            "signal": signal,
            "confidence": confidence,
            "reason": reason,
            "cci": round(current, 2),
            "cci_prev": round(prev, 2),
            "overbought": current > 100,
            "oversold": current < -100,
        }

    def _calculate_cci(self, df: pd.DataFrame) -> pd.Series:
        typical_price = (df["high"] + df["low"] + df["close"]) / 3
        sma = typical_price.rolling(self.period).mean()
        mean_deviation = typical_price.rolling(self.period).apply(
            lambda x: np.mean(np.abs(x - np.mean(x))), raw=True
        )
        return (typical_price - sma) / (self.constant * mean_deviation + 1e-10)

    def _determine_signal(self, current: float, prev: float) -> Tuple[str, float, str]:
        # CCI crosses above -100 from below (oversold recovery)
        if current > -100 and prev <= -100:
            return "BUY", 0.80, f"CCI crossed above -100 (oversold exit, CCI={current:.0f})"

        # CCI crosses below +100 from above (overbought reversal)
        if current < 100 and prev >= 100:
            return "SELL", 0.80, f"CCI crossed below +100 (overbought exit, CCI={current:.0f})"

        # Extreme oversold
        if current < -200:
            return "BUY", 0.75, f"CCI extreme oversold (CCI={current:.0f})"

        # Extreme overbought
        if current > 200:
            return "SELL", 0.75, f"CCI extreme overbought (CCI={current:.0f})"

        # Deep oversold
        if current < -100:
            return "BUY", 0.60, f"CCI oversold (CCI={current:.0f})"

        # Overbought
        if current > 100:
            return "SELL", 0.60, f"CCI overbought (CCI={current:.0f})"

        return "HOLD", 0.2, f"CCI neutral (CCI={current:.0f})"
