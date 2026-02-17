"""
Stochastic RSI Engine
Hata #24: Stochastic RSI eksik - sadece regular Stochastic var
"""
import pandas as pd
import numpy as np
from typing import Dict, Tuple


class StochasticRSIEngine:
    """Stochastic RSI oscillator with signal detection."""

    def __init__(self, rsi_period: int = 14, stoch_period: int = 14, k_period: int = 3, d_period: int = 3):
        self.rsi_period = rsi_period
        self.stoch_period = stoch_period
        self.k_period = k_period
        self.d_period = d_period

    def analyze(self, df: pd.DataFrame) -> Dict:
        """Calculate and analyze Stochastic RSI."""
        if len(df) < self.rsi_period + self.stoch_period + self.k_period + 5:
            return {"signal": "HOLD", "confidence": 0.0, "reason": "Insufficient data"}

        rsi = self._calculate_rsi(df["close"])
        stoch_k, stoch_d = self._calculate_stoch_rsi(rsi)

        k = stoch_k.iloc[-1]
        d = stoch_d.iloc[-1]
        k_prev = stoch_k.iloc[-2]
        d_prev = stoch_d.iloc[-2]

        if pd.isna(k) or pd.isna(d):
            return {"signal": "HOLD", "confidence": 0.0, "reason": "Not enough data"}

        signal, confidence, reason = self._determine_signal(k, d, k_prev, d_prev)

        return {
            "signal": signal,
            "confidence": confidence,
            "reason": reason,
            "stoch_k": round(k, 2),
            "stoch_d": round(d, 2),
            "oversold": k < 20,
            "overbought": k > 80,
        }

    def _calculate_rsi(self, prices: pd.Series) -> pd.Series:
        delta = prices.diff()
        gain = delta.where(delta > 0, 0).rolling(self.rsi_period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(self.rsi_period).mean()
        rs = gain / loss.replace(0, 1e-10)
        return 100 - (100 / (1 + rs))

    def _calculate_stoch_rsi(self, rsi: pd.Series) -> Tuple[pd.Series, pd.Series]:
        rsi_min = rsi.rolling(self.stoch_period).min()
        rsi_max = rsi.rolling(self.stoch_period).max()
        stoch = (rsi - rsi_min) / (rsi_max - rsi_min + 1e-10) * 100
        k = stoch.rolling(self.k_period).mean()
        d = k.rolling(self.d_period).mean()
        return k, d

    def _determine_signal(
        self, k: float, d: float, k_prev: float, d_prev: float
    ) -> Tuple[str, float, str]:
        # K crosses above D in oversold zone = BUY
        if k > d and k_prev <= d_prev and k < 30:
            return "BUY", 0.85, f"Stoch RSI bullish cross in oversold (K={k:.1f})"

        # K crosses below D in overbought zone = SELL
        if k < d and k_prev >= d_prev and k > 70:
            return "SELL", 0.85, f"Stoch RSI bearish cross in overbought (K={k:.1f})"

        # Deep oversold
        if k < 15 and d < 20:
            return "BUY", 0.70, f"Stoch RSI deeply oversold (K={k:.1f})"

        # Deep overbought
        if k > 85 and d > 80:
            return "SELL", 0.70, f"Stoch RSI deeply overbought (K={k:.1f})"

        # Moderate oversold
        if k < 25:
            return "BUY", 0.55, f"Stoch RSI oversold (K={k:.1f})"

        # Moderate overbought
        if k > 75:
            return "SELL", 0.55, f"Stoch RSI overbought (K={k:.1f})"

        return "HOLD", 0.2, f"Stoch RSI neutral (K={k:.1f}, D={d:.1f})"
