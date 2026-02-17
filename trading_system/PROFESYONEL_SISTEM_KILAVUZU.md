# 🤖 Profesyonel AI Trading Sistemi - Kullanım Kılavuzu

## 🎯 Sistem Özellikleri

### ✅ Gerçek Piyasa Verileri
- **Binance API** - Canlı fiyat verileri
- **Top 100 Coin** - En yüksek hacimli USDT çiftleri
- **Gerçek Zamanlı** - 60 saniye aralıklarla güncelleme

### 🤖 AI Otomatik Trading
- **Lokal AI** - Ollama + Llama 3.2
- **Otomatik Analiz** - Teknik indikatörler + AI yorumu
- **Otomatik İşlem** - AL/SAT kararları
- **Risk Yönetimi** - Stop loss & Take profit

### 💰 Paper Trading
- **Sahte Para** - $10,000 başlangıç
- **Gerçek Piyasa** - Binance canlı verileri
- **Sıfır Risk** - Gerçek para kullanılmaz
- **Tam Simülasyon** - Gerçek trading deneyimi

### 📊 Profesyonel Dashboard
- **Modern Tasarım** - Agresif, karanlık tema
- **Canlı Veriler** - Gerçek zamanlı güncelleme
- **Açık Pozisyonlar** - Unrealized PnL
- **İşlem Geçmişi** - Tüm kapalı işlemler
- **Canlı Fiyatlar** - Top 20 coin

---

## 🚀 HIZLI BAŞLANGIÇ

### Adım 1: Sistemi Başlat

```powershell
.\start_trading.ps1
```

**Seçenekler:**
1. **Tam Sistem** - Dashboard + AI Trading
2. **Sadece Dashboard** - Görselleştirme
3. **Sadece AI Trading** - Arka plan işlemi
4. **AI Test** - Lokal AI testi

### Adım 2: Dashboard'a Eriş

Tarayıcınızda açın:
```
http://localhost:8000
```

### Adım 3: İzleyin!

- ✅ Açık pozisyonları görün
- ✅ Canlı fiyatları takip edin
- ✅ İşlem geçmişini inceleyin
- ✅ AI kararlarını izleyin

---

## 💡 NASIL ÇALIŞIR?

### 1. Veri Toplama
```
Binance API → Top 100 USDT Çifti → Canlı Fiyatlar
                                  ↓
                            Veritabanına Kaydet
```

### 2. AI Analizi
```
Canlı Fiyat → Teknik İndikatörler → AI Analizi → AL/SAT/BEKLE
                                                      ↓
                                              Strateji Oluştur
```

### 3. Otomatik İşlem
```
AI Kararı → Pozisyon Aç → Stop Loss/Take Profit → İzle
                                                     ↓
                                              Otomatik Kapat
```

### 4. Görselleştirme
```
Veritabanı → Dashboard API → Web Arayüzü → Kullanıcı
```

---

## 📊 DASHBOARD ÖZELLİKLERİ

### Üst Panel - Hesap Bilgileri
- **Balance**: Mevcut bakiye
- **Equity**: Bakiye + Unrealized PnL
- **Total PnL**: Toplam kar/zarar
- **Win Rate**: Kazanma oranı

### Sol Panel - Açık Pozisyonlar
- Symbol (Coin adı)
- Side (BUY/SELL)
- Entry Price (Giriş fiyatı)
- Current Price (Güncel fiyat)
- Unrealized PnL (Gerçekleşmemiş kar/zarar)
- AI Confidence (AI güven skoru)

### Sağ Panel - Canlı Fiyatlar
- Top 20 coin
- Güncel fiyat
- 24 saat değişim
- 24 saat yüksek/düşük

### Alt Panel - İşlem Geçmişi
- Tüm kapalı işlemler
- Giriş/Çıkış fiyatları
- PnL (kar/zarar)
- PnL % (yüzde)
- Kapatılma nedeni

---

## 🤖 AI STRATEJİSİ

### Basit Strateji (Varsayılan)

**AL Sinyali:**
- 24 saatte %5'ten fazla düşüş
- AI Güven: %70

**Pozisyon Parametreleri:**
- Miktar: $100 değerinde
- Stop Loss: Giriş fiyatının %3 altı
- Take Profit: Giriş fiyatının %10 üstü

**Otomatik Kapatma:**
- Stop Loss seviyesine ulaşırsa
- Take Profit seviyesine ulaşırsa
- AI SAT sinyali verirse

### Gelişmiş Strateji (Özelleştirilebilir)

`binance_live_trader.py` dosyasında:

```python
# Kendi stratejinizi ekleyin
if ticker['price_change_24h'] < -5:  # %5 düşüş
    # AL sinyali
    ...
elif ticker['price_change_24h'] > 10:  # %10 yükseliş
    # SAT sinyali
    ...
```

---

## 🔧 YAPILANDIRMA

### Başlangıç Bakiyesi

`binance_live_trader.py`:
```python
trader = BinanceLiveTrader(initial_balance=10000)  # $10,000
```

### Güncelleme Aralığı

```python
await trader.run_live_trading(interval_seconds=60)  # 60 saniye
```

### İzlenecek Coinler

```python
# Top 20 coin
symbols = trader.get_top_100_symbols()[:20]

# Veya manuel liste
symbols = ['BTCUSDT', 'ETHUSDT', 'BNBUSDT']
```

### AI Analiz Sıklığı

```python
if cycle % 5 == 0:  # Her 5 döngüde bir (5 dakika)
    # AI analizi yap
```

---

## 📈 PERFORMANS TAKİBİ

### Veritabanı Sorguları

**Toplam PnL:**
```sql
SELECT SUM(pnl) FROM trades WHERE status = 'CLOSED'
```

**Kazanma Oranı:**
```sql
SELECT 
    COUNT(CASE WHEN pnl > 0 THEN 1 END) * 100.0 / COUNT(*) as win_rate
FROM trades 
WHERE status = 'CLOSED'
```

**En İyi İşlem:**
```sql
SELECT * FROM trades 
WHERE status = 'CLOSED' 
ORDER BY pnl DESC 
LIMIT 1
```

**En Kötü İşlem:**
```sql
SELECT * FROM trades 
WHERE status = 'CLOSED' 
ORDER BY pnl ASC 
LIMIT 1
```

---

## 🎨 DASHBOARD TASARIMI

### Renk Paleti

- **Arka Plan**: Koyu mor gradyan (#0f0c29 → #302b63)
- **Kartlar**: Şeffaf beyaz (rgba(255,255,255,0.05))
- **Yeşil (Kar)**: #00f260 → #0575e6
- **Kırmızı (Zarar)**: #ff6b6b → #ee5a6f
- **Mor (Vurgu)**: #667eea → #764ba2

### Animasyonlar

- **Fade In**: Sayfa yüklenirken
- **Hover**: Tablo satırları
- **Pulse**: Canlı gösterge
- **Gradient**: Tüm renkler

---

## 🔐 GÜVENLİK

### Paper Trading
- ✅ Gerçek para kullanılmaz
- ✅ Binance API KEY gerekmez
- ✅ Sadece okuma (public API)
- ✅ Sıfır risk

### Veri Güvenliği
- ✅ Lokal veritabanı
- ✅ Lokal AI (Ollama)
- ✅ İnternet sadece fiyat verisi için

---

## 🐛 SORUN GİDERME

### Dashboard Açılmıyor

```powershell
# Port kontrolü
netstat -ano | findstr :8000

# Port meşgulse, farklı port kullanın
# professional_ai_dashboard.py içinde:
uvicorn.run(app, host="0.0.0.0", port=8001)
```

### Binance Bağlantı Hatası

```powershell
# İnternet bağlantısını kontrol edin
ping api.binance.com

# Firewall ayarlarını kontrol edin
```

### AI Çalışmıyor

```powershell
# Ollama servisini kontrol edin
Invoke-WebRequest http://localhost:11434/api/tags

# Çalışmıyorsa başlatın
ollama serve
```

### Veritabanı Hatası

```powershell
# Veritabanını sıfırlayın
Remove-Item data/trading.db
python binance_live_trader.py  # Yeniden oluşturur
```

---

## 📚 DOSYA YAPISI

```
trading_system/
├── binance_live_trader.py          # Ana trading motoru
├── professional_ai_dashboard.py    # Profesyonel dashboard
├── advanced_ai_engine.py           # Gelişmiş AI motoru
├── ai_assistant.py                 # Lokal AI asistan
├── start_trading.ps1               # Hızlı başlatma
└── data/
    └── trading.db                  # SQLite veritabanı
        ├── live_prices             # Canlı fiyatlar
        ├── active_positions        # Açık pozisyonlar
        ├── trades                  # Tüm işlemler
        └── account_balance         # Hesap geçmişi
```

---

## 🎯 SONRAKİ ADIMLAR

1. ✅ Sistemi başlatın (`.\start_trading.ps1`)
2. ✅ Dashboard'u açın (http://localhost:8000)
3. ✅ AI'ın işlem yapmasını izleyin
4. ✅ Performansı analiz edin
5. 🔄 Stratejiyi özelleştirin
6. 🔄 Daha fazla coin ekleyin
7. 🔄 Kendi AI modelinizi eğitin

---

## ⚠️ UYARILAR

- **Paper Trading**: Bu sistem eğitim amaçlıdır
- **Gerçek Para**: Gerçek para ile işlem yapmayın
- **Test Edin**: Önce kağıt üzerinde test edin
- **Risk**: Kripto piyasaları volatildir
- **Sorumluluk**: Kendi kararlarınızı verin

---

**🎉 Profesyonel AI Trading sisteminiz hazır!**

**Başarılar! 🚀**
