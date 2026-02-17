"""
Bollinger Bands Engine with Squeeze Detection
Hata #4: BB sadece touch analizi, squeeze ve breakout yok
"""
import numpy as np
import pandas as pd
from typing import Tuple, Dict


class BollingerEngine:
    """Advanced Bollinger Bands with squeeze detection."""

    def __init__(self, period: int = 20, std_dev: float = 2.0):
        self.period = period
        self.std_dev = std_dev

    def analyze(self, df: pd.DataFrame) -> Dict:
        """Full Bollinger Bands analysis with squeeze."""
        if len(df) < self.period + 10:
            return {"signal": "HOLD", "confidence": 0.0, "reason": "Insufficient data"}

        bb_upper, bb_middle, bb_lower = self._calculate_bands(df)
        bb_width = bb_upper - bb_lower
        bb_width_avg = bb_width.rolling(20).mean().iloc[-1]
        bb_width_current = bb_width.iloc[-1]

        price = df["close"].iloc[-1]
        is_squeeze = bb_width_current < (bb_width_avg * 0.75)
        squeeze_score = 1.0 - (bb_width_current / bb_width_avg) if bb_width_avg > 0 else 0

        is_breakout_up = price > bb_upper.iloc[-1] * 1.005
        is_breakout_down = price < bb_lower.iloc[-1] * 0.995

        signal, confidence, reason = self._determine_signal(
            price,
            bb_upper.iloc[-1],
            bb_middle.iloc[-1],
            bb_lower.iloc[-1],
            is_squeeze,
            is_breakout_up,
            is_breakout_down,
            squeeze_score,
        )

        return {
            "signal": signal,
            "confidence": confidence,
            "reason": reason,
            "bb_upper": round(bb_upper.iloc[-1], 4),
            "bb_middle": round(bb_middle.iloc[-1], 4),
            "bb_lower": round(bb_lower.iloc[-1], 4),
            "bb_width": round(bb_width_current, 4),
            "bb_width_avg": round(bb_width_avg, 4),
            "is_squeeze": is_squeeze,
            "squeeze_score": round(squeeze_score, 3),
            "bb_pct": round((price - bb_lower.iloc[-1]) / (bb_upper.iloc[-1] - bb_lower.iloc[-1] + 1e-10), 3),
        }

    def _calculate_bands(self, df: pd.DataFrame):
        middle = df["close"].rolling(self.period).mean()
        std = df["close"].rolling(self.period).std()
        upper = middle + (std * self.std_dev)
        lower = middle - (std * self.std_dev)
        return upper, middle, lower

    def _determine_signal(
        self,
        price: float,
        upper: float,
        middle: float,
        lower: float,
        is_squeeze: bool,
        is_breakout_up: bool,
        is_breakout_down: bool,
        squeeze_score: float,
    ) -> Tuple[str, float, str]:
        # Squeeze + breakout = highest probability
        if is_squeeze:
            if is_breakout_up:
                confidence = min(0.95, 0.75 + squeeze_score * 0.3)
                return "BUY", confidence, f"Squeeze breakout UP (score={squeeze_score:.2f})"
            elif is_breakout_down:
                confidence = min(0.95, 0.75 + squeeze_score * 0.3)
                return "SELL", confidence, f"Squeeze breakout DOWN (score={squeeze_score:.2f})"
            else:
                return "HOLD", 0.5, f"Squeeze detected, awaiting breakout (score={squeeze_score:.2f})"

        # Standard band touch (mean reversion)
        if is_breakout_up:
            return "SELL", 0.65, "Price above upper band (overbought - mean reversion)"
        elif is_breakout_down:
            return "BUY", 0.65, "Price below lower band (oversold - mean reversion)"

        # Price near lower band
        if price < lower * 1.01:
            return "BUY", 0.55, "Price near lower Bollinger Band"

        # Price near upper band
        if price > upper * 0.99:
            return "SELL", 0.55, "Price near upper Bollinger Band"

        # Middle band area
        if abs(price - middle) < (upper - lower) * 0.1:
            return "HOLD", 0.3, "Price at middle band - neutral"

        return "HOLD", 0.2, "No clear Bollinger signal"
