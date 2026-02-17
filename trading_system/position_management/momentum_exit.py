"""
Momentum-Based Exit Manager
Hata #10b: Exit signals yok - sadece stop-loss var, momentum reversal çıkışı eksik
"""
import pandas as pd
import numpy as np
from typing import Dict, Tuple, Optional


class MomentumExitManager:
    """
    Detects momentum reversal for early exits before stop-loss hits.
    Uses RSI divergence, MACD cross, volume reversal, price action.
    """

    def should_exit(
        self,
        position: Dict,
        df: pd.DataFrame,
        current_price: float,
    ) -> Tuple[bool, float, str]:
        """
        Check if position should be exited based on momentum reversal.

        Returns: (should_exit, confidence, reason)
        """
        side = position.get("side", "LONG")
        entry_price = position.get("entry_price", current_price)
        pnl_pct = (current_price - entry_price) / entry_price * 100
        if side == "SHORT":
            pnl_pct = -pnl_pct

        if len(df) < 14:
            return False, 0.0, "Insufficient data"

        signals = []
        signals.append(self._check_rsi_overbought_oversold(df, side))
        signals.append(self._check_macd_cross(df, side))
        signals.append(self._check_volume_reversal(df, side))
        signals.append(self._check_bearish_candle_pattern(df, side))

        # Filter for exit signals
        exit_signals = [(conf, reason) for exit_flag, conf, reason in signals if exit_flag]

        if not exit_signals:
            return False, 0.0, "No exit signals"

        # Only exit if in profit (don't add to losers' exits here)
        if pnl_pct < 0.5:
            return False, 0.0, f"Exit signals present but position not in profit ({pnl_pct:.2f}%)"

        # Aggregate
        max_conf = max(conf for conf, _ in exit_signals)
        reasons = " + ".join(r for _, r in exit_signals[:2])

        # Need strong signal to exit early
        if max_conf >= 0.75:
            return True, max_conf, f"Momentum exit: {reasons}"
        elif len(exit_signals) >= 2 and max_conf >= 0.60:
            return True, 0.72, f"Multiple exit signals: {reasons}"

        return False, max_conf, f"Weak exit signal: {reasons}"

    def _check_rsi_overbought_oversold(
        self, df: pd.DataFrame, side: str
    ) -> Tuple[bool, float, str]:
        """Exit LONG when RSI overbought, SHORT when oversold."""
        delta = df["close"].diff()
        gain = delta.where(delta > 0, 0).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss.replace(0, 1e-10)
        rsi = (100 - (100 / (1 + rs))).iloc[-1]

        if pd.isna(rsi):
            return False, 0.0, ""

        if side == "LONG" and rsi > 80:
            return True, 0.80, f"RSI extremely overbought ({rsi:.1f})"
        elif side == "LONG" and rsi > 75:
            return True, 0.65, f"RSI overbought ({rsi:.1f})"
        elif side == "SHORT" and rsi < 20:
            return True, 0.80, f"RSI extremely oversold ({rsi:.1f})"
        elif side == "SHORT" and rsi < 25:
            return True, 0.65, f"RSI oversold ({rsi:.1f})"

        return False, 0.0, ""

    def _check_macd_cross(
        self, df: pd.DataFrame, side: str
    ) -> Tuple[bool, float, str]:
        """Exit on MACD signal line crossover."""
        if len(df) < 35:
            return False, 0.0, ""

        ema12 = df["close"].ewm(span=12).mean()
        ema26 = df["close"].ewm(span=26).mean()
        macd = ema12 - ema26
        signal = macd.ewm(span=9).mean()

        curr_macd = macd.iloc[-1]
        curr_sig = signal.iloc[-1]
        prev_macd = macd.iloc[-2]
        prev_sig = signal.iloc[-2]

        if pd.isna(curr_macd) or pd.isna(curr_sig):
            return False, 0.0, ""

        # MACD crosses below signal for LONG exit
        if side == "LONG" and curr_macd < curr_sig and prev_macd >= prev_sig:
            return True, 0.75, "MACD bearish crossover"

        # MACD crosses above signal for SHORT exit
        if side == "SHORT" and curr_macd > curr_sig and prev_macd <= prev_sig:
            return True, 0.75, "MACD bullish crossover"

        return False, 0.0, ""

    def _check_volume_reversal(
        self, df: pd.DataFrame, side: str
    ) -> Tuple[bool, float, str]:
        """Exit when volume spike contradicts position direction."""
        if len(df) < 20:
            return False, 0.0, ""

        vol_sma = df["volume"].rolling(20).mean().iloc[-1]
        curr_vol = df["volume"].iloc[-1]
        vol_ratio = curr_vol / vol_sma if vol_sma > 0 else 1.0

        if vol_ratio < 2.0:
            return False, 0.0, ""

        curr_candle_bearish = df["close"].iloc[-1] < df["open"].iloc[-1]
        curr_candle_bullish = df["close"].iloc[-1] > df["open"].iloc[-1]

        if side == "LONG" and curr_candle_bearish:
            return True, 0.70, f"High-volume bearish reversal ({vol_ratio:.1f}x)"
        elif side == "SHORT" and curr_candle_bullish:
            return True, 0.70, f"High-volume bullish reversal ({vol_ratio:.1f}x)"

        return False, 0.0, ""

    def _check_bearish_candle_pattern(
        self, df: pd.DataFrame, side: str
    ) -> Tuple[bool, float, str]:
        """Check for strong reversal candles."""
        c = df.iloc[-1]
        p = df.iloc[-2] if len(df) >= 2 else c

        body = abs(c["close"] - c["open"])
        upper_wick = c["high"] - max(c["open"], c["close"])
        lower_wick = min(c["open"], c["close"]) - c["low"]

        # Shooting star (bearish) for LONG exit
        if side == "LONG":
            if upper_wick > body * 2 and lower_wick < body * 0.5:
                return True, 0.70, "Shooting star pattern"
            # Bearish engulfing
            prev_green = p["close"] > p["open"]
            curr_red = c["close"] < c["open"]
            if prev_green and curr_red and c["open"] > p["close"] and c["close"] < p["open"]:
                return True, 0.80, "Bearish engulfing pattern"

        # Hammer (bullish) for SHORT exit
        if side == "SHORT":
            if lower_wick > body * 2 and upper_wick < body * 0.5:
                return True, 0.70, "Hammer pattern"
            # Bullish engulfing
            prev_red = p["close"] < p["open"]
            curr_green = c["close"] > c["open"]
            if prev_red and curr_green and c["open"] < p["close"] and c["close"] > p["open"]:
                return True, 0.80, "Bullish engulfing pattern"

        return False, 0.0, ""
