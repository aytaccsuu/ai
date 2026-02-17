"""
Signal Fusion Module
Combines signals from technical, news, and on-chain sources
"""

from typing import Dict, Optional
from dataclasses import dataclass
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


@dataclass
class FusedSignal:
    """Combined signal from all sources"""
    final_signal: str  # 'BUY', 'SELL', 'HOLD'
    confidence: float  # 0-1
    technical_signal: str
    technical_confidence: float
    news_signal: Optional[str]
    news_confidence: float
    onchain_signal: Optional[str]
    onchain_confidence: float
    reasoning: str
    timestamp: datetime
    weights_used: Dict


class SignalFusion:
    """
    Combines multiple signal sources using weighted voting
    """

    def __init__(self, config: Dict):
        self.config = config

        # Default weights (can be tuned)
        self.weights = config.get('weights', {
            'technical': 0.4,
            'news': 0.2,
            'onchain': 0.2,
            'momentum': 0.2
        })

        # Minimum confidence threshold
        self.min_confidence = config.get('min_confidence_threshold', 0.70)

    def fuse_signals(
        self,
        technical_signal: Dict,
        news_signal: Optional[Dict] = None,
        onchain_signal: Optional[Dict] = None
    ) -> FusedSignal:
        """
        Combine all signals into a single trading decision

        Args:
            technical_signal: From TechnicalEngine
            news_signal: From NewsCollector (optional)
            onchain_signal: From OnChainCollector (optional)

        Returns:
            FusedSignal object
        """
        # Signal scores: BUY = +1, SELL = -1, HOLD = 0
        signal_scores = {
            'technical': 0,
            'news': 0,
            'onchain': 0
        }

        confidences = {
            'technical': 0,
            'news': 0,
            'onchain': 0
        }

        reasons = []

        # 1. Technical signal (mandatory)
        tech_sig = technical_signal.get('signal', 'HOLD')
        tech_conf = technical_signal.get('confidence', 0)

        signal_scores['technical'] = self._signal_to_score(tech_sig)
        confidences['technical'] = tech_conf

        reasons.append(
            f"Technical: {tech_sig} ({tech_conf:.2f}) - "
            f"{technical_signal.get('details', {}).get('buy_signals', [])}"
        )

        # 2. News signal (optional)
        news_sig = 'NEUTRAL'
        news_conf = 0

        if news_signal and news_signal.get('news_count', 0) > 0:
            avg_sentiment = news_signal.get('average_sentiment', 0)

            if avg_sentiment > 0.2:
                news_sig = 'BUY'
                news_conf = min(avg_sentiment, 0.8)
            elif avg_sentiment < -0.2:
                news_sig = 'SELL'
                news_conf = min(abs(avg_sentiment), 0.8)
            else:
                news_sig = 'NEUTRAL'
                news_conf = 0.3

            # Reduce confidence if high-impact negative news
            if news_signal.get('high_impact_count', 0) > 0 and avg_sentiment < 0:
                news_conf = min(news_conf * 1.5, 1.0)

            signal_scores['news'] = self._signal_to_score(news_sig)
            confidences['news'] = news_conf

            reasons.append(
                f"News: {news_sig} ({news_conf:.2f}) - "
                f"sentiment {avg_sentiment:.2f}, {news_signal['news_count']} items"
            )

        # 3. On-chain signal (optional)
        onchain_sig = 'NEUTRAL'
        onchain_conf = 0

        if onchain_signal:
            onchain_sig = onchain_signal.get('signal', 'NEUTRAL')
            onchain_conf = onchain_signal.get('confidence', 0)

            signal_scores['onchain'] = self._signal_to_score(onchain_sig)
            confidences['onchain'] = onchain_conf

            reasons.append(
                f"On-chain: {onchain_sig} ({onchain_conf:.2f}) - "
                f"{onchain_signal.get('interpretation', '')}"
            )

        # Calculate weighted score
        weighted_score = 0
        total_weight = 0

        for source, weight in self.weights.items():
            if source in signal_scores:
                weighted_score += signal_scores[source] * weight * confidences[source]
                total_weight += weight

        # Normalize
        if total_weight > 0:
            final_score = weighted_score / total_weight
        else:
            final_score = 0

        # Convert score to signal
        if final_score > 0.2:
            final_signal = 'BUY'
            final_confidence = abs(final_score)
        elif final_score < -0.2:
            final_signal = 'SELL'
            final_confidence = abs(final_score)
        else:
            final_signal = 'HOLD'
            final_confidence = 0.3

        # Check minimum confidence threshold
        if final_confidence < self.min_confidence:
            logger.info(
                f"Signal confidence {final_confidence:.2f} below threshold "
                f"{self.min_confidence:.2f}, forcing HOLD"
            )
            final_signal = 'HOLD'
            final_confidence = final_confidence * 0.5

        # Build reasoning
        reasoning = " | ".join(reasons)

        return FusedSignal(
            final_signal=final_signal,
            confidence=final_confidence,
            technical_signal=tech_sig,
            technical_confidence=tech_conf,
            news_signal=news_sig,
            news_confidence=news_conf,
            onchain_signal=onchain_sig,
            onchain_confidence=onchain_conf,
            reasoning=reasoning,
            timestamp=datetime.now(),
            weights_used=self.weights
        )

    def _signal_to_score(self, signal: str) -> float:
        """Convert signal string to numeric score"""
        mapping = {
            'BUY': 1.0,
            'BULLISH': 1.0,
            'LONG': 1.0,
            'SELL': -1.0,
            'BEARISH': -1.0,
            'SHORT': -1.0,
            'HOLD': 0.0,
            'NEUTRAL': 0.0
        }
        return mapping.get(signal.upper(), 0.0)

    def check_signal_conflicts(
        self,
        technical_signal: Dict,
        news_signal: Optional[Dict],
        onchain_signal: Optional[Dict]
    ) -> Dict:
        """
        Check for conflicts between signals

        Returns:
            {
                'has_conflict': bool,
                'conflict_type': str,
                'should_trade': bool
            }
        """
        tech_sig = technical_signal.get('signal', 'HOLD')

        # Check news conflict
        if news_signal and news_signal.get('high_impact_count', 0) > 0:
            avg_sentiment = news_signal.get('average_sentiment', 0)

            # Strong negative news vs BUY signal = conflict
            if tech_sig == 'BUY' and avg_sentiment < -0.5:
                return {
                    'has_conflict': True,
                    'conflict_type': 'Technical BUY vs Strong Negative News',
                    'should_trade': False  # Don't trade on conflict
                }

            # Strong positive news vs SELL signal = conflict
            if tech_sig == 'SELL' and avg_sentiment > 0.5:
                return {
                    'has_conflict': True,
                    'conflict_type': 'Technical SELL vs Strong Positive News',
                    'should_trade': False
                }

        # Check on-chain conflict
        if onchain_signal:
            onchain_sig = onchain_signal.get('signal', 'NEUTRAL')
            onchain_conf = onchain_signal.get('confidence', 0)

            # Strong on-chain signal opposite to technical
            if onchain_conf > 0.7:
                if tech_sig == 'BUY' and onchain_sig == 'BEARISH':
                    return {
                        'has_conflict': True,
                        'conflict_type': 'Technical BUY vs Strong On-chain BEARISH',
                        'should_trade': False
                    }

                if tech_sig == 'SELL' and onchain_sig == 'BULLISH':
                    return {
                        'has_conflict': True,
                        'conflict_type': 'Technical SELL vs Strong On-chain BULLISH',
                        'should_trade': False
                    }

        return {
            'has_conflict': False,
            'conflict_type': 'None',
            'should_trade': True
        }


# Example usage
if __name__ == "__main__":
    config = {
        'weights': {
            'technical': 0.4,
            'news': 0.2,
            'onchain': 0.2,
            'momentum': 0.2
        },
        'min_confidence_threshold': 0.70
    }

    fusion = SignalFusion(config)

    # Example signals
    technical = {
        'signal': 'BUY',
        'confidence': 0.75,
        'details': {
            'buy_signals': ['RSI oversold', 'MACD bullish']
        }
    }

    news = {
        'average_sentiment': 0.3,
        'news_count': 10,
        'high_impact_count': 1
    }

    onchain = {
        'signal': 'BULLISH',
        'confidence': 0.65,
        'interpretation': 'Exchange outflows detected'
    }

    # Fuse signals
    fused = fusion.fuse_signals(technical, news, onchain)

    print(f"Final Signal: {fused.final_signal}")
    print(f"Confidence: {fused.confidence:.2f}")
    print(f"Reasoning: {fused.reasoning}")

    # Check conflicts
    conflicts = fusion.check_signal_conflicts(technical, news, onchain)
    print(f"Has conflict: {conflicts['has_conflict']}")
