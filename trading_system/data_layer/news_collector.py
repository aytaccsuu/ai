"""
News & Sentiment Collector
Collects crypto news from multiple sources and performs sentiment analysis
"""

import requests
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging
from dataclasses import dataclass
from textblob import TextBlob
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import asyncio
import aiohttp
import os

logger = logging.getLogger(__name__)


@dataclass
class NewsItem:
    """News item structure"""
    title: str
    body: str
    source: str
    published_at: datetime
    url: str
    sentiment_score: float  # -1 to 1
    impact_score: float  # 0 to 1
    trust_score: float  # 0 to 1
    coins_mentioned: List[str]
    is_high_impact: bool


class NewsCollector:
    """
    Collects and analyzes crypto news from multiple sources
    """

    def __init__(self, config: Dict):
        self.config = config
        self.cryptopanic_api_key = os.getenv('CRYPTOPANIC_API_KEY')
        self.newsapi_key = os.getenv('NEWSAPI_KEY')

        # Sentiment analyzer
        self.vader = SentimentIntensityAnalyzer()

        # Source trust scores (0-1)
        self.source_trust_scores = {
            'coindesk': 0.9,
            'cointelegraph': 0.85,
            'bloomberg': 0.95,
            'reuters': 0.95,
            'cryptopanic': 0.8,
            'twitter': 0.6,
            'reddit': 0.5,
            'unknown': 0.3
        }

        # High impact keywords
        self.high_impact_keywords = [
            'sec', 'regulation', 'ban', 'approved', 'etf',
            'hack', 'exploit', 'crash', 'all-time high', 'ath',
            'halving', 'fork', 'upgrade', 'blackrock', 'fidelity',
            'institutional', 'adoption', 'bankruptcy', 'lawsuit'
        ]

        # Negative keywords for fake news detection
        self.suspicious_keywords = [
            'guaranteed', 'moon', 'to the moon', '100x', '1000x',
            'free money', 'get rich quick', 'secret', 'insider'
        ]

    async def fetch_latest_news(
        self,
        symbols: List[str] = None,
        lookback_hours: int = 24,
        min_trust_score: float = 0.7
    ) -> List[NewsItem]:
        """
        Fetch latest crypto news from all sources

        Args:
            symbols: List of symbols to filter (e.g., ['BTC', 'ETH'])
            lookback_hours: How far back to fetch news
            min_trust_score: Minimum trust score threshold

        Returns:
            List of NewsItem objects
        """
        all_news = []

        # Fetch from CryptoPanic
        if self.cryptopanic_api_key:
            cryptopanic_news = await self._fetch_from_cryptopanic(symbols, lookback_hours)
            all_news.extend(cryptopanic_news)

        # Fetch from NewsAPI
        if self.newsapi_key:
            newsapi_news = await self._fetch_from_newsapi(symbols, lookback_hours)
            all_news.extend(newsapi_news)

        # Filter by trust score
        filtered_news = [
            news for news in all_news
            if news.trust_score >= min_trust_score
        ]

        # Sort by impact score
        filtered_news.sort(key=lambda x: x.impact_score, reverse=True)

        logger.info(
            f"Fetched {len(filtered_news)} news items "
            f"(filtered from {len(all_news)} total)"
        )

        return filtered_news

    async def _fetch_from_cryptopanic(
        self,
        symbols: Optional[List[str]],
        lookback_hours: int
    ) -> List[NewsItem]:
        """Fetch news from CryptoPanic API"""
        if not self.cryptopanic_api_key:
            return []

        try:
            url = "https://cryptopanic.com/api/v1/posts/"
            params = {
                'auth_token': self.cryptopanic_api_key,
                'public': 'true',
                'kind': 'news'
            }

            if symbols:
                params['currencies'] = ','.join(symbols)

            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params) as response:
                    if response.status != 200:
                        logger.error(f"CryptoPanic API error: {response.status}")
                        return []

                    data = await response.json()
                    news_items = []

                    for post in data.get('results', []):
                        news_item = self._parse_cryptopanic_post(post)
                        if news_item:
                            news_items.append(news_item)

                    return news_items

        except Exception as e:
            logger.error(f"Error fetching from CryptoPanic: {e}")
            return []

    def _parse_cryptopanic_post(self, post: Dict) -> Optional[NewsItem]:
        """Parse CryptoPanic post into NewsItem"""
        try:
            title = post.get('title', '')
            body = post.get('body', title)  # Use title if no body
            source = post.get('source', {}).get('title', 'cryptopanic')
            published_at = datetime.fromisoformat(
                post.get('published_at', '').replace('Z', '+00:00')
            )
            url = post.get('url', '')

            # Get mentioned coins
            coins_mentioned = [
                currency['code']
                for currency in post.get('currencies', [])
            ]

            # Calculate sentiment
            sentiment_score = self._calculate_sentiment(title + ' ' + body)

            # Calculate impact score
            impact_score = self._calculate_impact_score(title, body, post)

            # Get source trust score
            trust_score = self._get_source_trust_score(source)

            # Check if high impact
            is_high_impact = impact_score > 0.7 or post.get('votes', {}).get('important', 0) > 10

            return NewsItem(
                title=title,
                body=body,
                source=source,
                published_at=published_at,
                url=url,
                sentiment_score=sentiment_score,
                impact_score=impact_score,
                trust_score=trust_score,
                coins_mentioned=coins_mentioned,
                is_high_impact=is_high_impact
            )

        except Exception as e:
            logger.error(f"Error parsing CryptoPanic post: {e}")
            return None

    async def _fetch_from_newsapi(
        self,
        symbols: Optional[List[str]],
        lookback_hours: int
    ) -> List[NewsItem]:
        """Fetch news from NewsAPI"""
        if not self.newsapi_key:
            return []

        try:
            url = "https://newsapi.org/v2/everything"

            # Build query
            query = "cryptocurrency OR bitcoin OR ethereum"
            if symbols:
                query += " OR " + " OR ".join(symbols)

            params = {
                'apiKey': self.newsapi_key,
                'q': query,
                'language': 'en',
                'sortBy': 'publishedAt',
                'from': (datetime.now() - timedelta(hours=lookback_hours)).isoformat()
            }

            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params) as response:
                    if response.status != 200:
                        logger.error(f"NewsAPI error: {response.status}")
                        return []

                    data = await response.json()
                    news_items = []

                    for article in data.get('articles', []):
                        news_item = self._parse_newsapi_article(article, symbols)
                        if news_item:
                            news_items.append(news_item)

                    return news_items

        except Exception as e:
            logger.error(f"Error fetching from NewsAPI: {e}")
            return []

    def _parse_newsapi_article(
        self,
        article: Dict,
        symbols: Optional[List[str]]
    ) -> Optional[NewsItem]:
        """Parse NewsAPI article into NewsItem"""
        try:
            title = article.get('title', '')
            body = article.get('description', '') or title
            source = article.get('source', {}).get('name', 'unknown')
            published_at = datetime.fromisoformat(
                article.get('publishedAt', '').replace('Z', '+00:00')
            )
            url = article.get('url', '')

            # Detect mentioned coins
            coins_mentioned = self._detect_mentioned_coins(title + ' ' + body, symbols)

            # Calculate sentiment
            sentiment_score = self._calculate_sentiment(title + ' ' + body)

            # Calculate impact score
            impact_score = self._calculate_impact_score(title, body, article)

            # Get source trust score
            trust_score = self._get_source_trust_score(source.lower())

            # Check if high impact
            is_high_impact = impact_score > 0.7

            return NewsItem(
                title=title,
                body=body,
                source=source,
                published_at=published_at,
                url=url,
                sentiment_score=sentiment_score,
                impact_score=impact_score,
                trust_score=trust_score,
                coins_mentioned=coins_mentioned,
                is_high_impact=is_high_impact
            )

        except Exception as e:
            logger.error(f"Error parsing NewsAPI article: {e}")
            return None

    def _calculate_sentiment(self, text: str) -> float:
        """
        Calculate sentiment score using VADER

        Returns:
            Sentiment score from -1 (very negative) to 1 (very positive)
        """
        scores = self.vader.polarity_scores(text)
        return scores['compound']

    def _calculate_impact_score(
        self,
        title: str,
        body: str,
        metadata: Dict
    ) -> float:
        """
        Calculate impact score (0-1) based on:
        - High impact keywords
        - Source reliability
        - Engagement metrics
        """
        score = 0.5  # Base score

        text = (title + ' ' + body).lower()

        # Check for high impact keywords
        keyword_count = sum(
            1 for keyword in self.high_impact_keywords
            if keyword in text
        )
        score += min(keyword_count * 0.1, 0.3)

        # Check for suspicious keywords (reduce score)
        suspicious_count = sum(
            1 for keyword in self.suspicious_keywords
            if keyword in text
        )
        score -= suspicious_count * 0.2

        # Boost for official sources
        source = metadata.get('source', {})
        if isinstance(source, dict):
            source_name = source.get('title', '') or source.get('name', '')
        else:
            source_name = str(source)

        if any(official in source_name.lower() for official in ['bloomberg', 'reuters', 'sec']):
            score += 0.2

        return max(0.0, min(1.0, score))

    def _get_source_trust_score(self, source: str) -> float:
        """Get trust score for news source"""
        source_lower = source.lower()

        for known_source, score in self.source_trust_scores.items():
            if known_source in source_lower:
                return score

        return self.source_trust_scores['unknown']

    def _detect_mentioned_coins(
        self,
        text: str,
        symbols: Optional[List[str]] = None
    ) -> List[str]:
        """Detect which coins are mentioned in the text"""
        mentioned = []
        text_lower = text.lower()

        # Common crypto keywords
        crypto_keywords = {
            'bitcoin': 'BTC',
            'btc': 'BTC',
            'ethereum': 'ETH',
            'eth': 'ETH',
            'binance coin': 'BNB',
            'bnb': 'BNB',
            'cardano': 'ADA',
            'ada': 'ADA',
            'solana': 'SOL',
            'sol': 'SOL',
            'ripple': 'XRP',
            'xrp': 'XRP',
            'polkadot': 'DOT',
            'dot': 'DOT',
            'dogecoin': 'DOGE',
            'doge': 'DOGE'
        }

        for keyword, symbol in crypto_keywords.items():
            if keyword in text_lower:
                if symbol not in mentioned:
                    mentioned.append(symbol)

        # Check provided symbols
        if symbols:
            for symbol in symbols:
                if symbol.lower() in text_lower:
                    if symbol not in mentioned:
                        mentioned.append(symbol)

        return mentioned

    def is_fake_news(self, news_item: NewsItem) -> bool:
        """
        Detect potential fake news

        Returns:
            True if news is likely fake/spam
        """
        # Low trust score
        if news_item.trust_score < 0.4:
            return True

        # Too many suspicious keywords
        text = (news_item.title + ' ' + news_item.body).lower()
        suspicious_count = sum(
            1 for keyword in self.suspicious_keywords
            if keyword in text
        )

        if suspicious_count >= 2:
            logger.warning(f"Potential fake news detected: {news_item.title}")
            return True

        return False

    async def get_aggregated_sentiment(
        self,
        symbol: str,
        lookback_hours: int = 24
    ) -> Dict:
        """
        Get aggregated sentiment for a symbol

        Returns:
            {
                'average_sentiment': float,
                'news_count': int,
                'high_impact_count': int,
                'positive_count': int,
                'negative_count': int,
                'latest_news': List[NewsItem]
            }
        """
        news_items = await self.fetch_latest_news([symbol], lookback_hours)

        if not news_items:
            return {
                'average_sentiment': 0.0,
                'news_count': 0,
                'high_impact_count': 0,
                'positive_count': 0,
                'negative_count': 0,
                'latest_news': []
            }

        sentiments = [item.sentiment_score for item in news_items]
        avg_sentiment = sum(sentiments) / len(sentiments)

        positive_count = sum(1 for s in sentiments if s > 0.1)
        negative_count = sum(1 for s in sentiments if s < -0.1)
        high_impact_count = sum(1 for item in news_items if item.is_high_impact)

        return {
            'average_sentiment': avg_sentiment,
            'news_count': len(news_items),
            'high_impact_count': high_impact_count,
            'positive_count': positive_count,
            'negative_count': negative_count,
            'latest_news': news_items[:5]  # Top 5 news items
        }


# Example usage
if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv()

    config = {
        'trust_score_threshold': 0.7
    }

    collector = NewsCollector(config)

    async def test():
        # Fetch latest news for BTC
        news = await collector.fetch_latest_news(['BTC'], lookback_hours=24)
        print(f"Found {len(news)} news items for BTC")

        for item in news[:3]:
            print(f"\nTitle: {item.title}")
            print(f"Sentiment: {item.sentiment_score:.2f}")
            print(f"Impact: {item.impact_score:.2f}")
            print(f"Trust: {item.trust_score:.2f}")

        # Get aggregated sentiment
        sentiment = await collector.get_aggregated_sentiment('BTC')
        print(f"\nAggregated sentiment for BTC: {sentiment['average_sentiment']:.2f}")
        print(f"High impact news: {sentiment['high_impact_count']}")

    asyncio.run(test())
