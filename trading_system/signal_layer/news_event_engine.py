"""
News Event Impact Engine
Hata #29: News events market impact modeli eksik - sadece sentiment var
"""
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple


# High-impact keywords with scores (+/-)
BULLISH_KEYWORDS = {
    "etf approved": 95,
    "sec approves": 90,
    "institutional buy": 80,
    "bitcoin reserve": 85,
    "adoption": 65,
    "partnership": 55,
    "upgrade": 60,
    "halving": 70,
    "bullish": 50,
    "rally": 45,
    "all-time high": 75,
    "ath": 75,
    "grayscale": 60,
    "blackrock": 70,
    "fidelity": 65,
    "legal tender": 80,
    "regulation clarity": 65,
    "mainnet launch": 70,
    "integration": 55,
    "whale accumulation": 65,
}

BEARISH_KEYWORDS = {
    "ban": -85,
    "hack": -80,
    "exploit": -80,
    "sec sues": -85,
    "lawsuit": -70,
    "regulation ban": -90,
    "crash": -75,
    "rug pull": -90,
    "scam": -85,
    "fraud": -80,
    "bankruptcy": -85,
    "insolvency": -85,
    "bearish": -50,
    "selloff": -55,
    "dump": -60,
    "panic": -65,
    "ftx": -75,
    "collapse": -80,
    "ponzi": -90,
    "aml": -55,
    "money laundering": -70,
    "sanctions": -65,
}


class NewsEventEngine:
    """Analyze news events for market impact beyond simple sentiment."""

    def __init__(self, recency_hours: int = 4, max_age_hours: int = 24):
        self.recency_hours = recency_hours
        self.max_age_hours = max_age_hours

    def analyze(self, news_items: List[Dict], symbol: str = "") -> Dict:
        """
        Analyze news items and return signal.
        news_items: list of dicts with keys: title, sentiment_score, published_at, source_trust
        """
        if not news_items:
            return {"signal": "HOLD", "confidence": 0.0, "reason": "No news data"}

        now = datetime.utcnow()
        scored_events = []

        for item in news_items:
            age_hours = self._get_age_hours(item.get("published_at"), now)
            if age_hours > self.max_age_hours:
                continue

            impact = self._calculate_impact(item, symbol)
            if impact == 0:
                continue

            # Recency decay: more recent = stronger
            recency_factor = max(0.2, 1 - (age_hours / self.max_age_hours) * 0.8)
            # Source trust multiplier
            trust = item.get("source_trust", 0.5)
            adjusted_impact = impact * recency_factor * (0.5 + trust * 0.5)

            scored_events.append({
                "title": item.get("title", "")[:80],
                "impact": round(adjusted_impact, 2),
                "raw_impact": impact,
                "age_hours": round(age_hours, 1),
                "recency_factor": round(recency_factor, 2),
            })

        if not scored_events:
            return {"signal": "HOLD", "confidence": 0.0, "reason": "No relevant news"}

        # Aggregate: recent high-impact events dominate
        total_impact = sum(e["impact"] for e in scored_events)
        avg_impact = total_impact / len(scored_events)
        max_impact = max(scored_events, key=lambda x: abs(x["impact"]))

        signal, confidence, reason = self._determine_signal(
            avg_impact, max_impact, scored_events
        )

        return {
            "signal": signal,
            "confidence": confidence,
            "reason": reason,
            "total_impact": round(total_impact, 2),
            "avg_impact": round(avg_impact, 2),
            "event_count": len(scored_events),
            "top_events": sorted(scored_events, key=lambda x: abs(x["impact"]), reverse=True)[:3],
        }

    def _calculate_impact(self, item: Dict, symbol: str) -> float:
        text = (item.get("title", "") + " " + item.get("summary", "")).lower()
        total_score = 0

        # Check symbol relevance
        is_symbol_specific = symbol.lower().replace("usdt", "") in text if symbol else False
        symbol_multiplier = 1.3 if is_symbol_specific else 1.0

        for keyword, score in BULLISH_KEYWORDS.items():
            if keyword in text:
                total_score += score * symbol_multiplier

        for keyword, score in BEARISH_KEYWORDS.items():
            if keyword in text:
                total_score += score * symbol_multiplier

        # Incorporate existing sentiment score if available
        sentiment = item.get("sentiment_score", 0.0)
        total_score += sentiment * 20  # Scale to similar range

        return total_score

    def _get_age_hours(self, published_at, now: datetime) -> float:
        if published_at is None:
            return self.max_age_hours

        if isinstance(published_at, str):
            try:
                dt = datetime.fromisoformat(published_at.replace("Z", "+00:00"))
                dt = dt.replace(tzinfo=None)
            except Exception:
                return self.max_age_hours
        elif isinstance(published_at, datetime):
            dt = published_at.replace(tzinfo=None)
        else:
            return self.max_age_hours

        return (now - dt).total_seconds() / 3600

    def _determine_signal(
        self, avg_impact: float, max_event: Dict, all_events: List[Dict]
    ) -> Tuple[str, float, str]:
        # Extreme single event (e.g., exchange hack, ETF approval)
        if abs(max_event["impact"]) > 60:
            if max_event["impact"] > 0:
                return "BUY", 0.90, f"High-impact bullish event: {max_event['title'][:50]}"
            else:
                return "SELL", 0.90, f"High-impact bearish event: {max_event['title'][:50]}"

        # Strong aggregate impact
        if avg_impact > 30:
            return "BUY", 0.75, f"Strong bullish news sentiment (score={avg_impact:.0f})"
        elif avg_impact < -30:
            return "SELL", 0.75, f"Strong bearish news sentiment (score={avg_impact:.0f})"

        # Moderate impact
        if avg_impact > 15:
            return "BUY", 0.60, f"Moderate bullish news (score={avg_impact:.0f})"
        elif avg_impact < -15:
            return "SELL", 0.60, f"Moderate bearish news (score={avg_impact:.0f})"

        # Weak
        if avg_impact > 5:
            return "BUY", 0.40, f"Slight bullish news bias (score={avg_impact:.0f})"
        elif avg_impact < -5:
            return "SELL", 0.40, f"Slight bearish news bias (score={avg_impact:.0f})"

        return "HOLD", 0.20, "Neutral news environment"
