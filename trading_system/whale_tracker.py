"""
Whale Tracker - Balina Hareketleri Takip Sistemi
- Büyük transferleri tespit et
- Borsalara/borsalardan para akışını izle
- Balina wallet'larını takip et
- AI için sinyal üret
"""

import requests
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from collections import defaultdict

logger = logging.getLogger(__name__)

class WhaleTracker:
    """Balina (whale) hareketlerini takip eden sistem"""

    def __init__(self):
        # Whale Alert API (ücretsiz plan: 10 request/hour)
        self.whale_alert_api = "https://api.whale-alert.io/v1/transactions"
        self.whale_alert_key = "your_api_key_here"  # config/.env'den alınacak

        # CryptoQuant ve Glassnode alternatif (ücretsiz public endpoints)
        self.use_free_sources = True

        # Büyük transfer eşikleri (USD)
        self.thresholds = {
            'BTC': 1_000_000,      # $1M+
            'ETH': 500_000,        # $500K+
            'altcoin': 100_000     # $100K+
        }

        # Cache
        self.recent_transfers = []
        self.exchange_flows = defaultdict(lambda: {'inflow': 0, 'outflow': 0})
        self.last_update = None

    def get_whale_transactions(self, limit: int = 20) -> List[Dict]:
        """
        Son whale transactions (büyük transferler)
        Whale Alert API alternatifi - Binance Recent Trades ile tahmin
        """
        whale_txs = []

        try:
            # Binance'den büyük işlemleri analiz et
            # Not: Gerçek whale tracking için Whale Alert premium gerekir
            # Burada hacim ve fiyat hareketlerinden tahmin yapıyoruz

            import ccxt
            exchange = ccxt.binance()

            # BTC ve ETH için büyük hacimli trades
            symbols = ['BTC/USDT', 'ETH/USDT', 'SOL/USDT', 'BNB/USDT', 'XRP/USDT', 'WIF/USDT', 'PEPE/USDT', 'DOGE/USDT', 'AVAX/USDT']
            for symbol in symbols:
                try:
                    trades = exchange.fetch_trades(symbol, limit=500)

                    # Büyük işlemleri filtrele (> $50K)
                    for trade in trades:
                        value_usd = trade['amount'] * trade['price']

                        # $10K üzeri işlemler (Daha aktif veri için eşiği düşürdük)
                        if value_usd >= 10_000:
                            whale_txs.append({
                                'symbol': symbol.replace('/USDT', ''),
                                'amount': trade['amount'],
                                'price': trade['price'],
                                'value_usd': value_usd,
                                'side': 'buy' if trade['side'] == 'buy' else 'sell',
                                'timestamp': datetime.fromtimestamp(trade['timestamp'] / 1000).isoformat(),
                                'source': 'Binance Large Trade'
                            })

                    logger.debug(f"✅ {symbol} whale trades analiz edildi")

                except Exception as e:
                    logger.debug(f"Trade analiz hatası {symbol}: {e}")

        except Exception as e:
            logger.error(f"Whale transaction hatası: {e}")

        # En büyük işlemleri sırala
        whale_txs.sort(key=lambda x: x['value_usd'], reverse=True)

        return whale_txs[:limit]

    def get_exchange_netflow(self) -> Dict:
        """
        Borsa net flow analizi
        Borsaya para girişi (potansiyel satış) vs borsadan çıkış (potansiyel hodl)
        """
        netflow_data = {}

        try:
            # Binance'den volume verileriyle tahmin
            import ccxt
            exchange = ccxt.binance()

            # Major coins için 24h volume analizi
            for symbol in ['BTC/USDT', 'ETH/USDT', 'SOL/USDT', 'XRP/USDT']:
                try:
                    ticker = exchange.fetch_ticker(symbol)
                    volume_24h = ticker.get('quoteVolume', 0)  # USD volume
                    price_change = ticker.get('percentage', 0)

                    # Basit heuristik:
                    # Fiyat düşüyor + yüksek hacim = Borsa'ya giriş (satış baskısı)
                    # Fiyat yükseliyor + yüksek hacim = Borsa'dan çıkış (alım baskısı)

                    if price_change < -2:  # %2'den fazla düşüş
                        netflow = 'INFLOW'  # Borsaya giriş (satış)
                        sentiment = 'bearish'
                        score = -20
                    elif price_change > 2:  # %2'den fazla yükseliş
                        netflow = 'OUTFLOW'  # Borsadan çıkış (alım/hodl)
                        sentiment = 'bullish'
                        score = +20
                    else:
                        netflow = 'NEUTRAL'
                        sentiment = 'neutral'
                        score = 0

                    netflow_data[symbol.replace('/USDT', '')] = {
                        'netflow': netflow,
                        'volume_24h_usd': volume_24h,
                        'price_change_pct': price_change,
                        'sentiment': sentiment,
                        'score': score
                    }

                except Exception as e:
                    logger.debug(f"Netflow analiz hatası {symbol}: {e}")

        except Exception as e:
            logger.error(f"Exchange netflow hatası: {e}")

        return netflow_data

    def analyze_whale_activity(self) -> Dict:
        """
        Whale aktivitesi analizi ve AI için sinyal üretimi
        """
        # Cache kontrolü (10 dakikada bir güncelle)
        if self.last_update:
            time_diff = (datetime.now() - self.last_update).seconds
            if time_diff < 120:  # 2 dakika
                logger.debug("🐋 Whale data cache'den alındı")
                return self._get_cached_analysis()

        whale_txs = self.get_whale_transactions(limit=10)
        exchange_flows = self.get_exchange_netflow()

        # Analiz
        total_whale_value = sum(tx['value_usd'] for tx in whale_txs)
        buy_pressure = sum(tx['value_usd'] for tx in whale_txs if tx['side'] == 'buy')
        sell_pressure = sum(tx['value_usd'] for tx in whale_txs if tx['side'] == 'sell')

        # Whale sentiment skoru
        if buy_pressure > sell_pressure * 1.5:
            whale_sentiment = 'STRONG_BUY'
            whale_score = +30
            advice = "Balinalar alıyor - Güçlü alış baskısı"
        elif buy_pressure > sell_pressure:
            whale_sentiment = 'BUY'
            whale_score = +15
            advice = "Balinalar net alımda"
        elif sell_pressure > buy_pressure * 1.5:
            whale_sentiment = 'STRONG_SELL'
            whale_score = -30
            advice = "Balinalar satıyor - Satış baskısı var"
        elif sell_pressure > buy_pressure:
            whale_sentiment = 'SELL'
            whale_score = -15
            advice = "Balinalar net satışta"
        else:
            whale_sentiment = 'NEUTRAL'
            whale_score = 0
            advice = "Balina aktivitesi dengeli"

        # Exchange flow skoru
        exchange_score = sum(flow['score'] for flow in exchange_flows.values()) / len(exchange_flows) if exchange_flows else 0

        # Birleşik skor
        total_score = whale_score + exchange_score

        result = {
            'whale_transactions': whale_txs[:5],  # Son 5 büyük işlem
            'total_whale_value_usd': total_whale_value,
            'buy_pressure_usd': buy_pressure,
            'sell_pressure_usd': sell_pressure,
            'whale_sentiment': whale_sentiment,
            'whale_score': whale_score,
            'exchange_flows': exchange_flows,
            'exchange_score': exchange_score,
            'total_score': total_score,
            'advice': advice,
            'last_update': datetime.now().isoformat()
        }

        # Cache güncelle
        self.last_update = datetime.now()
        self._cached_analysis = result

        logger.info(f"🐋 Whale Analysis: {whale_sentiment} (Score: {int(total_score):+d})")
        logger.info(f"   Buy Pressure: ${buy_pressure:,.0f} | Sell Pressure: ${sell_pressure:,.0f}")

        # VERİTABANINA KAYDET
        self._save_to_database(result)

        return result

    def _save_to_database(self, whale_data: Dict):
        """Whale verilerini veritabanına kaydet - AI öğrenim için"""
        try:
            from db_utils import get_db_connection
            conn = get_db_connection()
            cursor = conn.cursor()

            # Whale data tablosu oluştur
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS whale_activity (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    whale_sentiment TEXT,
                    whale_score INTEGER,
                    buy_pressure_usd REAL,
                    sell_pressure_usd REAL,
                    total_whale_value_usd REAL,
                    advice TEXT,
                    created_at TEXT
                )
            """)

            # Whale aktivitesini kaydet
            cursor.execute("""
                INSERT INTO whale_activity (
                    whale_sentiment, whale_score, buy_pressure_usd, sell_pressure_usd,
                    total_whale_value_usd, advice, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                whale_data['whale_sentiment'],
                int(whale_data['whale_score']),
                whale_data['buy_pressure_usd'],
                whale_data['sell_pressure_usd'],
                whale_data['total_whale_value_usd'],
                whale_data['advice'],
                datetime.now().isoformat()
            ))

            conn.commit()
            conn.close()
            logger.debug("✅ Whale data veritabanına kaydedildi")
        except Exception as e:
            logger.error(f"Whale DB kayıt hatası: {e}")

    def _get_cached_analysis(self) -> Dict:
        """Cache'den analiz al"""
        if hasattr(self, '_cached_analysis'):
            return self._cached_analysis
        return {}

    def format_for_ai(self, whale_data: Dict) -> str:
        """AI için whale data formatla"""
        if not whale_data:
            return ""

        lines = []
        lines.append("🐋 WHALE (BALINA) AKTİVİTESİ:")
        lines.append(f"\nGenel Durum: {whale_data['whale_sentiment']}")
        lines.append(f"Whale Score: {whale_data['whale_score']:+d}/100")
        lines.append(f"Tavsiye: {whale_data['advice']}")

        if whale_data['whale_transactions']:
            lines.append(f"\n💰 SON BÜYÜK İŞLEMLER:")
            for tx in whale_data['whale_transactions'][:3]:
                side_emoji = "🟢" if tx['side'] == 'buy' else "🔴"
                lines.append(f"  {side_emoji} {tx['symbol']}: ${tx['value_usd']:,.0f} ({tx['side'].upper()})")

        if whale_data['exchange_flows']:
            lines.append(f"\n🏦 BORSA AKIŞI:")
            for coin, flow in list(whale_data['exchange_flows'].items())[:3]:
                emoji = "📈" if flow['netflow'] == 'OUTFLOW' else "📉" if flow['netflow'] == 'INFLOW' else "➡️"
                lines.append(f"  {emoji} {coin}: {flow['netflow']} (Hacim: ${flow['volume_24h_usd']:,.0f})")

        lines.append(f"\n🎯 Toplam Whale Skor: {int(whale_data['total_score']):+d}/100")

        return "\n".join(lines)

    def get_whale_signals_for_coin(self, symbol: str) -> Dict:
        """
        Belirli bir coin için whale sinyalleri
        """
        analysis = self.analyze_whale_activity()

        # Bu coin'e özel whale aktivitesi
        coin_symbol = symbol.replace('/USDT', '')

        # Exchange flow kontrolü
        coin_flow = analysis.get('exchange_flows', {}).get(coin_symbol, {})

        # Whale transactions kontrolü
        coin_whale_txs = [tx for tx in analysis.get('whale_transactions', [])
                          if tx['symbol'] == coin_symbol]

        if coin_whale_txs:
            total_buy = sum(tx['value_usd'] for tx in coin_whale_txs if tx['side'] == 'buy')
            total_sell = sum(tx['value_usd'] for tx in coin_whale_txs if tx['side'] == 'sell')

            if total_buy > total_sell:
                return {
                    'has_whale_activity': True,
                    'signal': 'BUY',
                    'score': +25,
                    'reason': f"Balinalar {coin_symbol} alıyor (${total_buy:,.0f})"
                }
            else:
                return {
                    'has_whale_activity': True,
                    'signal': 'SELL',
                    'score': -25,
                    'reason': f"Balinalar {coin_symbol} satıyor (${total_sell:,.0f})"
                }

        # Exchange flow sinyali
        if coin_flow:
            return {
                'has_whale_activity': True,
                'signal': coin_flow['sentiment'],
                'score': coin_flow['score'],
                'reason': f"{coin_symbol} borsa akışı: {coin_flow['netflow']}"
            }

        return {
            'has_whale_activity': False,
            'signal': 'NEUTRAL',
            'score': 0,
            'reason': 'Belirgin whale aktivitesi yok'
        }


if __name__ == "__main__":
    # Test
    logging.basicConfig(level=logging.INFO)
    tracker = WhaleTracker()

    print("\n" + "="*80)
    print("WHALE TRACKER TESTİ")
    print("="*80)

    analysis = tracker.analyze_whale_activity()
    print(tracker.format_for_ai(analysis))

    print("\n" + "="*80)
    print("BTC İÇİN WHALE SİNYALİ")
    print("="*80)
    btc_signal = tracker.get_whale_signals_for_coin('BTC/USDT')
    print(btc_signal)
    print("="*80)
