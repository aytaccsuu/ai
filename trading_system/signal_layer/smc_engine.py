"""
Smart Money Concepts (SMC) Engine
Hata #27: SMC weak - FVG, Break of Structure, Change of Character eksik
"""
import pandas as pd
import numpy as np
from typing import List, Dict, Tuple, Optional


class SMCEngine:
    """Smart Money Concepts: BOS, CHOCH, FVG, Liquidity Sweeps."""

    def __init__(self, swing_lookback: int = 5):
        self.swing_lookback = swing_lookback

    def analyze(self, df: pd.DataFrame) -> Dict:
        """Full SMC analysis."""
        if len(df) < 20:
            return {"signal": "HOLD", "confidence": 0.0, "reason": "Insufficient data"}

        current_price = df["close"].iloc[-1]

        swing_highs, swing_lows = self._find_swings(df)
        bos = self._detect_break_of_structure(df, swing_highs, swing_lows)
        choch = self._detect_change_of_character(df, swing_highs, swing_lows)
        fvgs = self._detect_fvg(df)
        liquidity_sweeps = self._detect_liquidity_sweep(df, swing_highs, swing_lows)

        signal, confidence, reason = self._determine_signal(
            current_price, bos, choch, fvgs, liquidity_sweeps
        )

        return {
            "signal": signal,
            "confidence": confidence,
            "reason": reason,
            "bos": bos,
            "choch": choch,
            "fvgs": fvgs[-3:],
            "liquidity_sweeps": liquidity_sweeps[-3:],
        }

    def _find_swings(self, df: pd.DataFrame) -> Tuple[List, List]:
        swing_highs = []
        swing_lows = []
        n = self.swing_lookback

        for i in range(n, len(df) - n):
            high = df["high"].iloc[i]
            low = df["low"].iloc[i]
            if high == df["high"].iloc[i - n:i + n + 1].max():
                swing_highs.append({"index": i, "price": high})
            if low == df["low"].iloc[i - n:i + n + 1].min():
                swing_lows.append({"index": i, "price": low})

        return swing_highs, swing_lows

    def _detect_break_of_structure(
        self, df: pd.DataFrame, swing_highs: List, swing_lows: List
    ) -> Optional[Dict]:
        if not swing_highs or not swing_lows:
            return None

        current = df["close"].iloc[-1]
        last_high = swing_highs[-1]["price"] if swing_highs else None
        last_low = swing_lows[-1]["price"] if swing_lows else None

        if last_high and current > last_high:
            return {"type": "BULLISH_BOS", "level": last_high, "price": current}
        if last_low and current < last_low:
            return {"type": "BEARISH_BOS", "level": last_low, "price": current}
        return None

    def _detect_change_of_character(
        self, df: pd.DataFrame, swing_highs: List, swing_lows: List
    ) -> Optional[Dict]:
        if len(swing_highs) < 2 or len(swing_lows) < 2:
            return None

        # CHOCH: In downtrend, price makes higher high (CHoCH bullish)
        if swing_highs[-1]["price"] > swing_highs[-2]["price"]:
            return {"type": "BULLISH_CHOCH", "level": swing_highs[-1]["price"]}

        # In uptrend, price makes lower low (CHoCH bearish)
        if swing_lows[-1]["price"] < swing_lows[-2]["price"]:
            return {"type": "BEARISH_CHOCH", "level": swing_lows[-1]["price"]}

        return None

    def _detect_fvg(self, df: pd.DataFrame) -> List[Dict]:
        fvgs = []
        for i in range(1, len(df) - 1):
            prev = df.iloc[i - 1]
            nxt = df.iloc[i + 1]

            # Bullish FVG
            if nxt["low"] > prev["high"]:
                fvgs.append({
                    "type": "BULLISH",
                    "top": nxt["low"],
                    "bottom": prev["high"],
                    "index": i,
                    "gap_pct": (nxt["low"] - prev["high"]) / prev["high"] * 100,
                })

            # Bearish FVG
            if nxt["high"] < prev["low"]:
                fvgs.append({
                    "type": "BEARISH",
                    "top": prev["low"],
                    "bottom": nxt["high"],
                    "index": i,
                    "gap_pct": (prev["low"] - nxt["high"]) / prev["low"] * 100,
                })

        return fvgs

    def _detect_liquidity_sweep(
        self, df: pd.DataFrame, swing_highs: List, swing_lows: List
    ) -> List[Dict]:
        sweeps = []
        current_high = df["high"].iloc[-1]
        current_low = df["low"].iloc[-1]
        current_close = df["close"].iloc[-1]

        for sh in swing_highs[-5:]:
            if current_high > sh["price"] and current_close < sh["price"]:
                sweeps.append({
                    "type": "BEARISH_SWEEP",
                    "level": sh["price"],
                    "note": "Swept highs, smart money selling",
                })

        for sl in swing_lows[-5:]:
            if current_low < sl["price"] and current_close > sl["price"]:
                sweeps.append({
                    "type": "BULLISH_SWEEP",
                    "level": sl["price"],
                    "note": "Swept lows, smart money buying",
                })

        return sweeps

    def _determine_signal(
        self,
        price: float,
        bos: Optional[Dict],
        choch: Optional[Dict],
        fvgs: List[Dict],
        sweeps: List[Dict],
    ) -> Tuple[str, float, str]:
        # Liquidity sweep is highest priority (smart money entry)
        if sweeps:
            latest_sweep = sweeps[-1]
            if latest_sweep["type"] == "BULLISH_SWEEP":
                return "BUY", 0.88, f"Bullish liquidity sweep - SM buying"
            elif latest_sweep["type"] == "BEARISH_SWEEP":
                return "SELL", 0.88, f"Bearish liquidity sweep - SM selling"

        # BOS = trend confirmation
        if bos:
            if bos["type"] == "BULLISH_BOS":
                return "BUY", 0.80, f"Bullish Break of Structure at {bos['level']:.4f}"
            elif bos["type"] == "BEARISH_BOS":
                return "SELL", 0.80, f"Bearish Break of Structure at {bos['level']:.4f}"

        # CHoCH = trend reversal
        if choch:
            if choch["type"] == "BULLISH_CHOCH":
                return "BUY", 0.75, f"Change of Character - Bullish reversal"
            elif choch["type"] == "BEARISH_CHOCH":
                return "SELL", 0.75, f"Change of Character - Bearish reversal"

        # FVG fill
        for fvg in reversed(fvgs[-5:]):
            tol = price * 0.003
            if fvg["bottom"] - tol <= price <= fvg["top"] + tol:
                if fvg["type"] == "BULLISH":
                    return "BUY", 0.72, f"Price in Bullish FVG (gap={fvg['gap_pct']:.2f}%)"
                else:
                    return "SELL", 0.72, f"Price in Bearish FVG (gap={fvg['gap_pct']:.2f}%)"

        return "HOLD", 0.0, "No SMC signal"
