# PROFESYONEL DASHBOARD - KULLANIM KILAVUZU

## Sistem Özellikleri

Bu dashboard, otonom trading sistemini **real-time** olarak izlemenizi sağlar:

✅ **100 Coin Monitoring** - En yüksek hacimli 100 coin izlenir
✅ **Real-time Updates** - Her 3 saniyede otomatik güncelleme
✅ **Hybrid AI** - Claude + OpenAI + Local AI otomatik geçiş
✅ **Paper Trading** - Gerçek para kullanmaz, güvenli test
✅ **Profesyonel Arayüz** - Modern, responsive web dashboard

---

## Hızlı Başlangıç

### 1. Sistemi Başlatma

```bash
cd C:\Users\HP\Desktop\ai\trading_system
python launch_system.py
```

### 2. Dashboard'u Açma

Tarayıcınızda şu adresi açın:
```
http://localhost:5000
```

### 3. Sistemi Durdurma

Terminal'de `Ctrl + C` tuşlarına basın.

---

## Dashboard Bölümleri

### 📊 Portföy Kartı
- **Nakit**: Kullanılabilir USD bakiyesi
- **Toplam Değer**: Nakit + Açık pozisyonlar
- **Kar/Zarar**: Başlangıca göre toplam P&L

### 📈 Performans Kartı
- **Toplam İşlem**: Tamamlanan alış/satış sayısı
- **Kazanma Oranı**: Karlı işlem yüzdesi
- **Analiz Edilen Coin**: Taranmış coin sayısı

### 🤖 AI Durum Kartı
- **Aktif Engine**: Hangi AI kullanılıyor (CLAUDE/OPENAI/LOCAL)
- **Çalışma Süresi**: Sistem ne kadar süredir çalışıyor
- **Son Güncelleme**: En son veri güncelleme zamanı

### 📋 Açık Pozisyonlar Tablosu
Şu anda tutulan tüm coinleri gösterir:
- Coin adı
- Giriş fiyatı
- Mevcut P&L (%)
- Tutma süresi

### 🔄 Son İşlemler
Son 5 tamamlanmış işlemi gösterir:
- Coin ve işlem tipi (ALIŞ/SATIŞ)
- Kar/Zarar yüzdesi
- İşlem zamanı

### 🧠 AI Kararları
AI'ın son 5 kararını gösterir:
- Hangi coin için karar verildi
- Karar (BUY/SELL/HOLD)
- Güven seviyesi (%)
- Karar sebebi

---

## Sistem Konfigürasyonu

### config/.env Dosyası

```env
# AI Engine Seçimi
AI_ENGINE=hybrid  # auto, claude, openai, local, hybrid

# Binance API
BINANCE_API_KEY=your_key_here
BINANCE_API_SECRET=your_secret_here

# AI API Keys
ANTHROPIC_API_KEY=your_claude_key
OPENAI_API_KEY=your_openai_key

# Initial Capital
INITIAL_CAPITAL=10000
```

### Ayarlanabilir Parametreler

**launch_system.py** dosyasında:

```python
self.trading_system = FullAutonomousTradingSystem(
    initial_capital=10000.0,         # Başlangıç sermayesi
    max_positions=5,                  # Maksimum eş zamanlı pozisyon
    scan_interval_minutes=5,          # Tarama aralığı (dakika)
    run_duration_days=1,              # Çalışma süresi (gün)
    num_coins_to_monitor=100,         # İzlenecek coin sayısı
)
```

---

## AI Engine Sistemi

### Hybrid Mode (Önerilen)

Sistem otomatik olarak şu sırayla dener:

1. **Claude AI** (Anthropic) - En akıllı, en iyi sonuç
2. **OpenAI GPT-4** - Claude biterse devreye girer
3. **Local AI** - API key olmadan çalışır

### Manuel AI Seçimi

`.env` dosyasında:

```env
AI_ENGINE=claude    # Sadece Claude kullan
AI_ENGINE=openai    # Sadece OpenAI kullan
AI_ENGINE=local     # Sadece Local AI kullan
AI_ENGINE=hybrid    # Otomatik (Claude > OpenAI > Local)
```

---

## Teknik Detaylar

### Coin Filtreleme

Sistem şu kriterlere göre coin seçer:

1. Binance Spot USDT paritesi
2. Minimum 500K$ günlük hacim
3. Leveraged token değil (UP/DOWN/BULL/BEAR)
4. Aktif piyasa
5. Hacime göre sıralama (en yüksek → en düşük)
6. İlk 100 coin seçilir

### Tarama Stratejisi

- **Her 5 dakikada bir** tam tarama
- **100 coin** paralel analiz
- **Technical indicators**: RSI, SMA20, SMA50, MACD
- **AI decision**: Her coin için BUY/SELL/HOLD kararı

### Risk Yönetimi

- **Stop Loss**: Varsayılan %2
- **Take Profit**: Varsayılan %5
- **Position Size**: Portföyün %10'u
- **Max Positions**: Aynı anda 5 pozisyon

---

## Log Dosyaları

Sistem çalışırken şu dosyalar oluşturulur:

### logs/autonomous_stats.json
Real-time sistem durumu (dashboard bunu okur)

```json
{
  "timestamp": "2026-01-30T...",
  "runtime_hours": 2.5,
  "balance_usd": 9850.25,
  "portfolio_value": 10125.50,
  "stats": {...},
  "recent_trades": [...]
}
```

### logs/full_autonomous.log
Tüm sistem olayları

```
2026-01-30 14:25:30 - INFO - [ALIŞ] BTC/USDT
2026-01-30 14:25:30 - INFO - Fiyat: $84,360.40
...
```

---

## Sorun Giderme

### Dashboard Açılmıyor

1. Port 5000 kullanımda mı kontrol edin:
```bash
netstat -ano | findstr :5000
```

2. Başka port kullanmak için `launch_system.py` değiştirin:
```python
run_dashboard(port=5001)  # 5000 yerine 5001
```

### "Import could not be resolved" Hatası

Çalıştırma dizininden çalıştırın:
```bash
cd C:\Users\HP\Desktop\ai\trading_system
python launch_system.py
```

### AI API Hatası

1. `.env` dosyasındaki API keylerini kontrol edin
2. `AI_ENGINE=local` yaparak API olmadan çalıştırın
3. Log dosyasına bakın: `logs/full_autonomous.log`

### Binance API Hatası

1. API key doğru mu kontrol edin
2. Binance hesabınızda Spot Trading aktif mi?
3. IP whitelist varsa, IP'nizi ekleyin

---

## Test Modu

Sistem şu anda **TEST MODUNDA** çalışıyor:

- ✅ Real API data (gerçek fiyatlar)
- ✅ Real AI decisions
- ❌ Gerçek işlem YOK (Paper Trading)
- ❌ Gerçek para kullanılmaz

### Production'a Geçmek İçin

**ÖNEMLİ**: Önce en az 2-3 hafta test edin!

1. `.env` dosyasında:
```env
ENVIRONMENT=production
```

2. `main_full_autonomous.py` içinde:
```python
# Paper trading'i kapatmak için exchange'e 'createOrder' komutları ekleyin
```

---

## İletişim ve Destek

### Logları İnceleme

```bash
# Son 50 satır
Get-Content logs\full_autonomous.log -Tail 50

# Hata logları
Get-Content logs\full_autonomous.log | Select-String -Pattern "ERROR"
```

### Sistem Durumu Kontrolü

Dashboard açık olduğu sürece:
- http://localhost:5000/api/status → JSON formatında anlık durum

---

## Özet Komutlar

```bash
# Sistemi başlat
python launch_system.py

# Dashboard aç
# http://localhost:5000

# Durdur
# Ctrl + C

# Logları izle
Get-Content logs\full_autonomous.log -Wait

# Stats dosyasını görüntüle
Get-Content logs\autonomous_stats.json
```

---

**✨ İyi Tradeler! ✨**
