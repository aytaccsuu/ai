"""
Gap Risk Manager
Hata #17: Gap risk (hafta sonu, major event) yönetimi eksik
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, Tuple, List, Optional


# Known high-risk crypto events (dates should be updated)
HIGH_RISK_EVENTS = [
    {"name": "Bitcoin Halving", "typical_month": 4, "every_4_years": True},
    {"name": "FOMC Meeting", "monthly": True, "days": [15, 16, 17]},
    {"name": "US CPI Release", "monthly": True, "day_of_month": 10},
]


class GapRiskManager:
    """
    Assesses gap risk before entering positions.
    Manages exposure during high-risk periods.
    """

    def __init__(
        self,
        max_gap_risk_score: float = 70.0,   # 0-100, block above this
        weekend_risk_multiplier: float = 2.0,
        position_reduction_pct: float = 0.50,  # Reduce size by 50% in high risk
    ):
        self.max_gap_risk_score = max_gap_risk_score
        self.weekend_risk_multiplier = weekend_risk_multiplier
        self.position_reduction_pct = position_reduction_pct

    def assess(
        self,
        now: Optional[datetime] = None,
        df: Optional[pd.DataFrame] = None,
        upcoming_events: Optional[List[Dict]] = None,
    ) -> Dict:
        """
        Assess current gap risk level.
        Returns: Dict with risk_score, allowed, size_multiplier, reason
        """
        if now is None:
            now = datetime.utcnow()

        risk_score = 0
        risk_factors = []

        # 1. Time of week
        time_risk, time_reason = self._check_time_risk(now)
        risk_score += time_risk
        if time_reason:
            risk_factors.append(time_reason)

        # 2. Historical gap analysis from OHLCV
        if df is not None and len(df) >= 10:
            hist_risk, hist_reason = self._check_historical_gaps(df)
            risk_score += hist_risk
            if hist_reason:
                risk_factors.append(hist_reason)

        # 3. Upcoming events
        if upcoming_events:
            event_risk, event_reason = self._check_upcoming_events(upcoming_events, now)
            risk_score += event_risk
            if event_reason:
                risk_factors.append(event_reason)

        # Determine size multiplier
        if risk_score >= self.max_gap_risk_score:
            allowed = False
            size_multiplier = 0.0
            decision = "BLOCK"
        elif risk_score >= 50:
            allowed = True
            size_multiplier = self.position_reduction_pct
            decision = "REDUCE"
        elif risk_score >= 30:
            allowed = True
            size_multiplier = 0.75
            decision = "CAUTION"
        else:
            allowed = True
            size_multiplier = 1.0
            decision = "OK"

        return {
            "allowed": allowed,
            "decision": decision,
            "risk_score": round(risk_score, 1),
            "size_multiplier": size_multiplier,
            "risk_factors": risk_factors,
            "reason": f"Gap risk={risk_score:.0f}/100 ({decision}): {'; '.join(risk_factors[:2]) or 'Normal'}",
        }

    def _check_time_risk(self, now: datetime) -> Tuple[float, str]:
        """Check time-based gap risk."""
        weekday = now.weekday()  # 0=Mon, 6=Sun
        hour = now.hour

        risk = 0
        reason = ""

        # Weekend
        if weekday == 5:  # Saturday
            risk = 60
            reason = f"Weekend (Saturday) - high gap risk"
        elif weekday == 6:  # Sunday
            risk = 70
            reason = f"Weekend (Sunday) - high gap risk"
        elif weekday == 4 and hour >= 20:  # Friday night
            risk = 50
            reason = f"Friday night - approaching weekend"
        elif weekday == 0 and hour < 4:  # Monday early
            risk = 40
            reason = f"Monday open - potential weekend gap"

        # Late night (low liquidity)
        elif hour in range(0, 4):
            risk += 15
            reason = f"Low liquidity hours (UTC {hour}:00)"

        return risk, reason

    def _check_historical_gaps(self, df: pd.DataFrame) -> Tuple[float, str]:
        """Check if this asset is prone to gaps."""
        opens = df["open"].values[1:]
        prev_closes = df["close"].values[:-1]

        gaps = np.abs(opens - prev_closes) / prev_closes * 100
        avg_gap = gaps.mean()
        max_gap = gaps.max()
        gap_count = (gaps > 1.0).sum()  # Gaps > 1%

        risk = 0
        if avg_gap > 1.0:
            risk += 20
            reason = f"High avg gap: {avg_gap:.2f}%"
        elif avg_gap > 0.5:
            risk += 10
            reason = f"Moderate avg gap: {avg_gap:.2f}%"
        else:
            reason = ""

        if max_gap > 5.0:
            risk += 15
            reason += f" (max gap: {max_gap:.1f}%)"

        return risk, reason

    def _check_upcoming_events(
        self, events: List[Dict], now: datetime
    ) -> Tuple[float, str]:
        """Check for upcoming high-impact events."""
        risk = 0
        nearest_event = ""
        nearest_hours = float("inf")

        for event in events:
            event_time = event.get("datetime")
            impact = event.get("impact", "medium").lower()

            if event_time is None:
                continue

            if isinstance(event_time, str):
                try:
                    event_time = datetime.fromisoformat(event_time)
                except Exception:
                    continue

            hours_until = (event_time - now).total_seconds() / 3600

            if 0 <= hours_until <= 24:
                if impact == "high" and hours_until < nearest_hours:
                    nearest_hours = hours_until
                    nearest_event = event.get("name", "Major event")
                    risk += max(0, 40 - hours_until * 2)

        reason = f"{nearest_event} in {nearest_hours:.1f}h" if nearest_event else ""
        return min(risk, 50), reason
