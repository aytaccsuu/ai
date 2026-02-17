"""
Multi-Timeframe Analysis Engine
Hata #13: Multi-timeframe analysis weak ve inconsistent
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional


class MultiTimeframeEngine:
    """Multi-timeframe analysis with weighted confluence scoring."""

    # Timeframe weights (daily matters most)
    TF_WEIGHTS = {
        "daily": 0.40,
        "4h": 0.30,
        "1h": 0.20,
        "15m": 0.10,
    }

    def analyze(self, timeframe_data: Dict[str, pd.DataFrame]) -> Dict:
        """
        Analyze multiple timeframes and return confluence signal.
        timeframe_data: dict of {tf_name: dataframe}
        """
        tf_signals = {}
        for tf, df in timeframe_data.items():
            if df is not None and len(df) >= 20:
                tf_signals[tf] = self._analyze_single_tf(df, tf)

        if not tf_signals:
            return {"signal": "HOLD", "confidence": 0.0, "reason": "No timeframe data"}

        weighted_score, confluence = self._calculate_confluence(tf_signals)
        signal, confidence, reason = self._determine_final_signal(
            weighted_score, confluence, tf_signals
        )

        return {
            "signal": signal,
            "confidence": confidence,
            "reason": reason,
            "confluence": round(confluence, 2),
            "tf_signals": tf_signals,
            "weighted_score": round(weighted_score, 3),
        }

    def _analyze_single_tf(self, df: pd.DataFrame, tf: str) -> Dict:
        """Analyze a single timeframe."""
        close = df["close"]
        price = close.iloc[-1]

        # EMA analysis
        ema_20 = close.ewm(span=20).mean().iloc[-1]
        ema_50 = close.ewm(span=50).mean().iloc[-1] if len(df) >= 50 else ema_20
        ema_200 = close.ewm(span=200).mean().iloc[-1] if len(df) >= 200 else ema_50

        # RSI
        delta = close.diff()
        gain = delta.where(delta > 0, 0).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss.replace(0, 1e-10)
        rsi = (100 - (100 / (1 + rs))).iloc[-1]

        # Trend determination
        trend_score = 0
        if price > ema_200:
            trend_score += 1
        if price > ema_50:
            trend_score += 1
        if price > ema_20:
            trend_score += 1
        if ema_20 > ema_50:
            trend_score += 1

        if trend_score >= 3:
            trend = "BULLISH"
            signal = "BUY"
            tf_confidence = 0.5 + (trend_score - 3) * 0.15
        elif trend_score <= 1:
            trend = "BEARISH"
            signal = "SELL"
            tf_confidence = 0.5 + (1 - trend_score) * 0.15
        else:
            trend = "NEUTRAL"
            signal = "HOLD"
            tf_confidence = 0.3

        # RSI adjustment
        if rsi < 30 and signal == "BUY":
            tf_confidence = min(0.90, tf_confidence + 0.10)
        elif rsi > 70 and signal == "SELL":
            tf_confidence = min(0.90, tf_confidence + 0.10)
        elif rsi > 70 and signal == "BUY":
            tf_confidence = max(0.3, tf_confidence - 0.15)

        return {
            "signal": signal,
            "confidence": round(tf_confidence, 3),
            "trend": trend,
            "rsi": round(rsi, 1) if not pd.isna(rsi) else 50.0,
            "price_vs_ema20": round((price - ema_20) / ema_20 * 100, 2),
            "trend_score": trend_score,
        }

    def _calculate_confluence(
        self, tf_signals: Dict[str, Dict]
    ) -> Tuple[float, float]:
        """Calculate weighted confluence score."""
        total_weight = 0
        weighted_score = 0
        bullish_count = 0
        bearish_count = 0
        total = len(tf_signals)

        for tf, sig in tf_signals.items():
            weight = self.TF_WEIGHTS.get(tf, 0.10)
            total_weight += weight

            if sig["signal"] == "BUY":
                weighted_score += weight * sig["confidence"]
                bullish_count += 1
            elif sig["signal"] == "SELL":
                weighted_score -= weight * sig["confidence"]
                bearish_count += 1

        if total_weight > 0:
            weighted_score /= total_weight

        # Confluence = how many TFs agree
        max_agree = max(bullish_count, bearish_count)
        confluence = max_agree / total if total > 0 else 0

        return weighted_score, confluence

    def _determine_final_signal(
        self,
        weighted_score: float,
        confluence: float,
        tf_signals: Dict,
    ) -> Tuple[str, float, str]:
        # Need at least 60% confluence
        if confluence < 0.5:
            return "HOLD", 0.3, f"Conflicting timeframes (confluence={confluence:.0%})"

        if weighted_score > 0.15:
            confidence = min(0.95, 0.5 + confluence * 0.4 + abs(weighted_score) * 0.3)
            if confluence >= 1.0:
                reason = "Perfect MTF confluence - all timeframes bullish"
            elif confluence >= 0.75:
                reason = f"Strong MTF confluence - {confluence:.0%} bullish"
            else:
                reason = f"MTF bullish bias (confluence={confluence:.0%})"
            return "BUY", confidence, reason

        elif weighted_score < -0.15:
            confidence = min(0.95, 0.5 + confluence * 0.4 + abs(weighted_score) * 0.3)
            if confluence >= 1.0:
                reason = "Perfect MTF confluence - all timeframes bearish"
            elif confluence >= 0.75:
                reason = f"Strong MTF confluence - {confluence:.0%} bearish"
            else:
                reason = f"MTF bearish bias (confluence={confluence:.0%})"
            return "SELL", confidence, reason

        return "HOLD", 0.35, f"Weak MTF signal (score={weighted_score:.2f})"
