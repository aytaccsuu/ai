"""
Tam Entegre Trading Sistemi - Türkçe Dashboard ile
Tüm özellikler tek çatıda çalışır
"""

import asyncio
import threading
import time
import sys
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import uvicorn
from turkish_dashboard import app as dashboard_app, system_status
from main import TradingSystem


def run_dashboard():
    """Dashboard sunucusunu arka planda çalıştır"""
    print("\n" + "="*80)
    print("🚀 TÜRKÇE DASHBOARD BAŞLATILIYOR: http://localhost:8080")
    print("="*80 + "\n")
    
    # Tarayıcıyı otomatik aç
    def open_browser():
        time.sleep(3)
        webbrowser.open('http://localhost:8080')
    
    browser_thread = threading.Thread(target=open_browser, daemon=True)
    browser_thread.start()
    
    # Dashboard sunucusunu başlat
    uvicorn.run(dashboard_app, host="0.0.0.0", port=8080, log_level="warning")


async def run_trading_system():
    """Trading sistemini sürekli çalıştır"""
    system = TradingSystem(config_dir='config')
    
    # Sistem durumunu aktif yap
    system_status['is_running'] = True
    system_status['last_update'] = time.time()
    
    try:
        # Sürekli trading - 15 dakika aralıklarla
        await system.run_continuous('BTC/USDT', interval_minutes=15)
    except Exception as e:
        print(f"Trading sistemi hatası: {e}")
        system_status['is_running'] = False
    finally:
        system_status['is_running'] = False


def main():
    """Ana giriş noktası"""
    print("\n" + "="*80)
    print("🤖 TAM ENTEGREAİ TRADING SİSTEMİ - TÜRKÇE DASHBOARD")
    print("="*80)
    print("📊 Dashboard: http://localhost:8080")
    print("⏱️  Trading Döngüsü: Her 15 dakikada bir")
    print("💰 Mod: Paper Trading (Gerçek para kullanılmaz)")
    print("🌐 Dil: Türkçe")
    print("="*80)
    print("\n✨ ÖZELLİKLER:")
    print("  ✅ Gerçek zamanlı fiyat takibi (5 coin)")
    print("  ✅ 5 farklı trading stratejisi")
    print("  ✅ Haber sentiment analizi")
    print("  ✅ Teknik göstergeler (RSI, MACD, Bollinger)")
    print("  ✅ Otomatik risk yönetimi")
    print("  ✅ Canlı işlem geçmişi")
    print("  ✅ Strateji performans karşılaştırması")
    print("="*80 + "\n")
    
    # Dashboard'u arka planda başlat
    dashboard_thread = threading.Thread(target=run_dashboard, daemon=True)
    dashboard_thread.start()
    
    # Dashboard'un başlaması için bekle
    time.sleep(3)
    
    # Trading sistemini ana thread'de çalıştır
    try:
        asyncio.run(run_trading_system())
    except KeyboardInterrupt:
        print("\n\n⏹️  Sistem kapatılıyor...")
        system_status['is_running'] = False
        print("✅ Sistem başarıyla durduruldu")
        sys.exit(0)


if __name__ == "__main__":
    main()
