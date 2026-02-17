"""
Tiered Exit Manager (Partial Take-Profit)
Hata #11: Partial take-profit (tiered exit) tamamen eksik
"""
from typing import Dict, List, Optional, Tuple


class TieredExitManager:
    """
    Manages tiered (partial) exits to lock in profits
    while letting remaining position run.

    Example tiers for a $1000 LONG position:
    - Tier 1: Close 30% at +1.5% → lock $4.5
    - Tier 2: Close 30% at +3.0% → lock $9.0
    - Tier 3: Close remaining at +5.0% or trailing
    """

    DEFAULT_TIERS = [
        {"target_pct": 1.5, "close_pct": 0.30, "label": "T1"},
        {"target_pct": 3.0, "close_pct": 0.30, "label": "T2"},
        {"target_pct": 5.0, "close_pct": 0.40, "label": "T3"},
    ]

    AGGRESSIVE_TIERS = [
        {"target_pct": 2.0, "close_pct": 0.25, "label": "T1"},
        {"target_pct": 4.0, "close_pct": 0.35, "label": "T2"},
        {"target_pct": 8.0, "close_pct": 0.40, "label": "T3"},
    ]

    CONSERVATIVE_TIERS = [
        {"target_pct": 1.0, "close_pct": 0.40, "label": "T1"},
        {"target_pct": 2.0, "close_pct": 0.40, "label": "T2"},
        {"target_pct": 3.5, "close_pct": 0.20, "label": "T3"},
    ]

    def __init__(self, mode: str = "default"):
        if mode == "aggressive":
            self.tiers = self.AGGRESSIVE_TIERS
        elif mode == "conservative":
            self.tiers = self.CONSERVATIVE_TIERS
        else:
            self.tiers = self.DEFAULT_TIERS

    def check_exits(
        self,
        position: Dict,
        current_price: float,
    ) -> List[Dict]:
        """
        Check if any tier targets have been hit.

        Returns list of exit actions to execute.
        """
        side = position.get("side", "LONG")
        entry_price = position["entry_price"]
        remaining_size = position.get("remaining_size", position.get("size", 1.0))
        executed_tiers = position.get("executed_tiers", [])
        actions = []

        for tier in self.tiers:
            if tier["label"] in executed_tiers:
                continue

            # Calculate current profit %
            if side == "LONG":
                profit_pct = (current_price - entry_price) / entry_price * 100
            else:
                profit_pct = (entry_price - current_price) / entry_price * 100

            if profit_pct >= tier["target_pct"]:
                close_size = remaining_size * tier["close_pct"]
                remaining_after = remaining_size - close_size

                actions.append({
                    "tier": tier["label"],
                    "action": "PARTIAL_CLOSE",
                    "close_pct": tier["close_pct"],
                    "close_size": round(close_size, 6),
                    "remaining_size": round(remaining_after, 6),
                    "profit_pct": round(profit_pct, 2),
                    "target_pct": tier["target_pct"],
                    "price": current_price,
                    "reason": f"Tier {tier['label']} target reached: +{profit_pct:.2f}% >= +{tier['target_pct']}%",
                })

        return actions

    def get_take_profit_prices(
        self,
        side: str,
        entry_price: float,
    ) -> List[Dict]:
        """Get all TP price levels for a position."""
        levels = []
        for tier in self.tiers:
            if side == "LONG":
                tp_price = entry_price * (1 + tier["target_pct"] / 100)
            else:
                tp_price = entry_price * (1 - tier["target_pct"] / 100)

            levels.append({
                "tier": tier["label"],
                "price": round(tp_price, 6),
                "target_pct": tier["target_pct"],
                "close_pct": tier["close_pct"],
            })
        return levels

    def calculate_expected_value(
        self,
        entry_price: float,
        side: str,
        position_size: float,
    ) -> Dict:
        """Calculate expected locked profit from tier system."""
        total_expected = 0
        breakdown = []

        remaining = position_size
        for tier in self.tiers:
            close_amount = remaining * tier["close_pct"]
            if side == "LONG":
                profit = close_amount * (tier["target_pct"] / 100)
            else:
                profit = close_amount * (tier["target_pct"] / 100)

            total_expected += profit
            breakdown.append({
                "tier": tier["label"],
                "close_size": round(close_amount, 4),
                "expected_profit": round(profit, 4),
                "target_pct": tier["target_pct"],
            })
            remaining -= close_amount

        return {
            "total_expected_profit": round(total_expected, 4),
            "breakdown": breakdown,
        }
