"""
Trend Break Exit Manager
Hata #10c: Trend kırılınca çıkış mekanizması eksik
"""
import pandas as pd
import numpy as np
from typing import Dict, Tuple, Optional


class TrendBreakExitManager:
    """
    Exits positions when the underlying trend breaks.
    Uses EMA crossover, trendline break, and structure break.
    """

    def should_exit(
        self,
        position: Dict,
        df: pd.DataFrame,
        current_price: float,
    ) -> Tuple[bool, float, str]:
        """
        Check if trend has broken and position should be exited.
        Returns: (should_exit, confidence, reason)
        """
        side = position.get("side", "LONG")
        entry_price = position.get("entry_price", current_price)

        if len(df) < 50:
            return False, 0.0, "Insufficient data for trend analysis"

        signals = []
        signals.append(self._check_ema_break(df, side))
        signals.append(self._check_structure_break(df, side))
        signals.append(self._check_trendline_break(df, side, current_price))

        exit_signals = [(conf, reason) for flag, conf, reason in signals if flag]

        if not exit_signals:
            return False, 0.0, "Trend intact"

        if len(exit_signals) >= 2:
            max_conf = max(conf for conf, _ in exit_signals)
            combined_conf = min(0.90, max_conf + 0.10)
            reasons = " + ".join(r for _, r in exit_signals[:2])
            return True, combined_conf, f"Multiple trend breaks: {reasons}"

        conf, reason = exit_signals[0]
        if conf >= 0.75:
            return True, conf, reason

        return False, conf, f"Weak trend break: {reason}"

    def _check_ema_break(
        self, df: pd.DataFrame, side: str
    ) -> Tuple[bool, float, str]:
        """Check if price crosses below/above key EMA."""
        ema20 = df["close"].ewm(span=20).mean()
        ema50 = df["close"].ewm(span=50).mean() if len(df) >= 50 else ema20

        price = df["close"].iloc[-1]
        prev_price = df["close"].iloc[-2]
        ema20_curr = ema20.iloc[-1]
        ema50_curr = ema50.iloc[-1]
        ema20_prev = ema20.iloc[-2]

        if side == "LONG":
            # Price crosses below EMA20 (minor) or EMA50 (major)
            if prev_price > ema20_prev and price < ema20_curr:
                if price < ema50_curr:  # Also below EMA50 = strong signal
                    return True, 0.82, f"Price crossed below EMA20 and EMA50"
                return True, 0.68, f"Price crossed below EMA20 ({ema20_curr:.4f})"

        elif side == "SHORT":
            if prev_price < ema20_prev and price > ema20_curr:
                if price > ema50_curr:
                    return True, 0.82, f"Price crossed above EMA20 and EMA50"
                return True, 0.68, f"Price crossed above EMA20 ({ema20_curr:.4f})"

        return False, 0.0, ""

    def _check_structure_break(
        self, df: pd.DataFrame, side: str
    ) -> Tuple[bool, float, str]:
        """Check if market structure (swing highs/lows) has broken."""
        recent = df.tail(20)

        if side == "LONG":
            # Find recent swing low (support)
            swing_lows = []
            for i in range(2, len(recent) - 2):
                low = recent["low"].iloc[i]
                if low == recent["low"].iloc[i-2:i+3].min():
                    swing_lows.append(low)

            if len(swing_lows) >= 2:
                last_swing_low = swing_lows[-1]
                current_low = df["low"].iloc[-1]

                if current_low < last_swing_low:
                    pct_break = (last_swing_low - current_low) / last_swing_low * 100
                    conf = min(0.85, 0.65 + pct_break * 0.1)
                    return True, conf, f"Lower low: broke swing support {last_swing_low:.4f}"

        elif side == "SHORT":
            # Find recent swing high (resistance)
            swing_highs = []
            for i in range(2, len(recent) - 2):
                high = recent["high"].iloc[i]
                if high == recent["high"].iloc[i-2:i+3].max():
                    swing_highs.append(high)

            if len(swing_highs) >= 2:
                last_swing_high = swing_highs[-1]
                current_high = df["high"].iloc[-1]

                if current_high > last_swing_high:
                    pct_break = (current_high - last_swing_high) / last_swing_high * 100
                    conf = min(0.85, 0.65 + pct_break * 0.1)
                    return True, conf, f"Higher high: broke swing resistance {last_swing_high:.4f}"

        return False, 0.0, ""

    def _check_trendline_break(
        self, df: pd.DataFrame, side: str, current_price: float
    ) -> Tuple[bool, float, str]:
        """Simple linear regression trendline break detection."""
        if len(df) < 20:
            return False, 0.0, ""

        recent = df.tail(20)
        x = np.arange(len(recent))

        if side == "LONG":
            # Fit trendline to lows
            y = recent["low"].values
            slope, intercept = np.polyfit(x, y, 1)
            trendline_value = slope * len(recent) + intercept  # Current trendline level

            if slope < 0:  # Trendline itself is declining = downtrend
                return True, 0.65, f"Downward trendline detected (slope={slope:.4f})"

        elif side == "SHORT":
            y = recent["high"].values
            slope, intercept = np.polyfit(x, y, 1)
            trendline_value = slope * len(recent) + intercept

            if slope > 0:  # Trendline is rising = uptrend
                return True, 0.65, f"Upward trendline detected (slope={slope:.4f})"

        return False, 0.0, ""
