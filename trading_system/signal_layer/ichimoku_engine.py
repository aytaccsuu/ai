"""
Ichimoku Cloud Engine
Hata #23: Ichimoku Cloud tamamen eksik
"""
import pandas as pd
import numpy as np
from typing import Dict, Tuple


class IchimokuEngine:
    """Complete Ichimoku Cloud analysis."""

    def __init__(self, tenkan: int = 9, kijun: int = 26, senkou_b: int = 52):
        self.tenkan = tenkan
        self.kijun = kijun
        self.senkou_b = senkou_b

    def analyze(self, df: pd.DataFrame) -> Dict:
        """Full Ichimoku analysis."""
        if len(df) < self.senkou_b + self.kijun:
            return {"signal": "HOLD", "confidence": 0.0, "reason": "Insufficient data"}

        tenkan_sen = self._midpoint(df, self.tenkan)
        kijun_sen = self._midpoint(df, self.kijun)
        senkou_a = ((tenkan_sen + kijun_sen) / 2).shift(self.kijun)
        senkou_b = self._midpoint(df, self.senkou_b).shift(self.kijun)
        chikou = df["close"].shift(-self.kijun)

        price = df["close"].iloc[-1]
        t = tenkan_sen.iloc[-1]
        k = kijun_sen.iloc[-1]
        sa = senkou_a.iloc[-1]
        sb = senkou_b.iloc[-1]

        cloud_top = max(sa, sb) if not (pd.isna(sa) or pd.isna(sb)) else price
        cloud_bottom = min(sa, sb) if not (pd.isna(sa) or pd.isna(sb)) else price
        cloud_bullish = sa > sb if not (pd.isna(sa) or pd.isna(sb)) else True

        # TK cross
        tk_bullish = t > k
        price_above_cloud = price > cloud_top
        price_below_cloud = price < cloud_bottom
        price_in_cloud = cloud_bottom <= price <= cloud_top

        signal, confidence, reason = self._determine_signal(
            price, t, k, cloud_top, cloud_bottom,
            cloud_bullish, tk_bullish, price_above_cloud,
            price_below_cloud, price_in_cloud
        )

        return {
            "signal": signal,
            "confidence": confidence,
            "reason": reason,
            "tenkan": round(t, 4) if not pd.isna(t) else None,
            "kijun": round(k, 4) if not pd.isna(k) else None,
            "cloud_top": round(cloud_top, 4),
            "cloud_bottom": round(cloud_bottom, 4),
            "cloud_bullish": cloud_bullish,
            "price_above_cloud": price_above_cloud,
            "price_in_cloud": price_in_cloud,
            "tk_bullish": tk_bullish,
        }

    def _midpoint(self, df: pd.DataFrame, period: int) -> pd.Series:
        high = df["high"].rolling(period).max()
        low = df["low"].rolling(period).min()
        return (high + low) / 2

    def _determine_signal(
        self, price, t, k, cloud_top, cloud_bottom,
        cloud_bullish, tk_bullish, above_cloud, below_cloud, in_cloud
    ) -> Tuple[str, float, str]:
        # Perfect bullish confluence
        if above_cloud and cloud_bullish and tk_bullish:
            return "BUY", 0.85, "Price above bullish cloud + TK bullish cross"

        # Perfect bearish confluence
        if below_cloud and not cloud_bullish and not tk_bullish:
            return "SELL", 0.85, "Price below bearish cloud + TK bearish cross"

        # Price above cloud (partial bullish)
        if above_cloud and tk_bullish:
            return "BUY", 0.70, "Price above cloud + TK bullish"

        # Price below cloud (partial bearish)
        if below_cloud and not tk_bullish:
            return "SELL", 0.70, "Price below cloud + TK bearish"

        # TK crossover above cloud
        if above_cloud and tk_bullish:
            return "BUY", 0.65, "TK bullish in uptrend"

        # Price in cloud = uncertain
        if in_cloud:
            return "HOLD", 0.3, "Price inside cloud (uncertain)"

        return "HOLD", 0.2, "Weak or conflicting Ichimoku signals"
