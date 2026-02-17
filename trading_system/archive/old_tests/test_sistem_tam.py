"""
TAM SİSTEM TESTİ
Tüm modüllerin adım adım testi ve doğrulaması
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import asyncio
import os
from dotenv import load_dotenv

# Load environment
load_dotenv('config/.env')

print("=" * 80)
print("TAM SISTEM TESTI")
print("=" * 80)
print()

# Test sonuçları
test_sonuclari = {
    'basarili': [],
    'basarisiz': [],
    'uyari': []
}


def test_basarili(modul: str, mesaj: str = ""):
    """Test başarılı"""
    test_sonuclari['basarili'].append(modul)
    print(f"[BASARILI] {modul}")
    if mesaj:
        print(f"           {mesaj}")
    print()


def test_basarisiz(modul: str, hata: str):
    """Test başarısız"""
    test_sonuclari['basarisiz'].append(modul)
    print(f"[BASARISIZ] {modul}")
    print(f"            HATA: {hata}")
    print()


def test_uyari(modul: str, mesaj: str):
    """Test uyarı"""
    test_sonuclari['uyari'].append(modul)
    print(f"[UYARI] {modul}")
    print(f"        {mesaj}")
    print()


# TEST 1: Klasör yapısı
print("Test 1: Klasör Yapısı Kontrolü")
print("-" * 80)

required_dirs = [
    'config', 'data_layer', 'signal_layer', 'ai_engine',
    'risk_engine', 'paper_trading', 'database', 'monitoring',
    'logs', 'core'
]

for dir_name in required_dirs:
    if os.path.exists(dir_name):
        test_basarili(f"Klasör: {dir_name}")
    else:
        test_basarisiz(f"Klasör: {dir_name}", "Klasör bulunamadı")


# TEST 2: Konfigürasyon dosyaları
print("Test 2: Konfigürasyon Dosyaları")
print("-" * 80)

config_files = {
    'config/.env': 'API anahtarları',
    'config/risk_rules.yaml': 'Risk kuralları',
    'config/system_limits.yaml': 'Sistem limitleri',
    'database/schema.sql': 'Database şeması'
}

for file_path, aciklama in config_files.items():
    if os.path.exists(file_path):
        test_basarili(f"Config: {aciklama}", file_path)
    else:
        test_basarisiz(f"Config: {aciklama}", f"{file_path} bulunamadı")


# TEST 3: API Anahtarları
print("Test 3: API Anahtarları Kontrolü")
print("-" * 80)

api_keys = {
    'BINANCE_API_KEY': 'Binance API',
    'BINANCE_API_SECRET': 'Binance Secret',
    'ANTHROPIC_API_KEY': 'Claude AI (opsiyonel)',
    'NEWSAPI_KEY': 'NewsAPI',
    'CRYPTOPANIC_API_KEY': 'CryptoPanic'
}

for key_name, aciklama in api_keys.items():
    value = os.getenv(key_name)
    if value:
        masked = value[:10] + "..." if len(value) > 10 else "***"
        test_basarili(f"API Key: {aciklama}", f"{key_name}={masked}")
    else:
        if 'ANTHROPIC' in key_name:
            test_uyari(f"API Key: {aciklama}", "Opsiyonel - rule-based fallback kullanılacak")
        else:
            test_basarisiz(f"API Key: {aciklama}", f"{key_name} bulunamadı")


# TEST 4: Python Modülleri - Import Test
print("Test 4: Python Modülleri Import Kontrolü")
print("-" * 80)

modules_to_test = {
    'data_layer.market_collector': 'Market Data Collector',
    'data_layer.news_collector': 'News Collector',
    'data_layer.onchain_free': 'On-Chain Collector (Free)',
    'data_layer.data_validator': 'Data Validator',
    'signal_layer.technical_engine': 'Technical Engine',
    'signal_layer.signal_fusion': 'Signal Fusion',
    'ai_engine.decision_model': 'AI Decision Model',
    'risk_engine.risk_gatekeeper': 'Risk Gatekeeper',
    'paper_trading.virtual_exchange': 'Virtual Exchange',
    'database.db_manager': 'Database Manager',
    'core.multi_symbol_scanner': 'Multi Symbol Scanner'
}

for module_path, modul_adi in modules_to_test.items():
    try:
        __import__(module_path)
        test_basarili(f"Modül: {modul_adi}", module_path)
    except Exception as e:
        test_basarisiz(f"Modül: {modul_adi}", str(e))


# TEST 5: Database Bağlantı (opsiyonel)
print("Test 5: Database Bağlantı Testi")
print("-" * 80)

try:
    from database.db_manager import DatabaseManager

    # PostgreSQL kurulu mu kontrol et
    db_config = {
        'host': os.getenv('DB_HOST', 'localhost'),
        'port': int(os.getenv('DB_PORT', '5432')),
        'database': os.getenv('DB_NAME', 'trading_db'),
        'user': os.getenv('DB_USER', 'postgres'),
        'password': os.getenv('DB_PASSWORD', 'postgres')
    }

    try:
        db = DatabaseManager(db_config)
        if db.pool:
            test_basarili("Database Bağlantı", "PostgreSQL bağlantısı başarılı")
            db.close()
        else:
            test_uyari("Database Bağlantı", "PostgreSQL bağlantı havuzu oluşturulamadı - sistem DB'siz çalışacak")
    except Exception as db_error:
        test_uyari("Database Bağlantı", f"PostgreSQL bağlantısı yok: {str(db_error)[:100]}")

except Exception as e:
    test_basarisiz("Database Test", str(e))


# TEST 6: Binance Bağlantısı
print("Test 6: Binance API Bağlantı Testi")
print("-" * 80)

async def test_binance():
    try:
        from data_layer.market_collector import MarketDataCollector

        collector = MarketDataCollector({
            'primary_source': 'binance',
            'max_latency_ms': 5000
        })

        # BTC fiyatını çek
        price = await collector.get_latest_price('BTC/USDT')

        if price:
            test_basarili("Binance API", f"BTC Fiyat: ${price:,.2f}")
            return True
        else:
            test_basarisiz("Binance API", "Fiyat alınamadı")
            return False

    except Exception as e:
        test_basarisiz("Binance API", str(e))
        return False

asyncio.run(test_binance())


# TEST 7: Risk Engine
print("Test 7: Risk Engine Testi")
print("-" * 80)

try:
    from risk_engine.risk_gatekeeper import RiskGatekeeper

    gatekeeper = RiskGatekeeper('config/risk_rules.yaml', 10000)

    # Test kararı
    test_decision = {
        'action': 'OPEN_LONG',
        'symbol': 'BTC/USDT',
        'confidence': 0.75,
        'stop_loss': 42000,
        'entry_price_max': 43000,
        'take_profit_1': 44500,
        'position_size_pct': 5.0,
        'risk_reward_ratio': 2.0
    }

    result = gatekeeper.approve_trade(test_decision, [], {'atr_pct': 2.5, 'current_price': 43000})

    if result.approved:
        test_basarili("Risk Engine", f"Trade onaylandı - Pozisyon: {result.modified_position_size}%")
    else:
        test_uyari("Risk Engine", f"Trade reddedildi: {result.reason}")

    # Status kontrol
    status = gatekeeper.get_status()
    print(f"           Sermaye: ${status['capital']:,.2f}")
    print(f"           Emergency Shutdown: {status['is_emergency_shutdown']}")
    print()

except Exception as e:
    test_basarisiz("Risk Engine", str(e))


# TEST 8: Paper Trading
print("Test 8: Paper Trading Testi")
print("-" * 80)

try:
    from paper_trading.virtual_exchange import VirtualExchange, OrderSide, OrderType

    exchange = VirtualExchange(initial_balance=10000)

    # Test emir
    order = exchange.create_order(
        symbol='BTC/USDT',
        side=OrderSide.BUY,
        order_type=OrderType.MARKET,
        quantity=0.1,
        stop_loss=42000,
        take_profit=45000
    )

    # Emri çalıştır
    success = exchange.execute_order(order.order_id, current_price=43000)

    if success:
        summary = exchange.get_account_summary()
        test_basarili("Paper Trading", f"Emir çalıştırıldı - Bakiye: ${summary['balance']:,.2f}")
    else:
        test_basarisiz("Paper Trading", "Emir çalıştırılamadı")

except Exception as e:
    test_basarisiz("Paper Trading", str(e))


# SONUÇLAR
print("=" * 80)
print("TEST SONUÇLARI")
print("=" * 80)
print()

print(f"[BASARILI] {len(test_sonuclari['basarili'])} test")
for test in test_sonuclari['basarili'][:10]:  # İlk 10
    print(f"  ✓ {test}")
if len(test_sonuclari['basarili']) > 10:
    print(f"  ... ve {len(test_sonuclari['basarili']) - 10} test daha")
print()

if test_sonuclari['uyari']:
    print(f"[UYARI] {len(test_sonuclari['uyari'])} uyarı")
    for test in test_sonuclari['uyari']:
        print(f"  ! {test}")
    print()

if test_sonuclari['basarisiz']:
    print(f"[BASARISIZ] {len(test_sonuclari['basarisiz'])} test")
    for test in test_sonuclari['basarisiz']:
        print(f"  ✗ {test}")
    print()

# Genel değerlendirme
toplam = len(test_sonuclari['basarili']) + len(test_sonuclari['basarisiz']) + len(test_sonuclari['uyari'])
basari_orani = (len(test_sonuclari['basarili']) / max(toplam, 1)) * 100

print("=" * 80)
print(f"GENEL DEĞERLENDIRME: {basari_orani:.1f}% başarı")
print("=" * 80)

if basari_orani >= 90:
    print("✓ SİSTEM HAZIR - Test edilebilir")
elif basari_orani >= 70:
    print("! SİSTEM KISMEN HAZIR - Bazı özellikler eksik")
else:
    print("✗ SİSTEM HAZIR DEĞİL - Kritik sorunlar var")

print()
print("Detaylı rapor: SISTEM_ANALIZI.md")
print()
