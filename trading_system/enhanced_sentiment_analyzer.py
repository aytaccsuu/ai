"""
Enhanced Sentiment Analyzer
Multi-source sentiment aggregation with AI-powered analysis
Uses DeepSeek-R1 for deeper sentiment understanding
"""

import logging
import requests
from typing import Dict, List
from datetime import datetime, timedelta
import json

logger = logging.getLogger(__name__)


class EnhancedSentimentAnalyzer:
    """
    Advanced multi-source sentiment analysis:
    1. CryptoPanic News (existing)
    2. Twitter/X crypto sentiment (if available)
    3. Reddit sentiment (if available)
    4. AI-powered sentiment scoring using DeepSeek-R1
    5. Weighted aggregation
    """

    def __init__(self, ai_assistant=None):
        """
        Args:
            ai_assistant: AIAssistant instance with DeepSeek-R1
        """
        self.ai_assistant = ai_assistant
        self.cache = {}
        self.cache_duration = 600  # 10 minutes

    def analyze_news_with_ai(self, news_items: List[Dict]) -> Dict:
        """
        Use DeepSeek-R1 to deeply analyze news sentiment
        Goes beyond simple keyword matching
        """
        if not self.ai_assistant or not news_items:
            return {'score': 0, 'confidence': 0, 'reasoning': 'No AI or news available'}

        try:
            # Prepare news summary for AI
            news_summary = "\\n".join([
                f"- {item.get('title', '')}" for item in news_items[:10]
            ])

            prompt = f"""Analyze these crypto market news headlines and provide a sentiment score.

News Headlines:
{news_summary}

Task: Analyze the overall market sentiment from these headlines.
Consider:
1. Direct sentiment (bullish/bearish keywords)
2. Market impact potential (major news vs minor)
3. Source credibility
4. Timing relevance

Respond with JSON:
{{
    "sentiment_score": <number from -100 to 100>,
    "confidence": <0.0 to 1.0>,
    "key_factors": ["factor1", "factor2"],
    "reasoning": "brief explanation"
}}

Negative scores = bearish, Positive scores = bullish, 0 = neutral"""

            system_prompt = "You are a professional crypto market analyst. Analyze news sentiment objectively."

            response = self.ai_assistant.generate(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=0.3
            )

            # Parse AI response
            try:
                # Extract JSON from response
                if "```json" in response:
                    json_str = response.split("```json")[1].split("```")[0].strip()
                elif "```" in response:
                    json_str = response.split("```")[1].split("```")[0].strip()
                elif "{" in response:
                    # Find first { and last }
                    start = response.find("{")
                    end = response.rfind("}") + 1
                    json_str = response[start:end]
                else:
                    json_str = response

                result = json.loads(json_str)

                return {
                    'score': result.get('sentiment_score', 0),
                    'confidence': result.get('confidence', 0.5),
                    'key_factors': result.get('key_factors', []),
                    'reasoning': result.get('reasoning', 'AI analysis'),
                    'source': 'DeepSeek-R1'
                }

            except json.JSONDecodeError as je:
                logger.warning(f"AI sentiment parse error: {je}")
                # Fallback: Try to extract score from text
                if "bullish" in response.lower():
                    return {'score': 40, 'confidence': 0.6, 'reasoning': 'AI text analysis: bullish', 'source': 'DeepSeek-R1'}
                elif "bearish" in response.lower():
                    return {'score': -40, 'confidence': 0.6, 'reasoning': 'AI text analysis: bearish', 'source': 'DeepSeek-R1'}
                else:
                    return {'score': 0, 'confidence': 0.5, 'reasoning': 'AI unclear', 'source': 'DeepSeek-R1'}

        except Exception as e:
            logger.error(f"AI sentiment analysis error: {e}")
            return {'score': 0, 'confidence': 0, 'reasoning': f'Error: {e}', 'source': 'DeepSeek-R1'}

    def get_social_sentiment(self) -> Dict:
        """
        Aggregate sentiment from social media sources
        (Placeholder for future implementation)
        """
        # TODO: Implement Twitter/Reddit API integration
        return {
            'twitter_score': 0,
            'reddit_score': 0,
            'social_volume': 0,
            'confidence': 0
        }

    def aggregate_sentiment(
        self,
        news_sentiment: Dict,
        ai_sentiment: Dict,
        social_sentiment: Dict = None
    ) -> Dict:
        """
        Weighted aggregation of multiple sentiment sources
        """
        sources = []
        weights = []

        # News sentiment (traditional keyword-based)
        if news_sentiment and news_sentiment.get('score') is not None:
            sources.append(news_sentiment['score'])
            weights.append(0.3)  # 30% weight

        # AI-powered sentiment (DeepSeek-R1 analysis)
        if ai_sentiment and ai_sentiment.get('score') is not None:
            sources.append(ai_sentiment['score'])
            # Higher weight for AI if confidence is high
            ai_confidence = ai_sentiment.get('confidence', 0.5)
            weights.append(0.5 * ai_confidence + 0.2)  # 20-70% weight based on confidence

        # Social sentiment (if available)
        if social_sentiment and social_sentiment.get('social_volume', 0) > 0:
            avg_social = (social_sentiment.get('twitter_score', 0) + social_sentiment.get('reddit_score', 0)) / 2
            sources.append(avg_social)
            weights.append(0.2)  # 20% weight

        # Calculate weighted average
        if not sources:
            return {'score': 0, 'confidence': 0, 'reasoning': 'No sentiment sources available'}

        # Normalize weights
        total_weight = sum(weights)
        normalized_weights = [w / total_weight for w in weights]

        # Weighted sum
        final_score = sum(score * weight for score, weight in zip(sources, normalized_weights))

        # Overall confidence (average of individual confidences)
        confidences = []
        if news_sentiment:
            confidences.append(0.6)  # Keywords have moderate confidence
        if ai_sentiment:
            confidences.append(ai_sentiment.get('confidence', 0.5))
        if social_sentiment:
            confidences.append(0.5)

        avg_confidence = sum(confidences) / len(confidences) if confidences else 0.5

        return {
            'score': round(final_score, 1),
            'confidence': round(avg_confidence, 2),
            'sources_count': len(sources),
            'breakdown': {
                'news_score': news_sentiment.get('score') if news_sentiment else None,
                'ai_score': ai_sentiment.get('score') if ai_sentiment else None,
                'social_score': social_sentiment.get('twitter_score') if social_sentiment else None
            },
            'reasoning': f"Aggregated from {len(sources)} sources | AI: {ai_sentiment.get('reasoning', 'N/A') if ai_sentiment else 'N/A'}"
        }

    def get_enhanced_sentiment(self, news_items: List[Dict]) -> Dict:
        """
        Main method: Get enhanced multi-source sentiment
        """
        # Check cache
        cache_key = 'enhanced_sentiment'
        if cache_key in self.cache:
            cached_time, cached_data = self.cache[cache_key]
            if (datetime.now() - cached_time).total_seconds() < self.cache_duration:
                logger.debug("Using cached enhanced sentiment")
                return cached_data

        # Get traditional news sentiment (keyword-based)
        news_sentiment = self._basic_news_sentiment(news_items)

        # Get AI-powered sentiment
        ai_sentiment = self.analyze_news_with_ai(news_items)

        # Get social sentiment (placeholder for now)
        social_sentiment = self.get_social_sentiment()

        # Aggregate all sources
        final_sentiment = self.aggregate_sentiment(
            news_sentiment=news_sentiment,
            ai_sentiment=ai_sentiment,
            social_sentiment=social_sentiment
        )

        # Cache result
        self.cache[cache_key] = (datetime.now(), final_sentiment)

        logger.info(f"📊 Enhanced Sentiment: {final_sentiment['score']:+.1f}/100 (confidence: {final_sentiment['confidence']:.0%})")

        return final_sentiment

    def _basic_news_sentiment(self, news_items: List[Dict]) -> Dict:
        """
        Basic keyword-based sentiment (fallback/baseline)
        """
        if not news_items:
            return {'score': 0, 'confidence': 0}

        bullish_keywords = ['bullish', 'pump', 'surge', 'rally', 'breakout', 'up', 'gains', 'rise', 'moon', 'ath', 'new high', 'adoption', 'partnership']
        bearish_keywords = ['bearish', 'dump', 'crash', 'drop', 'fall', 'down', 'losses', 'decline', 'sell', 'dip', 'correction', 'hack', 'scam', 'regulation']

        bullish_count = 0
        bearish_count = 0

        for item in news_items:
            title = item.get('title', '').lower()
            if any(word in title for word in bullish_keywords):
                bullish_count += 1
            if any(word in title for word in bearish_keywords):
                bearish_count += 1

        total = max(bullish_count + bearish_count, 1)
        score = ((bullish_count - bearish_count) / total) * 100

        return {'score': score, 'confidence': 0.6}
