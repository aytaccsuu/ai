"""
Market Regime Detector
Hata #21: Market regime detection eksik - trend/range/volatile ayrımı yok
"""
import pandas as pd
import numpy as np
from typing import Dict, Tuple, Optional
from enum import Enum


class MarketRegime(str, Enum):
    STRONG_UPTREND = "strong_uptrend"
    WEAK_UPTREND = "weak_uptrend"
    RANGING = "ranging"
    WEAK_DOWNTREND = "weak_downtrend"
    STRONG_DOWNTREND = "strong_downtrend"
    HIGH_VOLATILITY = "high_volatility"
    CRASH = "crash"
    PARABOLIC = "parabolic"


class RegimeDetector:
    """
    Detects current market regime to adapt strategy selection.
    - Trending: momentum strategies work best
    - Ranging: mean reversion works best
    - High volatility: reduce size, wider stops
    - Crash: exit/short only
    """

    def detect(self, df: pd.DataFrame, btc_df: Optional[pd.DataFrame] = None) -> Dict:
        """
        Detect market regime from price data.

        Returns:
            Dict with regime, confidence, strategy_bias, risk_multiplier
        """
        if len(df) < 50:
            return {
                "regime": MarketRegime.RANGING,
                "confidence": 0.3,
                "strategy_bias": "neutral",
                "risk_multiplier": 0.8,
                "reason": "Insufficient data",
            }

        trend_score = self._calculate_trend_score(df)
        volatility_score = self._calculate_volatility_score(df)
        momentum_score = self._calculate_momentum_score(df)
        range_score = self._calculate_range_score(df)

        regime, confidence = self._classify_regime(
            trend_score, volatility_score, momentum_score, range_score
        )

        strategy_bias = self._get_strategy_bias(regime)
        risk_multiplier = self._get_risk_multiplier(regime)
        leverage_cap = self._get_leverage_cap(regime)

        return {
            "regime": regime.value,
            "confidence": round(confidence, 3),
            "strategy_bias": strategy_bias,
            "risk_multiplier": risk_multiplier,
            "leverage_cap": leverage_cap,
            "scores": {
                "trend": round(trend_score, 3),
                "volatility": round(volatility_score, 3),
                "momentum": round(momentum_score, 3),
                "range": round(range_score, 3),
            },
            "reason": self._describe_regime(regime, trend_score, volatility_score),
        }

    def _calculate_trend_score(self, df: pd.DataFrame) -> float:
        """How strong is the trend? 0 = no trend, 1 = strong trend."""
        close = df["close"]

        ema20 = close.ewm(span=20).mean().iloc[-1]
        ema50 = close.ewm(span=50).mean().iloc[-1] if len(df) >= 50 else ema20
        price = close.iloc[-1]

        # ADX approximation using EMA alignment
        alignment = 0
        if price > ema20:
            alignment += 1
        if price > ema50:
            alignment += 1
        if ema20 > ema50:
            alignment += 1

        # Slope of 20-period EMA
        ema20_series = close.ewm(span=20).mean()
        ema20_slope = (ema20_series.iloc[-1] - ema20_series.iloc[-10]) / ema20_series.iloc[-10] * 100
        slope_score = min(1.0, abs(ema20_slope) / 3.0)

        # Direction: positive = up, negative = down
        direction = 1 if ema20_slope > 0 else -1

        trend_strength = (alignment / 3) * 0.5 + slope_score * 0.5
        return trend_strength * direction  # Range: -1 to +1

    def _calculate_volatility_score(self, df: pd.DataFrame) -> float:
        """Normalized volatility (0 = low, 1 = extreme)."""
        atr = self._atr(df, 14)
        atr_pct = (atr / df["close"].iloc[-1]) * 100

        # Historical context
        atr_series = pd.Series(
            [self._atr(df.iloc[max(0, i-20):i+1], 14) for i in range(20, len(df))]
        )
        if len(atr_series) > 0:
            atr_hist_avg = atr_series.mean()
            rel_volatility = atr_pct / max(0.01, atr_hist_avg / df["close"].mean() * 100)
        else:
            rel_volatility = atr_pct / 2.0

        return min(1.0, rel_volatility / 3.0)  # Normalize to 0-1

    def _calculate_momentum_score(self, df: pd.DataFrame) -> float:
        """RSI-based momentum score (-1 to +1)."""
        delta = df["close"].diff()
        gain = delta.where(delta > 0, 0).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss.replace(0, 1e-10)
        rsi = (100 - (100 / (1 + rs))).iloc[-1]

        if pd.isna(rsi):
            return 0

        # Normalize RSI to -1..+1 (50 = neutral)
        return (rsi - 50) / 50

    def _calculate_range_score(self, df: pd.DataFrame) -> float:
        """How range-bound is the market? (0=trending, 1=pure range)."""
        recent = df.tail(30)
        price_range = recent["high"].max() - recent["low"].min()
        avg_price = recent["close"].mean()
        range_pct = price_range / avg_price * 100

        # If price is oscillating in a band
        close_std = recent["close"].std()
        close_mean = recent["close"].mean()
        cv = close_std / close_mean  # Coefficient of variation

        # Low CV + low ATR vs range = ranging market
        atr = self._atr(df, 14)
        atr_pct = atr / avg_price * 100
        range_score = 1 - min(1.0, atr_pct / (range_pct / 2 + 0.01))

        return max(0, min(1.0, range_score))

    def _classify_regime(
        self,
        trend: float,
        volatility: float,
        momentum: float,
        range_score: float,
    ) -> Tuple[MarketRegime, float]:
        """Classify regime from scores."""
        # Crash: very negative trend AND high volatility
        if trend < -0.7 and volatility > 0.8:
            return MarketRegime.CRASH, 0.90

        # Parabolic: very positive trend AND high volatility
        if trend > 0.7 and volatility > 0.8 and momentum > 0.5:
            return MarketRegime.PARABOLIC, 0.85

        # High volatility (no clear direction)
        if volatility > 0.75:
            return MarketRegime.HIGH_VOLATILITY, 0.80

        # Strong trends
        if trend > 0.6:
            return MarketRegime.STRONG_UPTREND, min(0.90, 0.6 + abs(trend) * 0.3)
        if trend < -0.6:
            return MarketRegime.STRONG_DOWNTREND, min(0.90, 0.6 + abs(trend) * 0.3)

        # Weak trends
        if trend > 0.2:
            return MarketRegime.WEAK_UPTREND, 0.65
        if trend < -0.2:
            return MarketRegime.WEAK_DOWNTREND, 0.65

        # Ranging
        return MarketRegime.RANGING, 0.5 + range_score * 0.4

    def _get_strategy_bias(self, regime: MarketRegime) -> str:
        biases = {
            MarketRegime.STRONG_UPTREND: "trend_following",
            MarketRegime.WEAK_UPTREND: "trend_following",
            MarketRegime.RANGING: "mean_reversion",
            MarketRegime.WEAK_DOWNTREND: "trend_following_short",
            MarketRegime.STRONG_DOWNTREND: "short_only",
            MarketRegime.HIGH_VOLATILITY: "reduce_size",
            MarketRegime.CRASH: "cash_or_short",
            MarketRegime.PARABOLIC: "momentum_caution",
        }
        return biases.get(regime, "neutral")

    def _get_risk_multiplier(self, regime: MarketRegime) -> float:
        multipliers = {
            MarketRegime.STRONG_UPTREND: 1.0,
            MarketRegime.WEAK_UPTREND: 0.85,
            MarketRegime.RANGING: 0.75,
            MarketRegime.WEAK_DOWNTREND: 0.60,
            MarketRegime.STRONG_DOWNTREND: 0.40,
            MarketRegime.HIGH_VOLATILITY: 0.50,
            MarketRegime.CRASH: 0.20,
            MarketRegime.PARABOLIC: 0.60,
        }
        return multipliers.get(regime, 0.70)

    def _get_leverage_cap(self, regime: MarketRegime) -> int:
        caps = {
            MarketRegime.STRONG_UPTREND: 5,
            MarketRegime.WEAK_UPTREND: 3,
            MarketRegime.RANGING: 2,
            MarketRegime.WEAK_DOWNTREND: 2,
            MarketRegime.STRONG_DOWNTREND: 2,
            MarketRegime.HIGH_VOLATILITY: 2,
            MarketRegime.CRASH: 1,
            MarketRegime.PARABOLIC: 2,
        }
        return caps.get(regime, 2)

    def _describe_regime(
        self, regime: MarketRegime, trend: float, volatility: float
    ) -> str:
        return (
            f"{regime.value} (trend={trend:+.2f}, vol={volatility:.2f})"
        )

    def _atr(self, df: pd.DataFrame, period: int) -> float:
        """Calculate ATR."""
        if len(df) < 2:
            return (df["high"].iloc[-1] - df["low"].iloc[-1]) if len(df) > 0 else 0
        high_low = df["high"] - df["low"]
        high_close = abs(df["high"] - df["close"].shift(1))
        low_close = abs(df["low"] - df["close"].shift(1))
        tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        return tr.rolling(period).mean().iloc[-1] if len(tr) >= period else tr.mean()
