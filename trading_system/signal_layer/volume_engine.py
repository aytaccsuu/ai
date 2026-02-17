"""
Volume Analysis Engine
Hata #3: Volume confirmation weak - 1.5x spike çok düşük, directional awareness yok
"""
import numpy as np
import pandas as pd
from typing import Tuple, Dict, Optional


class VolumeEngine:
    """Advanced volume analysis with directional awareness."""

    def __init__(self, spike_threshold: float = 1.8, strong_spike: float = 2.5):
        self.spike_threshold = spike_threshold
        self.strong_spike = strong_spike

    def analyze(self, df: pd.DataFrame) -> Dict:
        """Full volume analysis."""
        if len(df) < 20:
            return {"signal": "HOLD", "confidence": 0.0, "reason": "Insufficient data"}

        latest = df.iloc[-1]
        prev = df.iloc[-2]

        volume_sma = df["volume"].rolling(20).mean().iloc[-1]
        volume_ratio = latest["volume"] / volume_sma if volume_sma > 0 else 1.0

        price_direction = 1 if latest["close"] > prev["close"] else -1
        price_change_pct = ((latest["close"] - prev["close"]) / prev["close"]) * 100

        # OBV trend
        obv = self._calculate_obv(df)
        obv_trend = "UP" if obv.iloc[-1] > obv.iloc[-5] else "DOWN"

        # MFI
        mfi = self._calculate_mfi(df)
        mfi_value = mfi.iloc[-1] if not pd.isna(mfi.iloc[-1]) else 50.0

        signal, confidence, reason = self._determine_signal(
            volume_ratio, price_direction, price_change_pct, obv_trend, mfi_value
        )

        return {
            "signal": signal,
            "confidence": confidence,
            "reason": reason,
            "volume_ratio": round(volume_ratio, 2),
            "obv_trend": obv_trend,
            "mfi": round(mfi_value, 1),
            "volume_sma": round(volume_sma, 2),
        }

    def _determine_signal(
        self,
        volume_ratio: float,
        price_direction: int,
        price_change_pct: float,
        obv_trend: str,
        mfi: float,
    ) -> Tuple[str, float, str]:
        if volume_ratio < 0.7:
            return "HOLD", 0.0, "Low volume - signal weak"

        if volume_ratio >= self.strong_spike:
            if price_direction > 0 and obv_trend == "UP" and mfi < 80:
                return "BUY", 0.85, f"Strong bullish volume spike ({volume_ratio:.1f}x)"
            elif price_direction < 0 and obv_trend == "DOWN":
                return "SELL", 0.85, f"Strong bearish volume spike ({volume_ratio:.1f}x)"
            elif volume_ratio > 5.0:
                return "HOLD", 0.0, "Possible manipulation - extreme volume"

        if volume_ratio >= self.spike_threshold:
            if price_direction > 0 and mfi < 70:
                return "BUY", 0.65, f"Bullish volume confirmation ({volume_ratio:.1f}x)"
            elif price_direction < 0:
                return "SELL", 0.55, f"Bearish volume confirmation ({volume_ratio:.1f}x)"

        if abs(price_change_pct) < 0.5 and volume_ratio > 2.0:
            return "HOLD", 0.0, "High volume but no price movement - manipulation"

        return "HOLD", 0.3, "Normal volume"

    def _calculate_obv(self, df: pd.DataFrame) -> pd.Series:
        obv = pd.Series(index=df.index, dtype=float)
        obv.iloc[0] = 0
        for i in range(1, len(df)):
            if df["close"].iloc[i] > df["close"].iloc[i - 1]:
                obv.iloc[i] = obv.iloc[i - 1] + df["volume"].iloc[i]
            elif df["close"].iloc[i] < df["close"].iloc[i - 1]:
                obv.iloc[i] = obv.iloc[i - 1] - df["volume"].iloc[i]
            else:
                obv.iloc[i] = obv.iloc[i - 1]
        return obv

    def _calculate_mfi(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        typical_price = (df["high"] + df["low"] + df["close"]) / 3
        money_flow = typical_price * df["volume"]
        positive_flow = money_flow.where(typical_price > typical_price.shift(1), 0)
        negative_flow = money_flow.where(typical_price < typical_price.shift(1), 0)
        pos_sum = positive_flow.rolling(period).sum()
        neg_sum = negative_flow.rolling(period).sum()
        mfi = 100 - (100 / (1 + pos_sum / neg_sum.replace(0, 1e-10)))
        return mfi

    def get_volume_confirmation_score(self, volume_ratio: float) -> float:
        """Get score multiplier for other signals based on volume."""
        if volume_ratio < 0.7:
            return 0.3
        elif volume_ratio < 1.2:
            return 0.7
        elif volume_ratio < self.spike_threshold:
            return 0.85
        elif volume_ratio < self.strong_spike:
            return 1.0
        elif volume_ratio < 5.0:
            return 1.1
        else:
            return 0.5  # Extreme - possible manipulation
