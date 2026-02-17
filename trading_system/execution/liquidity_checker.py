"""
Liquidity Checker
Hata #16: Liquidity check eksik - düşük likidite sembollerde order fill problemi
"""
import pandas as pd
import numpy as np
from typing import Dict, Tuple, Optional, List


class LiquidityChecker:
    """
    Checks market liquidity before placing orders.
    Prevents entering illiquid markets with wide spreads.
    """

    def __init__(
        self,
        min_24h_volume_usdt: float = 500_000,    # Min $500K daily volume
        max_spread_pct: float = 0.15,             # Max 0.15% spread
        max_slippage_pct: float = 0.20,           # Max 0.20% expected slippage
        min_order_book_depth_usdt: float = 10_000,  # Min $10K depth in 1%
    ):
        self.min_24h_volume_usdt = min_24h_volume_usdt
        self.max_spread_pct = max_spread_pct
        self.max_slippage_pct = max_slippage_pct
        self.min_order_book_depth_usdt = min_order_book_depth_usdt

    def check(
        self,
        symbol: str,
        order_size_usdt: float,
        order_book: Optional[Dict] = None,
        volume_24h: Optional[float] = None,
        df: Optional[pd.DataFrame] = None,
    ) -> Dict:
        """
        Full liquidity check before order placement.

        Returns: Dict with allowed, confidence, issues, estimated_slippage
        """
        issues = []
        warnings = []

        # 1. Volume check
        if volume_24h is not None:
            vol_check, vol_msg = self._check_volume(volume_24h, order_size_usdt)
            if not vol_check:
                issues.append(vol_msg)
            elif "WARNING" in vol_msg:
                warnings.append(vol_msg)

        # 2. Order book check
        spread_pct = None
        estimated_slippage = 0.0
        if order_book:
            spread_pct, bid_depth, ask_depth = self._analyze_order_book(order_book)
            spread_check = spread_pct <= self.max_spread_pct
            if not spread_check:
                issues.append(f"Spread too wide: {spread_pct:.3f}% > {self.max_spread_pct}%")

            slippage = self._estimate_slippage(order_book, order_size_usdt)
            estimated_slippage = slippage
            if slippage > self.max_slippage_pct:
                issues.append(f"High slippage: {slippage:.3f}% > {self.max_slippage_pct}%")

            relevant_depth = ask_depth if order_book.get("side", "BUY") == "BUY" else bid_depth
            if relevant_depth < self.min_order_book_depth_usdt:
                warnings.append(f"Shallow order book: ${relevant_depth:.0f} depth in 1%")

        # 3. Volatility liquidity check from OHLCV
        if df is not None and len(df) >= 20:
            vol_liquidity = self._check_price_impact(df, order_size_usdt)
            if not vol_liquidity:
                warnings.append(f"Order size may cause significant price impact")

        allowed = len(issues) == 0
        confidence = 1.0 - len(issues) * 0.3 - len(warnings) * 0.1
        confidence = max(0.0, min(1.0, confidence))

        return {
            "allowed": allowed,
            "confidence": round(confidence, 3),
            "issues": issues,
            "warnings": warnings,
            "spread_pct": round(spread_pct, 4) if spread_pct else None,
            "estimated_slippage_pct": round(estimated_slippage, 4),
            "reason": ", ".join(issues) if issues else "Liquidity OK",
        }

    def _check_volume(
        self, volume_24h: float, order_size: float
    ) -> Tuple[bool, str]:
        """Volume must be high enough and order must be small relative to volume."""
        if volume_24h < self.min_24h_volume_usdt:
            return False, f"Low volume: ${volume_24h:,.0f} < min ${self.min_24h_volume_usdt:,.0f}"

        # Order should be < 1% of daily volume
        order_pct = order_size / volume_24h * 100
        if order_pct > 1.0:
            return False, f"Order too large: {order_pct:.2f}% of daily volume"
        elif order_pct > 0.3:
            return True, f"WARNING: Order is {order_pct:.2f}% of daily volume"

        return True, "Volume OK"

    def _analyze_order_book(
        self, order_book: Dict
    ) -> Tuple[float, float, float]:
        """Analyze order book for spread and depth."""
        bids = order_book.get("bids", [])
        asks = order_book.get("asks", [])

        if not bids or not asks:
            return 0.5, 0, 0  # Assume bad spread if no data

        best_bid = float(bids[0][0]) if bids else 0
        best_ask = float(asks[0][0]) if asks else 0

        if best_bid > 0 and best_ask > 0:
            spread_pct = (best_ask - best_bid) / best_bid * 100
        else:
            spread_pct = 0.5

        mid_price = (best_bid + best_ask) / 2
        depth_pct = 0.01  # 1% depth

        bid_depth = sum(
            float(b[0]) * float(b[1])
            for b in bids
            if float(b[0]) >= mid_price * (1 - depth_pct)
        )
        ask_depth = sum(
            float(a[0]) * float(a[1])
            for a in asks
            if float(a[0]) <= mid_price * (1 + depth_pct)
        )

        return spread_pct, bid_depth, ask_depth

    def _estimate_slippage(
        self, order_book: Dict, order_size_usdt: float
    ) -> float:
        """Estimate slippage for a given order size."""
        side = order_book.get("side", "BUY")
        levels = order_book.get("asks" if side == "BUY" else "bids", [])

        if not levels:
            return self.max_slippage_pct

        best_price = float(levels[0][0])
        filled_usdt = 0
        weighted_price = 0

        for level in levels:
            price = float(level[0])
            qty = float(level[1])
            level_usdt = price * qty

            if filled_usdt >= order_size_usdt:
                break

            fill_this_level = min(level_usdt, order_size_usdt - filled_usdt)
            weighted_price += price * fill_this_level
            filled_usdt += fill_this_level

        if filled_usdt > 0:
            avg_fill_price = weighted_price / filled_usdt
            slippage = abs(avg_fill_price - best_price) / best_price * 100
        else:
            slippage = self.max_slippage_pct

        return slippage

    def _check_price_impact(
        self, df: pd.DataFrame, order_size_usdt: float
    ) -> bool:
        """Check if order size is large relative to average candle volume."""
        avg_candle_vol_usdt = (df["volume"] * df["close"]).tail(20).mean()
        impact_pct = order_size_usdt / avg_candle_vol_usdt * 100
        return impact_pct < 5.0  # Order should be < 5% of avg candle volume

    def is_liquid_enough(
        self, symbol: str, volume_24h: float, order_size_usdt: float
    ) -> Tuple[bool, str]:
        """Quick check - is symbol liquid enough?"""
        if volume_24h < self.min_24h_volume_usdt:
            return False, f"Insufficient liquidity for {symbol}"
        if order_size_usdt > volume_24h * 0.01:
            return False, f"Order too large relative to volume"
        return True, "Liquid"
