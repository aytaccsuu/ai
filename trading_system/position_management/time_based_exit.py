"""
Time-Based Exit Manager
Hata #10d: Time-based exit yok - pozisyon sonsuz açık kalabilir
"""
from datetime import datetime, timedelta
from typing import Dict, Tuple, Optional


class TimeBasedExitManager:
    """
    Exits positions based on time rules:
    - Max hold time
    - Overnight risk
    - Weekend risk
    - Low-performance time exit
    """

    def __init__(
        self,
        max_hold_hours: float = 48.0,        # Max 48h hold
        min_profit_after_hours: float = 4.0,  # Must be profitable after 4h
        min_profit_pct: float = 0.3,          # Min 0.3% profit after time_check
        avoid_weekend: bool = True,
        avoid_major_events: bool = True,
    ):
        self.max_hold_hours = max_hold_hours
        self.min_profit_after_hours = min_profit_after_hours
        self.min_profit_pct = min_profit_pct
        self.avoid_weekend = avoid_weekend
        self.avoid_major_events = avoid_major_events

    def should_exit(
        self,
        position: Dict,
        current_price: float,
        now: Optional[datetime] = None,
    ) -> Tuple[bool, float, str]:
        """
        Check if time-based exit rules trigger.
        Returns: (should_exit, confidence, reason)
        """
        if now is None:
            now = datetime.utcnow()

        entry_time = position.get("entry_time")
        if entry_time is None:
            return False, 0.0, "No entry time recorded"

        if isinstance(entry_time, str):
            try:
                entry_time = datetime.fromisoformat(entry_time.replace("Z", ""))
            except Exception:
                return False, 0.0, "Invalid entry time format"

        side = position.get("side", "LONG")
        entry_price = position.get("entry_price", current_price)
        hold_hours = (now - entry_time).total_seconds() / 3600

        pnl_pct = (current_price - entry_price) / entry_price * 100
        if side == "SHORT":
            pnl_pct = -pnl_pct

        # 1. Max hold time exceeded
        if hold_hours >= self.max_hold_hours:
            return (
                True,
                0.90,
                f"Max hold time exceeded: {hold_hours:.1f}h >= {self.max_hold_hours}h",
            )

        # 2. Low performance after minimum hold time
        if hold_hours >= self.min_profit_after_hours and pnl_pct < self.min_profit_pct:
            if pnl_pct <= 0:
                return (
                    True,
                    0.80,
                    f"Position flat/losing after {hold_hours:.1f}h (PnL={pnl_pct:.2f}%)",
                )
            elif pnl_pct < self.min_profit_pct:
                return (
                    True,
                    0.65,
                    f"Low profit after {hold_hours:.1f}h (PnL={pnl_pct:.2f}% < {self.min_profit_pct}%)",
                )

        # 3. Approaching weekend (Friday 21:00 UTC - avoid weekend gap risk)
        if self.avoid_weekend:
            weekend_check, weekend_reason = self._check_weekend_risk(now, pnl_pct)
            if weekend_check:
                return True, 0.75, weekend_reason

        # 4. Approaching high-volatility open (Monday 00:00 UTC)
        if self.avoid_major_events:
            open_check, open_reason = self._check_market_open_risk(now, pnl_pct)
            if open_check:
                return True, 0.70, open_reason

        return False, 0.0, f"Hold time OK ({hold_hours:.1f}h, PnL={pnl_pct:.2f}%)"

    def _check_weekend_risk(
        self, now: datetime, pnl_pct: float
    ) -> Tuple[bool, str]:
        """Close positions before weekend if in profit."""
        # Friday = weekday 4, Saturday = 5, Sunday = 6
        if now.weekday() == 4 and now.hour >= 20:
            if pnl_pct > 0:
                return True, f"Closing before weekend (Fri {now.hour}:00 UTC, PnL={pnl_pct:.2f}%)"
            elif pnl_pct > -0.5:
                return True, f"Closing flat position before weekend gap risk"

        if now.weekday() in (5, 6):
            return True, f"Weekend position - closing to avoid gap risk"

        return False, ""

    def _check_market_open_risk(
        self, now: datetime, pnl_pct: float
    ) -> Tuple[bool, str]:
        """Close before high-risk times (major market opens)."""
        # Monday open (00:00 UTC) - crypto can gap significantly
        if now.weekday() == 0 and now.hour < 2:
            return True, "Monday open - closing to avoid gap risk"

        return False, ""

    def get_time_stats(self, position: Dict, now: Optional[datetime] = None) -> Dict:
        """Get timing statistics for a position."""
        if now is None:
            now = datetime.utcnow()

        entry_time = position.get("entry_time")
        if not entry_time:
            return {"hold_hours": 0, "max_hold_hours": self.max_hold_hours}

        if isinstance(entry_time, str):
            entry_time = datetime.fromisoformat(entry_time.replace("Z", ""))

        hold_hours = (now - entry_time).total_seconds() / 3600
        remaining_hours = max(0, self.max_hold_hours - hold_hours)

        return {
            "hold_hours": round(hold_hours, 2),
            "max_hold_hours": self.max_hold_hours,
            "remaining_hours": round(remaining_hours, 2),
            "time_used_pct": round(hold_hours / self.max_hold_hours * 100, 1),
        }
