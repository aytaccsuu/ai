"""
Candlestick Pattern Recognition Engine
Hata #5: Candlestick patterns yetersiz - Bullish Engulfing, Hammer, Morning Star eksik
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple


class CandlestickEngine:
    """Advanced candlestick pattern detection with confidence scoring."""

    def analyze(self, df: pd.DataFrame) -> Dict:
        """Detect all candlestick patterns and return best signal."""
        if len(df) < 5:
            return {"signal": "HOLD", "confidence": 0.0, "patterns": []}

        bullish = self._detect_bullish_patterns(df)
        bearish = self._detect_bearish_patterns(df)

        all_patterns = {**bullish, **bearish}

        if not all_patterns:
            return {"signal": "HOLD", "confidence": 0.0, "patterns": []}

        best_pattern = max(all_patterns, key=lambda k: abs(all_patterns[k]))
        best_score = all_patterns[best_pattern]

        if best_score > 0:
            signal = "BUY"
            confidence = min(0.95, best_score / 100)
        elif best_score < 0:
            signal = "SELL"
            confidence = min(0.95, abs(best_score) / 100)
        else:
            signal = "HOLD"
            confidence = 0.0

        return {
            "signal": signal,
            "confidence": confidence,
            "patterns": list(all_patterns.keys()),
            "best_pattern": best_pattern,
            "best_score": best_score,
            "all_patterns": all_patterns,
        }

    def _detect_bullish_patterns(self, df: pd.DataFrame) -> Dict[str, float]:
        patterns = {}
        c = df.iloc[-1]
        p1 = df.iloc[-2] if len(df) >= 2 else None
        p2 = df.iloc[-3] if len(df) >= 3 else None

        # BULLISH ENGULFING (score 95)
        if p1 is not None:
            prev_red = p1["close"] < p1["open"]
            curr_green = c["close"] > c["open"]
            engulfs = c["open"] < p1["close"] and c["close"] > p1["open"]
            if prev_red and curr_green and engulfs:
                patterns["bullish_engulfing"] = 95

        # HAMMER (score 90)
        body = abs(c["close"] - c["open"])
        lower_wick = min(c["open"], c["close"]) - c["low"]
        upper_wick = c["high"] - max(c["open"], c["close"])
        if body > 0 and lower_wick >= body * 2 and upper_wick <= body * 0.5:
            if c["close"] > c["open"]:  # Green hammer stronger
                patterns["hammer"] = 90
            else:
                patterns["hammer"] = 80

        # MORNING STAR (score 88) - 3 candle
        if p1 is not None and p2 is not None:
            d1_bearish = p2["close"] < p2["open"]
            d2_small = abs(p1["close"] - p1["open"]) < abs(p2["close"] - p2["open"]) * 0.5
            d3_bullish = c["close"] > c["open"]
            d3_closes_high = c["close"] > (p2["open"] + p2["close"]) / 2
            if d1_bearish and d2_small and d3_bullish and d3_closes_high:
                patterns["morning_star"] = 88

        # PIERCING LINE (score 80)
        if p1 is not None:
            prev_red = p1["close"] < p1["open"]
            curr_green = c["close"] > c["open"]
            midpoint = (p1["open"] + p1["close"]) / 2
            opens_below = c["open"] < p1["close"]
            closes_above_mid = c["close"] > midpoint
            if prev_red and curr_green and opens_below and closes_above_mid:
                patterns["piercing_line"] = 80

        # THREE WHITE SOLDIERS (score 85)
        if len(df) >= 3:
            three = df.tail(3)
            all_green = all(three["close"] > three["open"])
            each_higher = all(
                three.iloc[i]["close"] > three.iloc[i - 1]["close"] for i in range(1, 3)
            )
            if all_green and each_higher:
                patterns["three_white_soldiers"] = 85

        # DRAGONFLY DOJI (score 75)
        doji_body = abs(c["close"] - c["open"]) < (c["high"] - c["low"]) * 0.1
        long_lower = lower_wick > (c["high"] - c["low"]) * 0.7
        if doji_body and long_lower:
            patterns["dragonfly_doji"] = 75

        # BULLISH HARAMI (score 70)
        if p1 is not None:
            prev_red = p1["close"] < p1["open"]
            curr_inside = c["open"] > p1["close"] and c["close"] < p1["open"]
            curr_green = c["close"] > c["open"]
            if prev_red and curr_inside and curr_green:
                patterns["bullish_harami"] = 70

        return patterns

    def _detect_bearish_patterns(self, df: pd.DataFrame) -> Dict[str, float]:
        patterns = {}
        c = df.iloc[-1]
        p1 = df.iloc[-2] if len(df) >= 2 else None
        p2 = df.iloc[-3] if len(df) >= 3 else None

        # BEARISH ENGULFING (score -95)
        if p1 is not None:
            prev_green = p1["close"] > p1["open"]
            curr_red = c["close"] < c["open"]
            engulfs = c["open"] > p1["close"] and c["close"] < p1["open"]
            if prev_green and curr_red and engulfs:
                patterns["bearish_engulfing"] = -95

        # SHOOTING STAR (score -90)
        body = abs(c["close"] - c["open"])
        upper_wick = c["high"] - max(c["open"], c["close"])
        lower_wick = min(c["open"], c["close"]) - c["low"]
        if body > 0 and upper_wick >= body * 2 and lower_wick <= body * 0.3:
            patterns["shooting_star"] = -90

        # EVENING STAR (score -88)
        if p1 is not None and p2 is not None:
            d1_bullish = p2["close"] > p2["open"]
            d2_small = abs(p1["close"] - p1["open"]) < abs(p2["close"] - p2["open"]) * 0.5
            d3_bearish = c["close"] < c["open"]
            d3_closes_low = c["close"] < (p2["open"] + p2["close"]) / 2
            if d1_bullish and d2_small and d3_bearish and d3_closes_low:
                patterns["evening_star"] = -88

        # THREE BLACK CROWS (score -85)
        if len(df) >= 3:
            three = df.tail(3)
            all_red = all(three["close"] < three["open"])
            each_lower = all(
                three.iloc[i]["close"] < three.iloc[i - 1]["close"] for i in range(1, 3)
            )
            if all_red and each_lower:
                patterns["three_black_crows"] = -85

        # DARK CLOUD COVER (score -80)
        if p1 is not None:
            prev_green = p1["close"] > p1["open"]
            curr_red = c["close"] < c["open"]
            opens_above = c["open"] > p1["close"]
            midpoint = (p1["open"] + p1["close"]) / 2
            closes_below_mid = c["close"] < midpoint
            if prev_green and curr_red and opens_above and closes_below_mid:
                patterns["dark_cloud_cover"] = -80

        # BEARISH HARAMI (score -70)
        if p1 is not None:
            prev_green = p1["close"] > p1["open"]
            curr_inside = c["open"] < p1["close"] and c["close"] > p1["open"]
            curr_red = c["close"] < c["open"]
            if prev_green and curr_inside and curr_red:
                patterns["bearish_harami"] = -70

        return patterns
