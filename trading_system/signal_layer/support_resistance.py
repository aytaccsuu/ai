"""
Dynamic Support & Resistance Engine (Zone-based)
Hata #15: Static pivot-based S/R, zone-based değil
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple


class SupportResistanceEngine:
    """Dynamic zone-based support and resistance detection."""

    def __init__(self, zone_tolerance_pct: float = 0.5, min_touches: int = 2):
        self.zone_tolerance_pct = zone_tolerance_pct
        self.min_touches = min_touches

    def analyze(self, df: pd.DataFrame) -> Dict:
        """Find S/R zones and determine signal."""
        if len(df) < 30:
            return {"signal": "HOLD", "confidence": 0.0, "reason": "Insufficient data"}

        current_price = df["close"].iloc[-1]
        support_zones = self._find_support_zones(df)
        resistance_zones = self._find_resistance_zones(df)

        signal, confidence, reason = self._check_price_at_zone(
            current_price, support_zones, resistance_zones
        )

        return {
            "signal": signal,
            "confidence": confidence,
            "reason": reason,
            "support_zones": support_zones[:5],
            "resistance_zones": resistance_zones[:5],
            "current_price": current_price,
        }

    def _find_support_zones(self, df: pd.DataFrame) -> List[Dict]:
        zones = []
        lows = df["low"].values
        closes = df["close"].values

        for i in range(2, len(lows) - 2):
            if lows[i] == min(lows[i - 2:i + 3]):  # Local minimum
                level = lows[i]
                touches = self._count_touches(level, df["low"], tolerance_pct=self.zone_tolerance_pct)
                if touches >= self.min_touches:
                    # Strength based on touches and recency
                    recency_score = 1 - (len(lows) - i) / len(lows)
                    strength = min(1.0, (touches / 5) * 0.6 + recency_score * 0.4)
                    zones.append({
                        "level": round(level, 4),
                        "touches": touches,
                        "strength": round(strength, 3),
                        "type": "SUPPORT",
                        "index": i,
                    })

        # Deduplicate zones too close to each other
        return self._deduplicate_zones(zones)

    def _find_resistance_zones(self, df: pd.DataFrame) -> List[Dict]:
        zones = []
        highs = df["high"].values

        for i in range(2, len(highs) - 2):
            if highs[i] == max(highs[i - 2:i + 3]):  # Local maximum
                level = highs[i]
                touches = self._count_touches(level, df["high"], tolerance_pct=self.zone_tolerance_pct)
                if touches >= self.min_touches:
                    recency_score = 1 - (len(highs) - i) / len(highs)
                    strength = min(1.0, (touches / 5) * 0.6 + recency_score * 0.4)
                    zones.append({
                        "level": round(level, 4),
                        "touches": touches,
                        "strength": round(strength, 3),
                        "type": "RESISTANCE",
                        "index": i,
                    })

        return self._deduplicate_zones(zones)

    def _count_touches(
        self, level: float, series: pd.Series, tolerance_pct: float = 0.5
    ) -> int:
        tolerance = level * (tolerance_pct / 100)
        return ((series >= level - tolerance) & (series <= level + tolerance)).sum()

    def _deduplicate_zones(self, zones: List[Dict]) -> List[Dict]:
        if not zones:
            return zones
        zones.sort(key=lambda z: z["level"])
        deduplicated = [zones[0]]
        for zone in zones[1:]:
            prev = deduplicated[-1]
            tolerance = prev["level"] * (self.zone_tolerance_pct * 2 / 100)
            if abs(zone["level"] - prev["level"]) > tolerance:
                deduplicated.append(zone)
            elif zone["strength"] > prev["strength"]:
                deduplicated[-1] = zone
        return sorted(deduplicated, key=lambda z: z["strength"], reverse=True)

    def _check_price_at_zone(
        self,
        price: float,
        support_zones: List[Dict],
        resistance_zones: List[Dict],
    ) -> Tuple[str, float, str]:
        tolerance = price * (self.zone_tolerance_pct / 100)

        # Check support
        for zone in support_zones[:5]:
            if zone["level"] - tolerance <= price <= zone["level"] + tolerance:
                confidence = 0.55 + zone["strength"] * 0.35
                return (
                    "BUY",
                    round(confidence, 3),
                    f"Price at support zone {zone['level']:.4f} (touches={zone['touches']}, strength={zone['strength']:.2f})",
                )

        # Check resistance
        for zone in resistance_zones[:5]:
            if zone["level"] - tolerance <= price <= zone["level"] + tolerance:
                confidence = 0.55 + zone["strength"] * 0.35
                return (
                    "SELL",
                    round(confidence, 3),
                    f"Price at resistance zone {zone['level']:.4f} (touches={zone['touches']}, strength={zone['strength']:.2f})",
                )

        return "HOLD", 0.0, "No significant S/R level nearby"
