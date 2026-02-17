import os
from datetime import datetime
import logging
import requests
import feedparser
from ai_assistant import AIAssistant
from dotenv import load_dotenv

# Load environment variables
load_dotenv('config/.env')
try:
    from telegram_notifier import TelegramNotifier
except:
    TelegramNotifier = None

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("NewsAnalyzer")

class GlobalNewsAnalyzer:
    def __init__(self):
        self.ai = AIAssistant()
        api_key = os.getenv('CRYPTOPANIC_API_KEY', 'PUBLIC')
        self.sources = [
            f"https://cryptopanic.com/api/v1/posts/?auth_token={api_key}&public=true",
        ]
        self.notifier = TelegramNotifier() if TelegramNotifier else None
        self.sent_news = set()  # Gönderilen haberleri takip et (tekrar önleme)
        self.error_count = 0
        self.max_errors = 3

    def fetch_latest_news(self):
        """Dünyadan, ekonomiden ve kriptodan CANLI haberleri topla - AI ÖĞRENIM İÇİN"""
        news_items = []

        # 1. CRYPTO HABERLER (CryptoPanic API - ÜCRETSIZ, CANLI)
        try:
            if self.error_count < self.max_errors:
                response = requests.get(self.sources[0], timeout=10)
                if response.status_code == 200:
                    self.error_count = 0
                    data = response.json()
                    for post in data.get('results', [])[:5]:  # Son 5 kripto haberi
                        title = post.get('title', '')
                        url = post.get('url', '')
                        if title and len(title) > 10:
                            news_items.append({
                                'category': 'CRYPTO',
                                'source': 'CryptoPanic',
                                'title': title,
                                'url': url
                            })
                            logger.info(f"✅ Canlı kripto haberi: {title[:60]}...")
                else:
                    self.error_count += 1
                    logger.warning(f"CryptoPanic API hatası: Status {response.status_code} ({self.error_count}/{self.max_errors})")
            else:
                logger.debug("📰 CryptoPanic API circuit breaker aktif (GlobalNewsAnalyzer)")
        except Exception as e:
            self.error_count += 1
            logger.warning(f"CryptoPanic API hatası: {e} ({self.error_count}/{self.max_errors})")

        # 2. RSS FEEDS (Robust Fallbacks)
        rss_sources = [
            ('CRYPTO', 'CoinDesk', 'https://www.coindesk.com/arc/outboundfeeds/rss/'),
            ('CRYPTO', 'Cointelegraph', 'https://cointelegraph.com/rss'),
            ('CRYPTO', 'Uzmancoin', 'https://uzmancoin.com/feed/'),
            ('ECONOMY', 'Bloomberg HT', 'https://www.bloomberght.com/rss'),
            ('WORLD', 'Google News', 'https://news.google.com/rss/search?q=world+news+breaking&hl=en-US&gl=US&ceid=US:en'),
            ('ECONOMY', 'MarketWatch', 'https://www.marketwatch.com/rss/marketupdate'),
        ]

        for category, source, url in rss_sources:
            try:
                feed = feedparser.parse(url)
                count = 0
                for entry in feed.entries:
                    if count >= 3: break
                    title = entry.get('title', '')
                    link = entry.get('link', '')
                    if title and len(title) > 10:
                        news_items.append({
                            'category': category,
                            'source': source,
                            'title': title,
                            'url': link
                        })
                        count += 1
                if count > 0:
                    logger.info(f"✅ {source} haberleri çekildi ({count} adet)")
            except Exception as e:
                logger.debug(f"{source} RSS hatası: {e}")

        logger.info(f"📰 Toplam {len(news_items)} canlı haber çekildi (Kripto + Dünya + Ekonomi)")
        return news_items if news_items else []

    def analyze_sentiment(self, news_item):
        """AI'a haberin etkisini sor ve skorla"""
        news_text = f"[{news_item['category']}] {news_item['source']}: {news_item['title']}"

        prompt = f"""
        GLOBAL/EKONOMİK HABER ANALİZİ - Kripto Piyasa Etkisi

        Aşağıdaki haberi/konuyu analiz et ve kripto para piyasası üzerindeki etkisini belirt.

        Haber: {news_text}

        ÖNEMLİ FAKTÖRLER:
        - Savaş/Geopolitik Gerilim → Genelde altın ve Bitcoin'e yönelim artar (risk hedge)
        - Altın Fiyatları Yükselişi → Bitcoin "dijital altın" olarak ilgi görür
        - Fed Faiz Kararları → Yüksek faiz = kripto'dan çıkış, düşük faiz = kripto'ya giriş
        - Enflasyon Verileri → Yüksek enflasyon = Bitcoin'e hedge talebi
        - Jeopolitik Kriz → Stablecoin ve Bitcoin talebi artar
        - Dünya Borsaları Düşüşü → Kripto'da da satış baskısı
        - Dünya haberleri/ekonomik olaylar dolaylı etki yapabilir

        Sadece şu formatta yanıt ver: [SCORE:-100 ile 100 arası] | [ÖZET - 1 cümle]

        Örnek: [SCORE:85] | Altın yükselişi Bitcoin'i destekliyor, hedge talebi arttı.
        Örnek: [SCORE:-65] | Fed faiz artışı risky asset'lerden çıkışa yol açıyor.
        Örnek: [SCORE:15] | Genel dünya haberi, kripto'ya dolaylı pozitif etki.
        """
        response = self.ai.generate(prompt)
        if "WAIT" in response.upper() or "HATA" in response.upper():
            return "[SCORE:0] | AI şu an meşgul, haber etkisi belirsiz.", 0

        # SCORE'u çıkar
        try:
            score_str = response.split('[SCORE:')[1].split(']')[0]
            score = int(score_str)
        except:
            score = 0

        return response, score

    def run_cycle(self):
        """Haberleri çek, analiz et ve veritabanına kaydet - AI ÖĞRENIM İÇİN"""
        logger.info("📡 Haberler analiz ediliyor (Kripto + Dünya + Ekonomi)...")
        news_items = self.fetch_latest_news()

        from db_utils import get_db_connection
        try:
            # Use data/ relative to script or parent depending on layout
            conn = get_db_connection()
            cursor = conn.cursor()

            # AI ÖĞRENIM İÇİN NEWS TABLOSU OLUŞTUR (yoksa)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS news_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT,
                    source TEXT,
                    title TEXT,
                    url TEXT,
                    ai_analysis TEXT,
                    sentiment_score INTEGER,
                    created_at TEXT,
                    UNIQUE(title)
                )
            """)

            for item in news_items:
                # Daha önce kaydedilmiş mi kontrol et (aynı başlık)
                cursor.execute("SELECT id FROM news_data WHERE title = ?", (item['title'],))
                if cursor.fetchone():
                    continue  # Zaten var, atla

                # AI ile analiz yap
                analysis, score = self.analyze_sentiment(item)
                logger.info(f"Haber Analizi [{item['category']}]: {analysis}")

                # VERİTABANINA KAYDET - AI ÖĞRENIM İÇİN
                cursor.execute("""
                    INSERT INTO news_data (category, source, title, url, ai_analysis, sentiment_score, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    item['category'],
                    item['source'],
                    item['title'],
                    item['url'],
                    analysis,
                    score,
                    datetime.now().isoformat()
                ))

                # System events'e de kaydet (mevcut log sistemi için)
                cursor.execute("""
                    INSERT INTO system_events (event_type, message, severity, created_at)
                    VALUES (?, ?, ?, ?)
                """, (
                    "news_analysis",
                    f"[{item['category']}] {analysis}",
                    "INFO",
                    datetime.now().isoformat()
                ))

                # Kritik haber ise Telegram'a gönder (score >= 70 veya <= -70)
                if self.notifier and (abs(score) >= 70):
                    emoji = "🚀" if score > 0 else "⚠️"
                    self.notifier.send_message(
                        f"{emoji} *KRİTİK HABER - [{item['category']}]*\n\n"
                        f"*{item['source']}*\n{item['title'][:100]}...\n\n"
                        f"{analysis}\n\n"
                        f"🔗 {item['url']}"
                    )

            conn.commit()
            conn.close()
            logger.info(f"✅ {len(news_items)} haber veritabanına kaydedildi (AI öğrenim için)")
        except Exception as e:
            logger.error(f"News Analysis DB Error: {e}")

if __name__ == "__main__":
    analyzer = GlobalNewsAnalyzer()
    analyzer.run_cycle()
