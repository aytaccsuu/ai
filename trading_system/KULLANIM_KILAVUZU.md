# OTONOM TRADING SISTEMI - KULLANIM KILAVUZU

## 📋 İÇİNDEKİLER

1. [Sistem Özellikleri](#sistem-özellikleri)
2. [Kurulum](#kurulum)
3. [Hızlı Başlangıç](#hızlı-başlangıç)
4. [Detaylı Kullanım](#detaylı-kullanım)
5. [AI Karar Stratejileri](#ai-karar-stratejileri)
6. [Loglar ve Raporlar](#loglar-ve-raporlar)
7. [Önemli Notlar](#önemli-notlar)

---

## 🎯 SİSTEM ÖZELLİKLERİ

### ✅ Tam Otomatik
- **AI Karar Motoru**: Local AI engine ile kendi başına al/sat kararları verir
- **24/7 Çalışma**: Kesintisiz 2-3 hafta çalışabilir
- **Paper Trading**: Gerçek para kullanmaz, sanal işlem yapar
- **Multi-Coin**: 346+ Binance coin'ini aynı anda takip eder

### 📊 AI Stratejileri
1. **Oversold + Uptrend**: RSI < 35, trend yukarı yönlü
2. **Strong Uptrend**: Güçlü trend + momentum
3. **Dip Buy**: Aşırı düşüş sonrası (risky)
4. **Momentum Continuation**: Sağlıklı yükseliş devamı

### 🛡️ Risk Yönetimi
- **Stop Loss**: Her işlem için otomatik (-%2 ile -%4)
- **Take Profit**: Hedef karlar (+%5 ile +%10)
- **Max Positions**: Aynı anda en fazla 3 pozisyon
- **Position Size**: Bakiyenin %8-12'si arası

---

## 🔧 KURULUM

### Gereksinimler
```bash
Python 3.11+
pip install ccxt python-dotenv anthropic pandas numpy ta-lib
```

### API Keys
`config/.env` dosyasına ekleyin:
```env
BINANCE_API_KEY=hJFLV7dp4X82jWGXukvjkz4uDJ1WawBF7EG2wpb86J7eyWizgTU1YSG213KdfTvq
BINANCE_API_SECRET=hbOWHYd5dqeU45FMdMuTR0NvOYiPuRRITDIG79c8XBa4xRYVrog4g0g32N6SKsDp
```

> ⚠️ **ÖNEMLİ**: Bu API keyler **sadece paper trading** için. Gerçek işlem yapmaz.

---

## 🚀 HIZLI BAŞLANGIÇ

### 1. Test Modu (Hızlı Test)
```bash
cd "C:\Users\HP\Desktop\ai\trading_system"
python test_full_system.py
```
- 1 tarama döngüsü yapar
- 50 coin analiz eder
- Alış kararları gösterir

### 2. Normal Çalıştırma (2-3 Hafta)
```bash
python main_full_autonomous.py
```

**Varsayılan Ayarlar:**
- Başlangıç Sermayesi: $10,000
- Max Pozisyon: 3
- Tarama Aralığı: 5 dakika
- Süre: 21 gün (3 hafta)

### 3. Özel Ayarlarla Çalıştırma

`main_full_autonomous.py` dosyasının sonundaki `main()` fonksiyonunu düzenleyin:

```python
system = FullAutonomousTradingSystem(
    initial_capital=10000.0,      # Başlangıç sermayesi
    max_positions=3,              # Max aynı anda açık pozisyon
    scan_interval_minutes=5,      # Tarama sıklığı (dakika)
    run_duration_days=21          # Kaç gün çalışsın
)
```

---

## 📖 DETAYLI KULLANIM

### Sistem Akışı

```
1. TARAMA
   ├─ 346 Binance coin listesi yüklenir
   ├─ Hacme göre sıralanır (en yüksek hacim önce)
   └─ İlk 50 coin detaylı analiz edilir

2. ANALİZ (Her coin için)
   ├─ OHLCV verileri çekilir (son 100 saat)
   ├─ Teknik göstergeler hesaplanır:
   │  ├─ RSI (14)
   │  ├─ SMA 20
   │  ├─ SMA 50
   │  └─ 24h fiyat değişimi
   └─ AI karar verir (BUY/SELL/HOLD)

3. İŞLEM YÜRÜTME
   ├─ BUY sinyali → Pozisyon aç
   │  ├─ Stop-loss belirle
   │  ├─ Take-profit belirle
   │  └─ Pozisyon boyutu hesapla
   │
   └─ Mevcut pozisyonlar → Kontrol et
      ├─ Stop-loss hit mi?
      ├─ Take-profit hit mi?
      └─ AI sell sinyali mi?

4. KAYIT
   ├─ Tüm işlemler log/autonomous_stats.json'a kaydedilir
   ├─ Performans metrikleri güncellenir
   └─ Detaylı loglar logs/full_autonomous.log'da
```

### Çalışma Sırasında

Sistem çalışırken terminal çıktısı:

```
====================================================================================================
================================= TARAMA #5 - 2026-01-30 12:35:00 ==================================
====================================================================================================

50 coin analiz ediliyor...

[LOCAL AI] BTC/USDT: BUY (confidence: 75%)
[REASONING] OVERSOLD + UPTREND: RSI 32.1 < 35, SMA20 > SMA50 (2.45% above)

====================================================================================================
[ALIŞ] BTC/USDT
  Fiyat: $84,500.00
  Miktar: 0.011834
  Tutar: $1,000.00 (%10.0)
  Stop Loss: $82,815.00 (-%2.0%)
  Take Profit: $88,725.00 (+%5.0%)
  Güven: %75
  Sebep: OVERSOLD + UPTREND: RSI 32.1...
  Kalan Bakiye: $9,000.00
====================================================================================================

  İlerleme: 20/50
  İlerleme: 40/50

====================================================================================================
=========================================== DURUM RAPORU ===========================================
====================================================================================================
  Çalışma Süresi: 2.5 saat (0 gün 2 saat)
  Nakit: $9,000.00
  Açık Pozisyonlar: 1/3
  Portföy Değeri: $10,050.00
  Kar/Zarar: $50.00 (+0.50%)
  Tamamlanan İşlem: 2
  Kazanan/Kaybeden: 2/0
  Kazanma Oranı: %100.0
  En İyi İşlem: +3.45%
  En Kötü İşlem: +0.80%
  Analiz Edilen Coin: 250
  Alış/Satış Sinyali: 3/2
====================================================================================================

Sonraki tarama 5 dakika sonra...
(Durdurmak için Ctrl+C)
```

---

## 🤖 AI KARAR STRATEJİLERİ

### 1. DIP BUY (Dip Alımı)
**Koşullar:**
- RSI < 25 (aşırı satım)
- 24h düşüş: -5% ile -15% arası
- Toparlanma potansiyeli var

**Risk Profili:** 7/10 (riskli)
**Position Size:** %8
**Stop Loss:** -%4
**Take Profit:** +%10

**Örnek:**
```
RSI: 22.7
24h Change: -5.55%
→ BUY signal (confidence: 65%)
Reasoning: "DIP BUY: oversold bounce potential"
```

### 2. OVERSOLD + UPTREND
**Koşullar:**
- RSI < 35
- SMA 20 > SMA 50 (trend yukarıda)
- Trend gücü > %1

**Risk Profili:** 4/10 (güvenli)
**Position Size:** %12
**Stop Loss:** -%2.5
**Take Profit:** +%6

**Örnek:**
```
RSI: 32.1
SMA20: $85,000 > SMA50: $82,000
Trend Strength: 2.45%
→ BUY signal (confidence: 85%)
Reasoning: "OVERSOLD + UPTREND: strong setup"
```

### 3. STRONG UPTREND BREAKOUT
**Koşullar:**
- SMA 20 > SMA 50
- Trend gücü > %3
- RSI < 55 (henüz overbought değil)
- 24h yükseliş > %2

**Risk Profili:** 5/10 (orta)
**Position Size:** %10
**Stop Loss:** -%3
**Take Profit:** +%8

### 4. MOMENTUM CONTINUATION
**Koşullar:**
- Trend yukarı yönlü
- RSI 40-60 arası (sağlıklı)
- 24h yükseliş > %3

**Risk Profili:** 4.5/10 (güvenli)
**Position Size:** %11
**Stop Loss:** -%2
**Take Profit:** +%5

---

## SATIŞ STRATEJİLERİ

### Otomatik Satışlar

#### 1. Take Profit
```
Kar > %5 → Otomatik satış
Confidence: 95%
```

#### 2. Stop Loss
```
Zarar < -%2 → Otomatik satış
Confidence: 100%
```

#### 3. Overbought + Trend Reversal
```
RSI > 75 + SMA20 < SMA50 → Satış
Confidence: 80%
```

#### 4. Secure Profit (Karı Güvenceye Al)
```
Kar > %3 + RSI > 70 → Satış
Confidence: 75%
```

#### 5. Timeout (Uzun Süre Tutma)
```
48 saat + Kar < %1 → Satış
Confidence: 60%
```

#### 6. Momentum Kaybı
```
Kar > %2 + 24h düşüş < -%3 → Satış
Confidence: 70%
```

---

## 📊 LOGLAR VE RAPORLAR

### 1. Real-Time Loglar
**Dosya:** `logs/full_autonomous.log`

Her işlem, karar ve durum güncellemesi burada:
```
2026-01-30 12:35:10 - INFO - [LOCAL AI] BTC/USDT: BUY (confidence: 75%)
2026-01-30 12:35:10 - INFO - [REASONING] OVERSOLD + UPTREND...
2026-01-30 12:35:11 - INFO - [ALIŞ] BTC/USDT @ $84,500.00
2026-01-30 12:40:15 - INFO - [SATIŞ] BTC/USDT @ $88,500.00
2026-01-30 12:40:15 - INFO -   Kar/Zarar: $47.35 (+4.74%)
```

### 2. JSON Stats
**Dosya:** `logs/autonomous_stats.json`

```json
{
  "timestamp": "2026-01-30T12:40:15",
  "runtime_hours": 2.5,
  "portfolio_value": 10050.00,
  "pnl_usd": 50.00,
  "pnl_pct": 0.50,
  "stats": {
    "total_trades": 3,
    "winning_trades": 3,
    "losing_trades": 0,
    "best_trade_pct": 4.74,
    "worst_trade_pct": 0.80
  },
  "recent_trades": [
    {
      "symbol": "BTC/USDT",
      "entry_price": 84500.00,
      "exit_price": 88500.00,
      "profit_usd": 47.35,
      "profit_pct": 4.74,
      "hold_hours": 0.5,
      "exit_reason": "TAKE PROFIT @ $88,500.00"
    }
  ]
}
```

### 3. Raporları Okuma

**Performans Özeti:**
```bash
# JSON dosyasını formatla
python -m json.tool logs/autonomous_stats.json
```

**Son 10 İşlem:**
```bash
# Recent trades listesi
cat logs/autonomous_stats.json | grep -A 10 "recent_trades"
```

---

## ⚙️ ÖZEL AYARLAR

### AI Agresifliğini Artırma

`ai_engine/local_decision_engine.py` dosyasında:

```python
# Daha fazla alım için RSI eşiğini yükselt
if rsi < 40:  # Varsayılan: 35
    action = 'BUY'
```

### Position Size Değiştirme

`main_full_autonomous.py` içinde:

```python
position_size_pct = decision.get('position_size_pct', 15)  # Varsayılan: 10
```

### Tarama Coinlerini Artırma

```python
# İlk 50 yerine 100 coin
high_priority = self.coins_to_monitor[:100]  # Varsayılan: 50
```

---

## 🎯 ÖNEMLİ NOTLAR

### ✅ Yapılması Gerekenler

1. **Sistemi İlk Başlatmadan Önce:**
   - API keylerinin config/.env'de olduğunu kontrol et
   - İnternet bağlantısını kontrol et
   - logs/ klasörünün var olduğunu kontrol et

2. **Çalışırken:**
   - Terminali kapatma (sistem durur)
   - Bilgisayarı kapatma/uyku moduna alma
   - İnternet bağlantısı kesilmesin

3. **Sonra:**
   - `logs/autonomous_stats.json` dosyasını incele
   - Performansı analiz et
   - Stratejileri ayarla

### ❌ Yapılmaması Gerekenler

1. **Gerçek Para Kullanma:**
   - Bu sistem PAPER TRADING içindir
   - Gerçek işlem yapmaz
   - Binance hesabında işlem göremezsiniz

2. **API Keylerini Paylaşma:**
   - .env dosyasını kimseyle paylaşma
   - GitHub'a push etme

3. **Sistemi Sürekli Durdurma/Başlatma:**
   - AI öğrenmek için sürekli çalışmalı
   - En az 24 saat çalıştır

---

## 🔍 SORUN GİDERME

### "ModuleNotFoundError: No module named 'ccxt'"
```bash
pip install ccxt
```

### "BINANCE_API_KEY not found"
```bash
# config/.env dosyasını kontrol et
# API keylerinin doğru olduğunu kontrol et
```

### "Rate limit exceeded"
```bash
# Normal, sistem otomatik bekler
# Log'da göreceksin: "waiting for rate limit..."
```

### Pozisyonlar açılmıyor
```bash
# Market koşulları uygun değil
# AI güvenlik için bekliyor
# RSI, trend vb. koşullar sağlanmalı
```

### PostgreSQL hatası
```bash
# PostgreSQL kurulumu opsiyoneldir
# Sistem PostgreSQL olmadan da çalışır
# Sadece bazı gelişmiş özellikler olmaz
```

---

## 📈 PERFORMANS BEKLENTİLERİ

### Gerçekçi Hedefler (2-3 hafta)

**İyi Senaryar (Bull Market):**
- Kazanma Oranı: %60-70
- Ortalama İşlem Başına Kar: +%3-5
- Toplam Portföy Artışı: +%10-20

**Normal Senaryo:**
- Kazanma Oranı: %50-60
- Ortalama İşlem Başına Kar: +%2-3
- Toplam Portföy Artışı: +%5-10

**Kötü Senaryo (Bear Market):**
- Kazanma Oranı: %40-50
- Ortalama İşlem Başına Kar: +%1-2
- Toplam Portföy Değişimi: -%5 ile +%5

> ⚠️ **DİKKAT**: Bu bir paper trading sistemidir. Gerçek piyasada sonuçlar farklı olabilir.

---

## 🚀 HIZLI KOMUTLAR

```bash
# Test (hızlı)
python test_full_system.py

# 3 hafta çalıştır
python main_full_autonomous.py

# Logları takip et
tail -f logs/full_autonomous.log

# Stats'ları oku
cat logs/autonomous_stats.json

# Durdur
Ctrl + C
```

---

## 📞 DESTEK

**Logları İncele:**
1. `logs/full_autonomous.log` - Detaylı işlem logları
2. `logs/autonomous_stats.json` - Performans özeti

**Sistem Durumu:**
```bash
# Çalışıyor mu?
ps aux | grep "python main_full_autonomous.py"

# Kaç saat çalıştı?
# logs/autonomous_stats.json içindeki runtime_hours
```

---

## 🎓 ÖĞRENİLENLER

Bu sistemi kullanırken:

1. **AI Kararları İzle**: Hangi koşullarda ne yapıyor
2. **Kazanan İşlemleri Analiz Et**: Ortak özellikler neler
3. **Kaybeden İşlemleri İncele**: Nerede hata yapıldı
4. **Market Koşulları**: Bull/Bear market'te farklı davranıyor

AI stratejileri zamanla iyileşebilir - performans datası birikmeye başladıkça.

---

**Başarılar! 🚀**

*Bu sistem eğitim ve test amaçlıdır. Gerçek yatırım kararları almadan önce profesyonel finansal danışmanlık alın.*
