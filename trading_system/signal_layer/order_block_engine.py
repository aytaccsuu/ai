"""
Order Block Detection Engine (ICT Framework)
Hata #7: Order blocks (ICT Framework) tamamen eksik
"""
import pandas as pd
import numpy as np
from typing import List, Dict, Tuple, Optional


class OrderBlockEngine:
    """Detect institutional order blocks and Fair Value Gaps (FVG)."""

    def __init__(self, lookback: int = 20, tolerance_pct: float = 0.3):
        self.lookback = lookback
        self.tolerance_pct = tolerance_pct

    def analyze(self, df: pd.DataFrame) -> Dict:
        """Detect order blocks and FVGs, return signal."""
        if len(df) < self.lookback + 3:
            return {"signal": "HOLD", "confidence": 0.0, "reason": "Insufficient data"}

        current_price = df["close"].iloc[-1]
        order_blocks = self._find_order_blocks(df)
        fvgs = self._find_fair_value_gaps(df)

        signal, confidence, reason = self._check_price_at_zone(
            current_price, order_blocks, fvgs
        )

        return {
            "signal": signal,
            "confidence": confidence,
            "reason": reason,
            "order_blocks": order_blocks[-5:],  # Last 5 for display
            "fvgs": fvgs[-3:],
            "current_price": current_price,
        }

    def _find_order_blocks(self, df: pd.DataFrame) -> List[Dict]:
        recent = df.tail(self.lookback)
        blocks = []

        for i in range(1, len(recent) - 1):
            curr = recent.iloc[i]
            prev = recent.iloc[i - 1]
            nxt = recent.iloc[i + 1]

            # BULLISH Order Block: Red candle followed by strong green candle (institutional buy)
            if (curr["close"] < curr["open"] and  # Red candle
                nxt["close"] > nxt["open"] and   # Green candle after
                nxt["close"] > curr["high"]):     # Green closes above red high
                blocks.append({
                    "type": "BULLISH",
                    "high": curr["high"],
                    "low": curr["low"],
                    "zone_top": curr["open"],
                    "zone_bottom": curr["close"],
                    "index": i,
                    "strength": (nxt["close"] - nxt["open"]) / nxt["open"] * 100,
                })

            # BEARISH Order Block: Green candle followed by strong red candle
            if (curr["close"] > curr["open"] and   # Green candle
                nxt["close"] < nxt["open"] and    # Red candle after
                nxt["close"] < curr["low"]):      # Red closes below green low
                blocks.append({
                    "type": "BEARISH",
                    "high": curr["high"],
                    "low": curr["low"],
                    "zone_top": curr["close"],
                    "zone_bottom": curr["open"],
                    "index": i,
                    "strength": (nxt["open"] - nxt["close"]) / nxt["open"] * 100,
                })

        return blocks

    def _find_fair_value_gaps(self, df: pd.DataFrame) -> List[Dict]:
        """Find Fair Value Gaps (price imbalances)."""
        recent = df.tail(self.lookback)
        fvgs = []

        for i in range(1, len(recent) - 1):
            prev = recent.iloc[i - 1]
            curr = recent.iloc[i]
            nxt = recent.iloc[i + 1]

            # Bullish FVG: gap between prev high and next low (price moved up fast)
            if nxt["low"] > prev["high"]:
                gap_size = (nxt["low"] - prev["high"]) / prev["high"] * 100
                if gap_size > 0.1:  # Minimum gap size
                    fvgs.append({
                        "type": "BULLISH_FVG",
                        "top": nxt["low"],
                        "bottom": prev["high"],
                        "gap_pct": round(gap_size, 2),
                        "index": i,
                    })

            # Bearish FVG: gap between prev low and next high (price moved down fast)
            if nxt["high"] < prev["low"]:
                gap_size = (prev["low"] - nxt["high"]) / prev["low"] * 100
                if gap_size > 0.1:
                    fvgs.append({
                        "type": "BEARISH_FVG",
                        "top": prev["low"],
                        "bottom": nxt["high"],
                        "gap_pct": round(gap_size, 2),
                        "index": i,
                    })

        return fvgs

    def _check_price_at_zone(
        self,
        price: float,
        order_blocks: List[Dict],
        fvgs: List[Dict],
    ) -> Tuple[str, float, str]:
        tolerance = price * (self.tolerance_pct / 100)

        # Check FVGs first (higher probability)
        for fvg in reversed(fvgs[-5:]):
            if fvg["bottom"] - tolerance <= price <= fvg["top"] + tolerance:
                if fvg["type"] == "BULLISH_FVG":
                    return "BUY", 0.80, f"Price in Bullish FVG (gap={fvg['gap_pct']}%)"
                else:
                    return "SELL", 0.80, f"Price in Bearish FVG (gap={fvg['gap_pct']}%)"

        # Check order blocks
        for block in reversed(order_blocks[-10:]):
            zone_top = block["zone_top"]
            zone_bottom = block["zone_bottom"]
            low = block["low"]
            high = block["high"]

            if block["type"] == "BULLISH" and low - tolerance <= price <= high + tolerance:
                strength = min(0.90, 0.65 + block["strength"] / 100)
                return "BUY", strength, f"Price at Bullish Order Block (strength={block['strength']:.1f}%)"

            if block["type"] == "BEARISH" and low - tolerance <= price <= high + tolerance:
                strength = min(0.90, 0.65 + block["strength"] / 100)
                return "SELL", strength, f"Price at Bearish Order Block (strength={block['strength']:.1f}%)"

        return "HOLD", 0.0, "No order block or FVG nearby"
