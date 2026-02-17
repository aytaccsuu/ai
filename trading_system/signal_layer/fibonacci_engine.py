"""
Fibonacci Retracement & Extension Engine
Hata #6: Fibonacci levels tamamen eksik
"""
import pandas as pd
import numpy as np
from typing import Dict, Tuple, List, Optional


class FibonacciEngine:
    """Fibonacci retracement and extension analysis."""

    FIB_LEVELS = {
        "0.0": 0.0,
        "23.6": 0.236,
        "38.2": 0.382,
        "50.0": 0.500,
        "61.8": 0.618,
        "78.6": 0.786,
        "100.0": 1.000,
    }

    FIB_EXTENSIONS = {
        "127.2": 1.272,
        "161.8": 1.618,
        "261.8": 2.618,
    }

    def analyze(self, df: pd.DataFrame, lookback: int = 50) -> Dict:
        """Full Fibonacci analysis."""
        if len(df) < lookback:
            lookback = len(df)

        recent = df.tail(lookback)
        swing_high = recent["high"].max()
        swing_low = recent["low"].min()
        current_price = df["close"].iloc[-1]

        # Determine trend direction
        trend = "UP" if df["close"].iloc[-1] > df["close"].iloc[-lookback] else "DOWN"

        levels = self._calculate_levels(swing_high, swing_low)
        extensions = self._calculate_extensions(swing_high, swing_low, trend)

        # Check if price near any fib level
        nearest_level, distance_pct = self._find_nearest_level(current_price, levels)
        signal, confidence, reason = self._determine_signal(
            current_price, levels, nearest_level, distance_pct, trend
        )

        return {
            "signal": signal,
            "confidence": confidence,
            "reason": reason,
            "trend": trend,
            "swing_high": round(swing_high, 4),
            "swing_low": round(swing_low, 4),
            "levels": {k: round(v, 4) for k, v in levels.items()},
            "extensions": {k: round(v, 4) for k, v in extensions.items()},
            "nearest_level": nearest_level,
            "distance_pct": round(distance_pct, 2),
        }

    def _calculate_levels(self, high: float, low: float) -> Dict[str, float]:
        diff = high - low
        return {name: high - diff * ratio for name, ratio in self.FIB_LEVELS.items()}

    def _calculate_extensions(
        self, high: float, low: float, trend: str
    ) -> Dict[str, float]:
        diff = high - low
        if trend == "UP":
            return {name: high + diff * (ratio - 1) for name, ratio in self.FIB_EXTENSIONS.items()}
        else:
            return {name: low - diff * (ratio - 1) for name, ratio in self.FIB_EXTENSIONS.items()}

    def _find_nearest_level(
        self, price: float, levels: Dict[str, float]
    ) -> Tuple[str, float]:
        nearest = min(levels, key=lambda k: abs(levels[k] - price))
        distance_pct = abs(levels[nearest] - price) / price * 100
        return nearest, distance_pct

    def _determine_signal(
        self,
        price: float,
        levels: Dict[str, float],
        nearest: str,
        distance_pct: float,
        trend: str,
    ) -> Tuple[str, float, str]:
        tolerance = 0.5  # 0.5% tolerance

        if distance_pct > tolerance:
            return "HOLD", 0.0, f"Not near any Fib level (nearest: {nearest}, {distance_pct:.1f}% away)"

        level_strengths = {
            "61.8": 0.90,
            "50.0": 0.75,
            "38.2": 0.70,
            "78.6": 0.80,
            "23.6": 0.55,
            "100.0": 0.85,
            "0.0": 0.85,
        }

        strength = level_strengths.get(nearest, 0.5)

        if trend == "UP":
            # In uptrend, bounce from retracement = BUY
            if nearest in ["61.8", "50.0", "38.2", "78.6"]:
                return "BUY", strength, f"Price bouncing from {nearest}% Fib retracement (uptrend)"
            elif nearest == "100.0":
                return "BUY", 0.85, "Price at 100% Fib (major support)"
        else:
            # In downtrend, rejection from retracement = SELL
            if nearest in ["61.8", "50.0", "38.2", "23.6"]:
                return "SELL", strength, f"Price rejecting {nearest}% Fib resistance (downtrend)"
            elif nearest == "0.0":
                return "SELL", 0.85, "Price at 0% Fib (major resistance)"

        return "HOLD", 0.4, f"Price near {nearest}% Fib level"

    def get_fib_support_resistance(self, df: pd.DataFrame) -> List[Dict]:
        """Get all Fib levels as support/resistance for use in other engines."""
        if len(df) < 20:
            return []

        recent = df.tail(50)
        swing_high = recent["high"].max()
        swing_low = recent["low"].min()
        levels = self._calculate_levels(swing_high, swing_low)

        result = []
        for name, price in levels.items():
            strength = {"61.8": 3, "50.0": 2, "38.2": 2, "78.6": 2, "23.6": 1, "100.0": 3, "0.0": 3}
            result.append({"level": name, "price": price, "strength": strength.get(name, 1), "type": "FIB"})

        return result
