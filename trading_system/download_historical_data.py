#!/usr/bin/env python3
"""
Kapsamlı Veri İndirici - Top 100 Coin
2008'den bu yana tüm geçmiş verileri indirir
"""

import requests
import sqlite3
import pandas as pd
from datetime import datetime, timedelta
import time
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class HistoricalDataDownloader:
    """Geçmiş veri indirici"""
    
    def __init__(self, db_path: str = "data/trading.db"):
        self.db_path = db_path
        self.base_url = "https://api.coingecko.com/api/v3"
        
    def get_top_100_coins(self):
        """Top 100 coin listesini al"""
        try:
            url = f"{self.base_url}/coins/markets"
            params = {
                'vs_currency': 'usd',
                'order': 'market_cap_desc',
                'per_page': 100,
                'page': 1,
                'sparkline': False
            }
            
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            coins = response.json()
            logger.info(f"✅ {len(coins)} coin bilgisi alındı")
            
            return [(coin['id'], coin['symbol'].upper(), coin['name']) for coin in coins]
            
        except Exception as e:
            logger.error(f"Coin listesi alınamadı: {e}")
            return []
    
    def download_historical_data(self, coin_id: str, symbol: str, days: int = 'max'):
        """
        Bir coin için geçmiş verileri indir
        
        Args:
            coin_id: CoinGecko coin ID
            symbol: Coin sembolü
            days: Kaç günlük veri (max = tüm tarih)
        """
        try:
            url = f"{self.base_url}/coins/{coin_id}/market_chart"
            params = {
                'vs_currency': 'usd',
                'days': days,
                'interval': 'daily'
            }
            
            logger.info(f"📥 {symbol} verisi indiriliyor...")
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            # Verileri işle
            prices = data.get('prices', [])
            volumes = data.get('total_volumes', [])
            market_caps = data.get('market_caps', [])
            
            records = []
            for i, (timestamp, price) in enumerate(prices):
                date = datetime.fromtimestamp(timestamp / 1000)
                volume = volumes[i][1] if i < len(volumes) else 0
                market_cap = market_caps[i][1] if i < len(market_caps) else 0
                
                records.append({
                    'symbol': symbol,
                    'coin_id': coin_id,
                    'timestamp': date.isoformat(),
                    'price': price,
                    'volume': volume,
                    'market_cap': market_cap
                })
            
            logger.info(f"✅ {symbol}: {len(records)} günlük veri indirildi")
            return records
            
        except Exception as e:
            logger.error(f"❌ {symbol} veri indirme hatası: {e}")
            return []
    
    def save_to_database(self, records: list):
        """Verileri veritabanına kaydet"""
        if not records:
            return
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Historical data tablosu oluştur
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS historical_prices (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    coin_id TEXT NOT NULL,
                    timestamp TIMESTAMP NOT NULL,
                    price REAL NOT NULL,
                    volume REAL,
                    market_cap REAL,
                    UNIQUE(symbol, timestamp)
                )
            """)
            
            # Index oluştur
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_symbol_timestamp 
                ON historical_prices(symbol, timestamp)
            """)
            
            # Verileri ekle
            for record in records:
                cursor.execute("""
                    INSERT OR REPLACE INTO historical_prices 
                    (symbol, coin_id, timestamp, price, volume, market_cap)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    record['symbol'],
                    record['coin_id'],
                    record['timestamp'],
                    record['price'],
                    record['volume'],
                    record['market_cap']
                ))
            
            conn.commit()
            conn.close()
            
            logger.info(f"💾 {len(records)} kayıt veritabanına eklendi")
            
        except Exception as e:
            logger.error(f"Veritabanı kayıt hatası: {e}")
    
    def download_all_coins(self, max_coins: int = 100):
        """Tüm coinlerin verilerini indir"""
        print("=" * 70)
        print("📊 KAPSAMLI VERİ İNDİRME - TOP 100 COİN")
        print("=" * 70)
        print()
        
        # Top 100 coin listesi
        coins = self.get_top_100_coins()
        
        if not coins:
            print("❌ Coin listesi alınamadı!")
            return
        
        print(f"📋 {len(coins)} coin bulundu")
        print(f"⏳ İndirme başlıyor... (Bu işlem 30-60 dakika sürebilir)")
        print()
        
        total_records = 0
        successful = 0
        failed = 0
        
        for i, (coin_id, symbol, name) in enumerate(coins[:max_coins], 1):
            print(f"[{i}/{min(max_coins, len(coins))}] {symbol} ({name})")
            
            # Verileri indir
            records = self.download_historical_data(coin_id, symbol, days='max')
            
            if records:
                # Veritabanına kaydet
                self.save_to_database(records)
                total_records += len(records)
                successful += 1
            else:
                failed += 1
            
            # Rate limiting - CoinGecko API limiti
            if i % 10 == 0:
                print(f"\n⏸️  10 coin indirildi, 60 saniye bekleniyor...")
                time.sleep(60)
            else:
                time.sleep(6)  # Her istek arası 6 saniye
        
        print()
        print("=" * 70)
        print("✅ İNDİRME TAMAMLANDI!")
        print("=" * 70)
        print(f"📊 Toplam Coin: {successful + failed}")
        print(f"✅ Başarılı: {successful}")
        print(f"❌ Başarısız: {failed}")
        print(f"💾 Toplam Kayıt: {total_records:,}")
        print()
        print("Veritabanı: data/trading.db")
        print("Tablo: historical_prices")
        print("=" * 70)
    
    def get_statistics(self):
        """Veritabanı istatistiklerini göster"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Toplam kayıt
            cursor.execute("SELECT COUNT(*) FROM historical_prices")
            total_records = cursor.fetchone()[0]
            
            # Coin sayısı
            cursor.execute("SELECT COUNT(DISTINCT symbol) FROM historical_prices")
            total_coins = cursor.fetchone()[0]
            
            # Tarih aralığı
            cursor.execute("SELECT MIN(timestamp), MAX(timestamp) FROM historical_prices")
            min_date, max_date = cursor.fetchone()
            
            # En çok verisi olan coinler
            cursor.execute("""
                SELECT symbol, COUNT(*) as count 
                FROM historical_prices 
                GROUP BY symbol 
                ORDER BY count DESC 
                LIMIT 10
            """)
            top_coins = cursor.fetchall()
            
            conn.close()
            
            print("=" * 70)
            print("📊 VERİTABANI İSTATİSTİKLERİ")
            print("=" * 70)
            print(f"💾 Toplam Kayıt: {total_records:,}")
            print(f"🪙 Toplam Coin: {total_coins}")
            print(f"📅 Tarih Aralığı: {min_date} → {max_date}")
            print()
            print("🏆 En Çok Verisi Olan Coinler:")
            for symbol, count in top_coins:
                print(f"   {symbol}: {count:,} gün")
            print("=" * 70)
            
        except Exception as e:
            logger.error(f"İstatistik hatası: {e}")


def main():
    """Ana fonksiyon"""
    downloader = HistoricalDataDownloader()
    
    print()
    print("🤖 KAPSAMLI VERİ İNDİRİCİ")
    print()
    print("Bu script top 100 coin için 2008'den bu yana")
    print("tüm geçmiş fiyat verilerini indirecek.")
    print()
    print("⚠️  UYARI:")
    print("  - İndirme 30-60 dakika sürebilir")
    print("  - İnternet bağlantısı gereklidir")
    print("  - CoinGecko API ücretsiz limitleri vardır")
    print()
    
    choice = input("Devam etmek istiyor musunuz? (E/H): ")
    
    if choice.upper() == 'E':
        # Önce mevcut istatistikleri göster
        print("\n📊 Mevcut Durum:")
        downloader.get_statistics()
        print()
        
        # İndirmeye başla
        downloader.download_all_coins(max_coins=100)
        
        # Sonuç istatistikleri
        print("\n📊 Güncel Durum:")
        downloader.get_statistics()
    else:
        print("\n❌ İndirme iptal edildi.")


if __name__ == "__main__":
    main()
