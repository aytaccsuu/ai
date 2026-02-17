"""
Portfolio Heat Manager
Hata #9b: Portfolio heat (total risk exposure) tracking eksik
"""
from typing import Dict, List, Optional, Tuple


class HeatManager:
    """
    Tracks total portfolio risk (heat) across all positions.
    Prevents over-leveraging and excessive risk accumulation.

    'Heat' = sum of (position_size × stop_distance) for all positions
    """

    def __init__(
        self,
        max_heat_pct: float = 6.0,       # Max 6% total heat
        max_position_heat_pct: float = 2.0,  # Max 2% per position
        max_open_positions: int = 5,
    ):
        self.max_heat_pct = max_heat_pct
        self.max_position_heat_pct = max_position_heat_pct
        self.max_open_positions = max_open_positions

    def calculate_position_heat(
        self,
        position_size_pct: float,    # % of capital
        entry_price: float,
        stop_loss: float,
        side: str = "LONG",
    ) -> float:
        """Calculate heat for a single position."""
        if side == "LONG":
            risk_pct = (entry_price - stop_loss) / entry_price * 100
        else:
            risk_pct = (stop_loss - entry_price) / entry_price * 100

        return position_size_pct * (risk_pct / 100)

    def get_total_heat(self, positions: List[Dict]) -> float:
        """Calculate total portfolio heat."""
        total_heat = 0
        for pos in positions:
            heat = self.calculate_position_heat(
                pos.get("size_pct", 0),
                pos.get("entry_price", 1),
                pos.get("stop_loss", pos.get("entry_price", 1) * 0.98),
                pos.get("side", "LONG"),
            )
            total_heat += heat
        return round(total_heat, 4)

    def can_add_position(
        self,
        new_size_pct: float,
        new_entry: float,
        new_stop: float,
        new_side: str,
        existing_positions: List[Dict],
    ) -> Tuple[bool, str, Dict]:
        """
        Check if adding a new position keeps heat within limits.
        Returns: (allowed, reason, heat_info)
        """
        if len(existing_positions) >= self.max_open_positions:
            return False, f"Max positions reached ({self.max_open_positions})", {}

        new_heat = self.calculate_position_heat(
            new_size_pct, new_entry, new_stop, new_side
        )
        current_heat = self.get_total_heat(existing_positions)
        projected_heat = current_heat + new_heat

        heat_info = {
            "new_position_heat_pct": round(new_heat * 100, 2),
            "current_total_heat_pct": round(current_heat * 100, 2),
            "projected_total_heat_pct": round(projected_heat * 100, 2),
            "max_heat_pct": self.max_heat_pct,
            "utilization_pct": round(projected_heat / (self.max_heat_pct / 100) * 100, 1),
        }

        if new_heat * 100 > self.max_position_heat_pct:
            return (
                False,
                f"Position heat too high: {new_heat*100:.2f}% > max {self.max_position_heat_pct}%",
                heat_info,
            )

        if projected_heat * 100 > self.max_heat_pct:
            return (
                False,
                f"Total heat limit exceeded: {projected_heat*100:.2f}% > max {self.max_heat_pct}%",
                heat_info,
            )

        return True, f"Heat OK: total={projected_heat*100:.2f}% / max={self.max_heat_pct}%", heat_info

    def get_heat_report(self, positions: List[Dict]) -> Dict:
        """Generate full heat report for all positions."""
        position_heats = []
        for pos in positions:
            heat = self.calculate_position_heat(
                pos.get("size_pct", 0),
                pos.get("entry_price", 1),
                pos.get("stop_loss", pos.get("entry_price", 1) * 0.98),
                pos.get("side", "LONG"),
            )
            position_heats.append({
                "symbol": pos.get("symbol", "?"),
                "heat_pct": round(heat * 100, 3),
                "size_pct": pos.get("size_pct", 0),
                "side": pos.get("side", "LONG"),
            })

        total_heat = sum(p["heat_pct"] for p in position_heats)
        heat_used_pct = total_heat / self.max_heat_pct * 100

        return {
            "total_heat_pct": round(total_heat, 3),
            "max_heat_pct": self.max_heat_pct,
            "heat_used_pct": round(heat_used_pct, 1),
            "remaining_heat_pct": round(self.max_heat_pct - total_heat, 3),
            "status": "DANGER" if heat_used_pct > 90 else "WARNING" if heat_used_pct > 70 else "OK",
            "position_count": len(positions),
            "positions": position_heats,
        }
