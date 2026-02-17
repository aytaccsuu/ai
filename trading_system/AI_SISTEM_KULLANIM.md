# 🤖 Kapsamlı AI Trading Sistemi - Kullanım Kılavuzu

## 📊 Sistem Özeti

Bu sistem 3 ana bileşenden oluşur:

1. **Veri İndirici** - Top 100 coin için 2008'den bu yana tüm geçmiş verileri indirir
2. **Gelişmiş AI Motoru** - Verileri analiz edip stratejiler oluşturur
3. **Trading Dashboard** - Gerçek zamanlı AI destekli dashboard

---

## 🚀 ADIM 1: Geçmiş Verileri İndirme

### Tüm Coinlerin Verilerini İndir

```powershell
python download_historical_data.py
```

**Ne Yapar:**
- Top 100 coin listesini alır
- Her coin için 2008'den bu yana tüm günlük fiyat verilerini indirir
- Verileri `data/trading.db` veritabanına kaydeder
- Tablo: `historical_prices`

**Süre:** 30-60 dakika (API rate limiting nedeniyle)

**Veri İçeriği:**
- Günlük fiyatlar
- İşlem hacimleri
- Market cap değerleri
- 2008'den bugüne kadar

---

## 🤖 ADIM 2: AI ile Analiz

### Tek Coin Analizi

```python
from advanced_ai_engine import AdvancedAIStrategyEngine

engine = AdvancedAIStrategyEngine()

# Bitcoin analizi
result = engine.analyze_coin_with_ai('BTC', period_days=365)

if result['success']:
    print(f"Öneri: {result['recommendation']}")
    print(f"Risk: {result['risk_level']}")
    print(f"AI Analizi: {result['ai_analysis']}")
    
    # Teknik indikatörler
    indicators = result['technical_indicators']
    print(f"RSI: {indicators['rsi']}")
    print(f"MA 200: ${indicators['ma_200']:,.2f}")
```

### Çoklu Coin Karşılaştırması

```python
# Birden fazla coin'i karşılaştır
comparison = engine.compare_multiple_coins(['BTC', 'ETH', 'BNB', 'SOL'])

if comparison['success']:
    print(f"En iyi fırsat: {comparison['best_opportunity']}")
    print(f"AI Karşılaştırması: {comparison['comparison']}")
    
    # Her coin için detaylar
    for symbol, data in comparison['coins'].items():
        print(f"\n{symbol}:")
        print(f"  Öneri: {data['recommendation']}")
        print(f"  Risk: {data['risk_level']}")
        print(f"  Güven: %{data['confidence']*100:.0f}")
```

### Trading Stratejisi Oluştur

```python
# Detaylı strateji oluştur
strategy = engine.create_trading_strategy('BTC')

if strategy['success']:
    s = strategy['strategy']
    print(f"Giriş Fiyatı: ${s['entry_price']:,.2f}")
    print(f"Stop Loss: ${s['stop_loss']:,.2f}")
    print(f"Take Profit 1: ${s['take_profit_1']:,.2f}")
    print(f"Take Profit 2: ${s['take_profit_2']:,.2f}")
    print(f"Pozisyon Büyüklüğü: {s['position_size']}")
    print(f"Zaman Dilimi: {s['timeframe']}")
```

---

## 📊 ADIM 3: Veritabanı Sorgulama

### Geçmiş Verileri Sorgula

```python
import sqlite3
import pandas as pd

conn = sqlite3.connect('data/trading.db')

# Bitcoin'in tüm geçmişi
df = pd.read_sql_query("""
    SELECT * FROM historical_prices
    WHERE symbol = 'BTC'
    ORDER BY timestamp ASC
""", conn)

print(f"Toplam veri: {len(df)} gün")
print(f"İlk tarih: {df['timestamp'].min()}")
print(f"Son tarih: {df['timestamp'].max()}")
print(f"En yüksek fiyat: ${df['price'].max():,.2f}")
print(f"En düşük fiyat: ${df['price'].min():,.2f}")

conn.close()
```

### Top Performans Coinleri

```python
# Son 30 günde en çok yükselen coinler
query = """
    WITH recent_prices AS (
        SELECT 
            symbol,
            price,
            timestamp,
            ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY timestamp DESC) as rn
        FROM historical_prices
    ),
    price_changes AS (
        SELECT 
            a.symbol,
            a.price as current_price,
            b.price as price_30d_ago,
            ((a.price - b.price) / b.price * 100) as change_30d
        FROM recent_prices a
        JOIN recent_prices b ON a.symbol = b.symbol
        WHERE a.rn = 1 AND b.rn = 30
    )
    SELECT * FROM price_changes
    ORDER BY change_30d DESC
    LIMIT 10
"""

top_performers = pd.read_sql_query(query, conn)
print(top_performers)
```

---

## 🎯 AI Analiz Özellikleri

### 1. Teknik İndikatörler

AI otomatik olarak hesaplar:
- **Moving Averages**: 7, 30, 90, 200 günlük
- **RSI**: Relative Strength Index
- **Volatilite**: 30 günlük standart sapma
- **Fiyat Değişimleri**: 1, 7, 30 günlük

### 2. Geçmiş Analiz

- Tüm zamanların en yüksek/düşük fiyatları
- ATH/ATL'den uzaklık
- Ortalama fiyat karşılaştırması
- Trend analizi

### 3. AI Önerileri

- **AL**: Yükseliş beklentisi
- **SAT**: Düşüş beklentisi
- **BEKLE**: Belirsiz/yatay trend

### 4. Risk Değerlendirmesi

- **DÜŞÜK**: Stabil, düşük volatilite
- **ORTA**: Normal volatilite
- **YÜKSEK**: Yüksek volatilite, riskli

---

## 💡 Kullanım Senaryoları

### Senaryo 1: Günlük Piyasa Analizi

```python
# Her gün çalıştır
engine = AdvancedAIStrategyEngine()

# Top 10 coin analizi
top_coins = ['BTC', 'ETH', 'BNB', 'SOL', 'XRP', 'ADA', 'DOGE', 'DOT', 'MATIC', 'AVAX']

for coin in top_coins:
    result = engine.analyze_coin_with_ai(coin, period_days=30)
    if result['success']:
        print(f"{coin}: {result['recommendation']} (Risk: {result['risk_level']})")
```

### Senaryo 2: Portföy Optimizasyonu

```python
# Portföy için en iyi coinleri bul
comparison = engine.compare_multiple_coins(['BTC', 'ETH', 'BNB', 'SOL', 'ADA'])

# AI'ın önerdiği dağılım
print(comparison['comparison'])
```

### Senaryo 3: Otomatik Strateji Oluşturma

```python
# Her coin için strateji oluştur
strategies = {}

for coin in ['BTC', 'ETH', 'BNB']:
    strategy = engine.create_trading_strategy(coin)
    if strategy['success']:
        strategies[coin] = strategy['strategy']

# En iyi fırsatı bul
best_coin = max(strategies.items(), key=lambda x: x[1].get('confidence', 0))
print(f"En iyi fırsat: {best_coin[0]}")
```

---

## 📈 Dashboard Entegrasyonu

AI'ı trading dashboard'a entegre edin:

```python
# turkish_dashboard.py içinde

from advanced_ai_engine import AdvancedAIStrategyEngine

engine = AdvancedAIStrategyEngine()

@app.get("/api/ai/analysis/{symbol}")
async def get_ai_analysis(symbol: str):
    """Coin için AI analizi"""
    result = engine.analyze_coin_with_ai(symbol, period_days=90)
    return result

@app.get("/api/ai/strategy/{symbol}")
async def get_ai_strategy(symbol: str):
    """Trading stratejisi"""
    strategy = engine.create_trading_strategy(symbol)
    return strategy

@app.get("/api/ai/compare")
async def compare_coins(coins: str):
    """Coinleri karşılaştır"""
    coin_list = coins.split(',')
    comparison = engine.compare_multiple_coins(coin_list)
    return comparison
```

---

## 🔧 Performans İpuçları

### Veri İndirme

- İlk indirme 30-60 dakika sürer
- Güncellemeler için sadece yeni verileri indirin
- CoinGecko API limitlerine dikkat edin (her 10 coin'de 60 saniye bekleyin)

### AI Analiz

- İlk analiz 5-10 saniye sürer
- Sonuçları cache'leyebilirsiniz
- Aynı anda çok fazla analiz yapmayın

### Veritabanı

- Index'ler otomatik oluşturulur
- Düzenli olarak VACUUM yapın
- Eski verileri arşivleyin

---

## 📊 Örnek Çıktılar

### AI Analizi Örneği:

```
BTC Analizi:
- Öneri: AL
- Risk: ORTA
- Güven: %80

AI Yorumu:
Bitcoin son 30 günde %15 yükseliş gösterdi ve 200 günlük MA'nın 
üzerinde işlem görüyor. RSI 65 seviyesinde, aşırı alım bölgesine 
yaklaşıyor ancak henüz girmedi. Teknik olarak yükseliş trendi devam 
ediyor. Kısa vadede $90,000 hedef olabilir. Stop loss $80,000 
seviyesinde tutulmalı.
```

### Strateji Örneği:

```
BTC Trading Stratejisi:
- Giriş: $84,000
- Stop Loss: $79,800 (%5 altı)
- Take Profit 1: $92,400 (%10 üstü)
- Take Profit 2: $100,800 (%20 üstü)
- Pozisyon: %3 (Orta risk)
- Zaman: 1-2 hafta
```

---

## 🎯 Sonraki Adımlar

1. ✅ Geçmiş verileri indirin (`download_historical_data.py`)
2. ✅ AI motorunu test edin (`advanced_ai_engine.py`)
3. ✅ Kendi stratejilerinizi oluşturun
4. 🔄 Dashboard'a entegre edin
5. 🔄 Otomatik güncellemeler ekleyin

---

## 📚 Ek Kaynaklar

- `download_historical_data.py` - Veri indirici
- `advanced_ai_engine.py` - Gelişmiş AI motoru
- `ai_assistant.py` - Temel AI modülü
- `ai_api.py` - REST API sunucusu

---

**🎉 Artık kapsamlı AI trading sisteminiz hazır!**

**Not:** Bu sistem eğitim amaçlıdır. Gerçek para ile işlem yapmadan önce
mutlaka kağıt üzerinde test edin!
