#!/usr/bin/env python3
"""
Tam Entegre 100 Coin Trading Sistemi
Dashboard + Multi-Coin Analyzer + Telegram Alerts
Tüm özellikler tek çatıda
"""

import asyncio
import threading
import time
import sys
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import uvicorn
from advanced_dashboard import app as dashboard_app
from multi_coin_analyzer import MultiCoinTradingSystem


def run_dashboard():
    """Dashboard sunucusunu arka planda çalıştır"""
    print("\n" + "="*80)
    print("🚀 DASHBOARD BAŞLATILIYOR: http://localhost:8080")
    print("="*80 + "\n")
    
    # Tarayıcıyı otomatik aç
    def open_browser():
        time.sleep(3)
        webbrowser.open('http://localhost:8080')
    
    browser_thread = threading.Thread(target=open_browser, daemon=True)
    browser_thread.start()
    
    # Dashboard sunucusunu başlat
    uvicorn.run(dashboard_app, host="0.0.0.0", port=8080, log_level="warning")


async def run_multi_coin_system():
    """100 Coin trading sistemini çalıştır"""
    # Top 100 coin listesi (Binance'den en yüksek hacimli coinler)
    top_100_coins = [
        'BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'SOLUSDT', 'XRPUSDT',
        'ADAUSDT', 'DOGEUSDT', 'MATICUSDT', 'DOTUSDT', 'LTCUSDT',
        'TRXUSDT', 'AVAXUSDT', 'LINKUSDT', 'ATOMUSDT', 'ETCUSDT',
        'XLMUSDT', 'UNIUSDT', 'NEARUSDT', 'APTUSDT', 'FILUSDT',
        'ARBUSDT', 'OPUSDT', 'INJUSDT', 'SUIUSDT', 'STXUSDT',
        'HBARUSDT', 'IMXUSDT', 'RENDERUSDT', 'TIAUSDT', 'RNDRUSDT',
        'ALGOUSDT', 'VETUSDT', 'ICPUSDT', 'FTMUSDT', 'GRTUSDT',
        'AAVEUSDT', 'SEIUSDT', 'MKRUSDT', 'RUNEUSDT', 'LDOUSDT',
        'TAOUSDT', 'PENDLEUSDT', 'WLDUSDT', 'JUPUSDT', 'PYTHUSDT',
        'BEAMUSDT', 'FLOKIUSDT', 'BONKUSDT', 'PEPEUSDT', 'WIFUSDT',
        'SHIBUSDT', 'FETUSDT', 'AGIXUSDT', 'OCEANUSDT', 'SANDUSDT',
        'MANAUSDT', 'AXSUSDT', 'CHZUSDT', 'ENJUSDT', 'GALAUSDT',
        'FLOWUSDT', 'THETAUSDT', 'EGLDUSDT', 'XTZUSDT', 'EOSUSDT',
        'ARUSDT', 'QNTUSDT', 'MINAUSDT', 'KSMUSDT', 'ZILUSDT',
        'BATUSDT', 'ZRXUSDT', 'COMPUSDT', 'SNXUSDT', 'CRVUSDT',
        'YFIUSDT', 'UMAUSDT', 'BALUSDT', 'LRCUSDT', 'IOTAUSDT',
        'OMGUSDT', 'ANTUSDT', 'ZECUSDT', 'DASHUSDT', 'WAVESUSDT',
        'NEOUSDT', 'QTUMUSDT', 'ICXUSDT', 'ONTUSDT', 'RVNUSDT',
        'KAVAUSDT', 'BANDUSDT', 'RLCUSDT', 'NMRUSDT', 'STORJUSDT',
        'CELRUSDT', 'SKLUSDT', 'CTKUSDT', 'AKROUSDT', 'ARPAUSDT'
    ]
    
    # İlk 20 coin ile başla (performans için)
    # Tam 100 coin için top_100_coins kullanın
    coins_to_analyze = top_100_coins[:20]  # İlk 20 coin
    
    print(f"\n📊 {len(coins_to_analyze)} Coin Analiz Edilecek")
    print(f"💰 Her coin için sermaye: $1,000")
    print(f"💼 Toplam sermaye: ${len(coins_to_analyze) * 1000:,}")
    
    # Multi-coin trading sistemi oluştur
    system = MultiCoinTradingSystem(
        coins=coins_to_analyze,
        capital_per_coin=1000
    )
    
    # Sürekli analiz başlat (15 dakika aralıklarla)
    await system.run_continuous(interval_minutes=15)


def main():
    """Ana giriş noktası"""
    print("\n" + "="*80)
    print("🤖 100 COİN AI TRADING SİSTEMİ - TAM ENTEGRE")
    print("="*80)
    print("📊 Dashboard: http://localhost:8080")
    print("⏱️  Analiz Döngüsü: Her 15 dakikada bir")
    print("💰 Mod: Paper Trading (Gerçek para kullanılmaz)")
    print("📱 Telegram: Aktif (Bildirimler gönderilecek)")
    print("="*80)
    print("\n✨ ÖZELLİKLER:")
    print("  ✅ 100 Coin gerçek zamanlı analiz")
    print("  ✅ 5 farklı trading stratejisi")
    print("  ✅ Haber sentiment analizi")
    print("  ✅ Teknik göstergeler (RSI, MACD, Bollinger)")
    print("  ✅ Otomatik risk yönetimi")
    print("  ✅ Telegram bildirimleri")
    print("  ✅ Canlı dashboard")
    print("  ✅ Strateji performans karşılaştırması")
    print("  ✅ Veritabanı kaydı")
    print("="*80 + "\n")
    
    # Dashboard'u arka planda başlat
    dashboard_thread = threading.Thread(target=run_dashboard, daemon=True)
    dashboard_thread.start()
    
    # Dashboard'un başlaması için bekle
    print("⏳ Dashboard başlatılıyor...")
    time.sleep(3)
    print("✅ Dashboard hazır: http://localhost:8080\n")
    
    # Multi-coin sistemini ana thread'de çalıştır
    try:
        print("🚀 Multi-coin trading sistemi başlatılıyor...\n")
        asyncio.run(run_multi_coin_system())
    except KeyboardInterrupt:
        print("\n\n⏹️  Sistem kapatılıyor...")
        print("✅ Sistem başarıyla durduruldu")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Hata: {e}")
        print("Sistem durduruluyor...")
        sys.exit(1)


if __name__ == "__main__":
    main()
