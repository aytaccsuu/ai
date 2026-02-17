"""
Crypto News Analyzer - Lightweight
Kripto haberlerini takip eder ve sentiment analizi yapar
"""

import requests
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import os
import time
from dotenv import load_dotenv

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("CryptoNewsAnalyzer")

# Load environment variables
load_dotenv('config/.env')


class CryptoNewsAnalyzer:
    """
    Kripto haberlerini analiz eder ve sentiment skoru döner
    """

    def __init__(self):
        self.last_fetch_time = None
        self.cached_sentiment = {'score': 0, 'news': [], 'last_update': None}
        self.fetch_interval = 900  # 15 dakikada bir güncelle (rate limit için güvenli)
        self.api_key = os.getenv('CRYPTOPANIC_API_KEY', 'PUBLIC')
        self.error_count = 0
        self.max_errors = 3
        self.circuit_breaker_until = None  # Circuit breaker zamanlayıcı
        self.latest_news = []  # Store latest news for dashboard

    def get_crypto_news_sentiment(self) -> Dict:
        """
        Kripto haberlerinden sentiment skoru döner
        Returns: {'score': -100 to 100, 'news': [...], 'reasoning': str}
        """
        # Cache kontrolü - 10 dakika içinde tekrar çekme
        if self.last_fetch_time:
            elapsed = (datetime.now() - self.last_fetch_time).total_seconds()
            if elapsed < self.fetch_interval:
                logger.debug(f"📰 News cache kullanılıyor ({elapsed:.0f}s önce güncellendi)")
                return self.cached_sentiment

        try:
            # Circuit breaker - Zamanlayıcı kontrolü
            if self.circuit_breaker_until:
                if datetime.now() < self.circuit_breaker_until:
                    remaining = (self.circuit_breaker_until - datetime.now()).total_seconds() / 60
                    logger.debug(f"📰 CryptoPanic API circuit breaker aktif ({remaining:.0f} dakika kaldı)")
                    return self.cached_sentiment
                else:
                    # Süre doldu, sıfırla
                    self.circuit_breaker_until = None
                    self.error_count = 0
                    logger.info("📰 CryptoPanic API circuit breaker sıfırlandı")

            # API Key Kontrolü
            if not self.api_key or self.api_key == 'PUBLIC' or len(self.api_key) < 10:
                logger.warning("CryptoPanic API Anahtarı eksik veya geçersiz. Haber analizi atlanıyor.")
                # Prevent frequent warnings
                self.circuit_breaker_until = datetime.now() + timedelta(hours=1) 
                return self.cached_sentiment

            # CryptoPanic API
            url = f"https://cryptopanic.com/api/v1/posts/?auth_token={self.api_key}&public=true&filter=hot"
            response = requests.get(url, timeout=10)

            if response.status_code == 200:
                data = response.json()
                news_items = data.get('results', [])[:10]  # İlk 10 haber

                # Sentiment analizi
                bullish_count = 0
                bearish_count = 0
                neutral_count = 0

                news_list = []

                for item in news_items:
                    title = item.get('title', '').lower()
                    votes = item.get('votes', {})

                    # Vote-based sentiment
                    positive = votes.get('positive', 0)
                    negative = votes.get('negative', 0)

                    # Keyword-based sentiment
                    bullish_keywords = ['bullish', 'pump', 'surge', 'rally', 'breakout', 'up', 'gains', 'rise', 'moon', 'ath', 'new high']
                    bearish_keywords = ['bearish', 'dump', 'crash', 'drop', 'fall', 'down', 'losses', 'decline', 'sell', 'dip', 'correction']

                    sentiment = 'neutral'
                    if any(word in title for word in bullish_keywords) or positive > negative:
                        sentiment = 'bullish'
                        bullish_count += 1
                    elif any(word in title for word in bearish_keywords) or negative > positive:
                        sentiment = 'bearish'
                        bearish_count += 1
                    else:
                        neutral_count += 1

                    news_list.append({
                        'title': item.get('title', ''),
                        'sentiment': sentiment,
                        'url': item.get('url', ''),
                        'published': item.get('published_at', '')
                    })

                # Sentiment skoru hesapla (-100 to 100)
                total = bullish_count + bearish_count + neutral_count
                if total > 0:
                    score = ((bullish_count - bearish_count) / total) * 100
                else:
                    score = 0

                reasoning = f"News: {bullish_count} bullish, {bearish_count} bearish, {neutral_count} neutral"

                # Cache'e kaydet
                self.cached_sentiment = {
                    'score': round(score, 1),
                    'news': news_list[:5],  # İlk 5 haberi sakla
                    'reasoning': reasoning,
                    'bullish_count': bullish_count,
                    'bearish_count': bearish_count,
                    'neutral_count': neutral_count,
                    'last_update': datetime.now().strftime('%H:%M:%S')
                }
                self.latest_news = news_list[:10]  # Store more news for dashboard
                self.last_fetch_time = datetime.now()
                self.error_count = 0 # Başarılı istekte sayacı sıfırla

                logger.info(f"📰 News Sentiment: {score:+.1f} ({reasoning})")

                return self.cached_sentiment

            else:
                self.error_count += 1

                # 429 Rate Limit hatası - Circuit breaker aktive et (30 dakika)
                if response.status_code == 429:
                    self.circuit_breaker_until = datetime.now() + timedelta(minutes=30)
                    logger.warning(f"⚠️ CryptoPanic API Rate Limit (429) - Circuit breaker aktif: 30 dakika")
                    return self.cached_sentiment

                # Diğer hatalar
                if self.error_count <= self.max_errors:
                    logger.warning(f"CryptoPanic API hatası: Status {response.status_code} (Hata: {self.error_count}/{self.max_errors})")

                # Max error'a ulaşıldıysa circuit breaker aktive et (10 dakika)
                if self.error_count >= self.max_errors:
                    self.circuit_breaker_until = datetime.now() + timedelta(minutes=10)
                    logger.warning(f"⚠️ CryptoPanic API çok fazla hata - Circuit breaker aktif: 10 dakika")

                return self.cached_sentiment

        except Exception as e:
            logger.error(f"News fetch error from CryptoPanic: {e}")
            
        # 2. RSS FEEDS FALLBACK (Always run to ensure news variety)
        try:
            import feedparser
            rss_sources = [
                ('CoinDesk', 'https://www.coindesk.com/arc/outboundfeeds/rss/'),
                ('Cointelegraph', 'https://cointelegraph.com/rss'),
                ('Decrypt', 'https://decrypt.co/feed')
            ]
            
            rss_news = []
            for source, url in rss_sources:
                try:
                    feed = feedparser.parse(url)
                    for entry in feed.entries[:3]:
                        title = entry.get('title', '')
                        if title and not any(n['title'] == title for n in rss_news):
                            rss_news.append({
                                'title': title,
                                'sentiment': 'neutral', # Simpler than calculating each
                                'url': entry.get('link', ''),
                                'published': entry.get('published', '')
                            })
                except: continue
            
            # Merge with existing news from CryptoPanic
            current_news = self.cached_sentiment.get('news', [])
            all_news = current_news + rss_news
            
            # Update cache if we have ANY news and no CryptoPanic success this time
            if rss_news and not self.last_fetch_time:
                self.cached_sentiment['news'] = all_news[:10]
                self.latest_news = all_news[:10]
            elif rss_news:
                # Just append unique ones to latest_news
                for rn in rss_news:
                    if not any(n['title'] == rn['title'] for n in self.latest_news):
                        self.latest_news.insert(0, rn)
                self.latest_news = self.latest_news[:15]
                self.cached_sentiment['news'] = self.latest_news[:5]

            return self.cached_sentiment

        except Exception as e:
            logger.error(f"News RSS fallback error: {e}")
            return {'score': 0, 'news': [], 'reasoning': f'Error: {str(e)[:50]}'}

    def get_news_signal(self) -> str:
        """
        Haber bazlı sinyal döner: BULLISH, BEARISH, NEUTRAL
        """
        sentiment = self.get_crypto_news_sentiment()
        score = sentiment.get('score', 0)

        if score > 30:
            return 'BULLISH'
        elif score < -30:
            return 'BEARISH'
        else:
            return 'NEUTRAL'


if __name__ == "__main__":
    # Test
    analyzer = CryptoNewsAnalyzer()
    result = analyzer.get_crypto_news_sentiment()
    print(f"\n📰 News Sentiment Score: {result['score']:+.1f}")
    print(f"   {result['reasoning']}")
    print(f"\n📰 Latest News:")
    for i, news in enumerate(result['news'][:3], 1):
        print(f"   {i}. [{news['sentiment'].upper()}] {news['title'][:80]}")
