"""
Çoklu Sembol Tarayıcı
TÜM Binance coinlerini sürekli izler - Rate limit yönetimi ile
"""

import asyncio
import ccxt
from typing import Dict, List, Optional, Set
from datetime import datetime, timedelta
from collections import defaultdict
import logging
from dataclasses import dataclass
import time

logger = logging.getLogger(__name__)


@dataclass
class RateLimitManager:
    """API rate limit yöneticisi"""
    max_requests_per_minute: int = 1200  # Binance limiti
    max_weight_per_minute: int = 6000    # Binance weight limiti

    def __post_init__(self):
        self.request_times: List[float] = []
        self.weight_used: List[tuple] = []  # (timestamp, weight)

    def can_make_request(self, weight: int = 1) -> bool:
        """İstek yapılabilir mi?"""
        now = time.time()

        # Son 1 dakikadaki istekleri temizle
        self.request_times = [t for t in self.request_times if now - t < 60]
        self.weight_used = [(t, w) for t, w in self.weight_used if now - t < 60]

        # Kontroller
        current_requests = len(self.request_times)
        current_weight = sum(w for _, w in self.weight_used)

        can_request = (
            current_requests < self.max_requests_per_minute and
            current_weight + weight < self.max_weight_per_minute
        )

        return can_request

    def record_request(self, weight: int = 1):
        """İsteği kaydet"""
        now = time.time()
        self.request_times.append(now)
        self.weight_used.append((now, weight))

    async def wait_if_needed(self, weight: int = 1):
        """Gerekirse bekle"""
        while not self.can_make_request(weight):
            await asyncio.sleep(0.1)

        self.record_request(weight)


class MultiSymbolScanner:
    """
    TÜM Binance coinlerini paralel olarak izler
    Akıllı önceliklendirme ve rate limit yönetimi
    """

    def __init__(self, db_manager):
        self.db = db_manager
        self.exchange = ccxt.binance({'enableRateLimit': True})

        # Rate limit yönetimi
        self.rate_limiter = RateLimitManager()

        # Taranacak semboller
        self.all_symbols: List[str] = []
        self.priority_symbols: Set[str] = set()  # Yüksek hacimli
        self.active_symbols: Set[str] = set()    # Aktif trading yapılan

        # Tarama durumu
        self.last_scan_times: Dict[str, datetime] = {}
        self.scan_intervals: Dict[str, int] = {}  # Sembol bazlı tarama sıklığı

        # İstatistikler
        self.stats = {
            'toplam_tarama': 0,
            'basarili_tarama': 0,
            'basarisiz_tarama': 0,
            'son_tarama_suresi': 0
        }

    async def initialize(self):
        """Sistemi başlat - tüm sembolleri yükle"""
        logger.info("Tüm Binance sembolleri yükleniyor...")

        try:
            await self.rate_limiter.wait_if_needed(weight=10)

            # Tüm USDT paritelerini al
            markets = self.exchange.load_markets()

            usdt_pairs = [
                symbol for symbol, market in markets.items()
                if market['quote'] == 'USDT' and market['active']
            ]

            logger.info(f"{len(usdt_pairs)} USDT pariteşi bulundu")

            # 24h hacim bilgilerini al
            await self.rate_limiter.wait_if_needed(weight=40)
            tickers = self.exchange.fetch_tickers(usdt_pairs)

            # Hacme göre sırala
            sorted_symbols = sorted(
                usdt_pairs,
                key=lambda s: tickers.get(s, {}).get('quoteVolume', 0),
                reverse=True
            )

            self.all_symbols = sorted_symbols

            # İlk 50'yi öncelikli yap (yüksek hacimli)
            self.priority_symbols = set(sorted_symbols[:50])

            # Veritabanına kaydet
            for symbol in sorted_symbols[:100]:  # İlk 100'ü DB'ye kaydet
                ticker = tickers.get(symbol, {})
                base, quote = symbol.split('/')

                sembol_id = self.db.kaydet_sembol(symbol, base, quote)

                if sembol_id:
                    self.db.guncelle_sembol_istatistikleri(
                        symbol,
                        ticker.get('quoteVolume', 0),
                        ticker.get('percentage', 0)
                    )

            # Tarama sıklıklarını belirle
            self._set_scan_intervals()

            logger.info(f"Sistem hazır: {len(self.all_symbols)} sembol izlenecek")
            logger.info(f"Öncelikli semboller: {len(self.priority_symbols)}")

        except Exception as e:
            logger.error(f"Başlatma hatası: {e}")

    def _set_scan_intervals(self):
        """Her sembol için tarama sıklığını belirle"""
        for i, symbol in enumerate(self.all_symbols):
            if symbol in self.priority_symbols:
                # Öncelikli: her 5 dakika
                self.scan_intervals[symbol] = 5
            elif i < 100:
                # İlk 100: her 15 dakika
                self.scan_intervals[symbol] = 15
            elif i < 200:
                # İlk 200: her 30 dakika
                self.scan_intervals[symbol] = 30
            else:
                # Diğerleri: her 60 dakika
                self.scan_intervals[symbol] = 60

    async def scan_symbol(self, symbol: str) -> Optional[Dict]:
        """
        Tek bir sembolü tara

        Returns:
            {
                'symbol': str,
                'price': float,
                'volume_24h': float,
                'change_24h': float,
                'needs_analysis': bool  # Detaylı analiz gerekli mi?
            }
        """
        try:
            # Rate limit kontrol
            await self.rate_limiter.wait_if_needed(weight=1)

            # Ticker al
            ticker = self.exchange.fetch_ticker(symbol)

            result = {
                'symbol': symbol,
                'price': ticker['last'],
                'volume_24h': ticker['quoteVolume'],
                'change_24h': ticker['percentage'],
                'high_24h': ticker['high'],
                'low_24h': ticker['low'],
                'timestamp': datetime.now(),
                'needs_analysis': False
            }

            # Detaylı analiz gerekli mi? (büyük değişiklikler)
            if abs(ticker['percentage']) > 5:  # %5+ değişim
                result['needs_analysis'] = True
                logger.info(f"{symbol}: %{ticker['percentage']:.2f} değişim - Detaylı analiz gerekli")

            if symbol in self.priority_symbols:
                result['needs_analysis'] = True  # Öncelikli semboller her zaman analiz edilir

            self.stats['basarili_tarama'] += 1
            return result

        except Exception as e:
            logger.debug(f"{symbol} tarama hatası: {e}")
            self.stats['basarisiz_tarama'] += 1
            return None

    async def scan_batch(self, symbols: List[str], batch_size: int = 10):
        """Sembolleri toplu tara"""
        results = []

        # Batch'lere böl
        for i in range(0, len(symbols), batch_size):
            batch = symbols[i:i + batch_size]

            # Paralel tara
            tasks = [self.scan_symbol(symbol) for symbol in batch]
            batch_results = await asyncio.gather(*tasks, return_exceptions=True)

            # Sonuçları topla
            for result in batch_results:
                if isinstance(result, dict):
                    results.append(result)

            # Rate limit için kısa bekleme
            await asyncio.sleep(0.1)

        return results

    async def continuous_scan(self):
        """Sürekli tarama döngüsü"""
        logger.info("Sürekli tarama başlatılıyor...")

        scan_count = 0

        while True:
            try:
                start_time = time.time()
                scan_count += 1

                logger.info(f"\n{'='*80}")
                logger.info(f"Tarama #{scan_count} başlıyor...")
                logger.info(f"{'='*80}")

                # Taranacak sembolleri belirle
                now = datetime.now()
                symbols_to_scan = []

                for symbol in self.all_symbols:
                    last_scan = self.last_scan_times.get(symbol)
                    interval = self.scan_intervals.get(symbol, 60)

                    if last_scan is None or \
                       (now - last_scan).total_seconds() >= interval * 60:
                        symbols_to_scan.append(symbol)

                if not symbols_to_scan:
                    logger.info("Taranacak sembol yok, bekleniyor...")
                    await asyncio.sleep(60)
                    continue

                logger.info(f"{len(symbols_to_scan)} sembol taranacak")

                # Toplu tara
                results = await self.scan_batch(symbols_to_scan, batch_size=10)

                # Tarama zamanlarını güncelle
                for symbol in symbols_to_scan:
                    self.last_scan_times[symbol] = now

                # Detaylı analiz gereken sembolleri filtrele
                needs_analysis = [r for r in results if r and r.get('needs_analysis')]

                logger.info(f"{len(results)} sembol tarandı")
                logger.info(f"{len(needs_analysis)} sembol detaylı analize alınacak")

                # İstatistikleri güncelle
                scan_duration = time.time() - start_time
                self.stats['toplam_tarama'] = scan_count
                self.stats['son_tarama_suresi'] = scan_duration

                logger.info(f"Tarama süresi: {scan_duration:.2f} saniye")
                logger.info(f"Rate limit durumu: {len(self.rate_limiter.request_times)}/1200 istek")

                # Detaylı analiz gerekenleri döndür
                yield needs_analysis

                # Kısa bekleme
                await asyncio.sleep(30)

            except Exception as e:
                logger.error(f"Tarama döngüsü hatası: {e}")
                await asyncio.sleep(60)

    def get_stats(self) -> Dict:
        """İstatistikleri al"""
        return {
            **self.stats,
            'toplam_sembol': len(self.all_symbols),
            'oncelikli_sembol': len(self.priority_symbols),
            'aktif_sembol': len(self.active_symbols),
            'basari_orani': (
                self.stats['basarili_tarama'] /
                max(self.stats['toplam_tarama'], 1) * 100
            )
        }


# Test
if __name__ == "__main__":
    from database.db_manager import DatabaseManager

    async def test():
        db = DatabaseManager()
        scanner = MultiSymbolScanner(db)

        await scanner.initialize()

        # İlk taramayı yap
        async for results in scanner.continuous_scan():
            print(f"\n{len(results)} sembol detaylı analize alındı:")
            for r in results[:5]:
                print(f"  {r['symbol']}: ${r['price']:.2f} (%{r['change_24h']:+.2f})")

            # Test için 1 döngü sonra dur
            break

        stats = scanner.get_stats()
        print(f"\nİstatistikler: {stats}")

    asyncio.run(test())
