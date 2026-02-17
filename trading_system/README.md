# 🤖 AI Tabanlı Otonom Trading Sistemi

**24/7 Çalışan, Yapay Zeka Destekli, Risk Odaklı Kripto Trading Botu**

---

## 📋 İçindekiler
- [Genel Bakış](#genel-bakış)
- [Mimari](#mimari)
- [Özellikler](#özellikler)
- [Kurulum](#kurulum)
- [Kullanım](#kullanım)
- [Güvenlik](#güvenlik)
- [Test](#test)
- [Katkıda Bulunma](#katkıda-bulunma)

---

## 🎯 Genel Bakış

Bu sistem, **tamamen otonom** bir kripto trading botu'dur. İnsan müdahalesi olmadan:

- 📊 Piyasa verilerini analiz eder (OHLCV, order book, funding rates)
- 📰 Haberleri ve sosyal medya duyarlılığını takip eder
- ⛓️ On-chain verileri (whale hareketleri, exchange akışları) inceler
- 🧠 AI ile alım/satım kararları verir
- 🛡️ **Risk motoru** tüm kararları kontrol eder (NİHAİ OTORİTE)
- 📤 Emirleri otomatik olarak iletir
- 📈 Performansı sürekli izler

### ⚠️ Önemli Kurallar

1. ❌ **Stop-loss olmadan işlem ASLA açılmaz**
2. ❌ **Risk motoru veto ederse işlem yapılmaz**
3. ❌ **Günlük zarar limiti aşılırsa sistem DURUR**
4. ❌ **İnsan manuel işlem açamaz** (sadece sistemi durdurabilir)
5. ✅ **Sermaye koruma her şeyden önceliklidir**

---

## 🏗️ Mimari

```
┌─────────────────┐
│   Data Layer    │  ← Market, News, On-chain veri toplama
└────────┬────────┘
         ↓
┌─────────────────┐
│  Signal Layer   │  ← Teknik, haber, on-chain sinyaller
└────────┬────────┘
         ↓
┌─────────────────┐
│  AI Engine      │  ← Claude/GPT ile karar verme
└────────┬────────┘
         ↓
┌─────────────────┐
│  Risk Engine    │  ← NİHAİ OTORİTE (veto yetkisi)
└────────┬────────┘
         ↓
┌─────────────────┐
│ Execution Engine│  ← Emir gönderme
└────────┬────────┘
         ↓
┌─────────────────┐
│    Exchange     │
└─────────────────┘
```

### Modüller

#### 1️⃣ **Data Layer**
- `market_collector.py` - OHLCV, order book, funding rates
- `news_collector.py` - CryptoPanic, NewsAPI entegrasyonu
- `onchain_collector.py` - Glassnode, whale tracker
- `data_validator.py` - Veri kalite kontrolü

#### 2️⃣ **Signal Layer**
- `technical_engine.py` - RSI, MACD, EMA, Bollinger, ATR
- `signal_fusion.py` - Tüm sinyalleri birleştirir

#### 3️⃣ **AI Engine**
- `decision_model.py` - Claude/GPT ile karar verme

#### 4️⃣ **Risk Engine** (🔴 KRİTİK)
- `risk_gatekeeper.py` - **NİHAİ OTORİTE**
  - Günlük zarar limiti
  - Maksimum pozisyon sayısı
  - Volatilite filtreleri
  - Stop-loss zorunluluğu
  - Emergency shutdown

---

## ✨ Özellikler

### ✅ Veri Kaynakları
- Binance, Bybit, OKX (market data)
- CryptoPanic, NewsAPI (haberler)
- Glassnode, Nansen (on-chain)
- Twitter, Reddit (sosyal medya - opsiyonel)

### ✅ Teknik Göstergeler
- RSI (14)
- MACD (12, 26, 9)
- EMA (20, 50, 200)
- Bollinger Bands
- ATR (volatilite)
- Volume analizi
- Support/Resistance

### ✅ AI Karar Mekanizması
- Claude 3.5 Sonnet veya GPT-4
- Confidence scoring (0-1)
- Reasoning (açıklanabilir kararlar)
- Conservative mode (varsayılan)

### ✅ Risk Yönetimi
- **Günlük max zarar:** 2% (config'de ayarlanabilir)
- **Trade başına max zarar:** 0.5%
- **Max drawdown:** 10% → Emergency shutdown
- **Min confidence:** 0.70
- **Max açık pozisyon:** 3
- **Volatilite filtresi:** ATR > 5% ise trade yok
- **Loss streak koruması:** 3 ardışık kayıp → 1 saat pause

---

## 🚀 Kurulum

### 1. Gereksinimler
- Python 3.10+
- pip veya conda

### 2. Bağımlılıkları Yükle
```bash
cd trading_system
pip install -r requirements.txt
```

### 3. API Anahtarlarını Ayarla
```bash
cp config/.env.example config/.env
```

`.env` dosyasını düzenle:
```env
# Exchange
BINANCE_API_KEY=your_key
BINANCE_API_SECRET=your_secret

# AI
ANTHROPIC_API_KEY=your_claude_key
OPENAI_API_KEY=your_gpt_key

# Data providers
CRYPTOPANIC_API_KEY=your_key
GLASSNODE_API_KEY=your_key
```

### 4. Risk Kurallarını Ayarla
`config/risk_rules.yaml` dosyasını incele ve gerekirse düzenle:
```yaml
capital_preservation:
  max_daily_loss_pct: 2.0  # Günlük max kayıp %2
  max_trade_loss_pct: 0.5   # Trade başına max kayıp %0.5
  max_total_drawdown_pct: 10.0  # Total max drawdown %10
```

---

## 💻 Kullanım

### Tek Cycle Test (Önerilen - İlk Test)
```bash
python main.py
```

Bu komut:
1. Veri toplar
2. Sinyaller üretir
3. AI karar verir
4. Risk motoru kontrol eder
5. Sonuçları loglar

### Sürekli Çalışma (Production)
`main.py` dosyasındaki son satırları düzenle:
```python
# Tek cycle
# await system.run_trading_cycle('BTC/USDT')

# Sürekli (60 dakika aralıklarla)
await system.run_continuous('BTC/USDT', interval_minutes=60)
```

Sonra çalıştır:
```bash
python main.py
```

### Paper Trading Modu
Varsayılan olarak sistem **paper trading** modundadır. Gerçek para ile trade yapmaz.

Production'a geçmek için:
1. `config/system_limits.yaml` → `environment: production`
2. Exchange API'yi etkinleştir
3. `execution_engine/` modülünü tamamla

---

## 🔒 Güvenlik

### ⚠️ KRİTİK GÜVENLİK KURALLARI

1. **ASLA** withdrawal yetkisi verme
   ```yaml
   security:
     withdrawal_permission: false  # ASLA true yapma
   ```

2. API anahtarlarını **asla** commit etme
   - `.env` dosyası `.gitignore` içinde
   - API anahtarlarını şifreli sakla

3. IP whitelist kullan (production'da)
   ```yaml
   security:
     ip_whitelist:
       enabled: true
       allowed_ips: ["your-server-ip"]
   ```

4. 2FA her zaman aktif
   ```yaml
   security:
     two_factor_auth: true
   ```

5. Kill switch şifresi belirle
   ```env
   KILL_SWITCH_SECRET=your-secret-code
   ```

---

## 🧪 Test

### Unit Tests
```bash
pytest tests/ -v
```

### Backtest (Geçmiş verilerle test)
```bash
python backtesting/simulator.py --symbol BTC/USDT --period 2y
```

### Paper Trading (Canlı veri, sanal para)
```bash
python paper_trading/virtual_exchange.py
```

### Stress Test
```bash
python tests/stress_test.py
```

---

## 📊 Monitoring

### Loglar
```bash
tail -f logs/trading_system.log
```

### Dashboard (Opsiyonel)
```bash
python monitoring/dashboard.py
```
Tarayıcıdan: `http://localhost:5000`

### Alerts
- Telegram: `TELEGRAM_BOT_TOKEN` ayarla
- Discord: `DISCORD_WEBHOOK_URL` ayarla
- Email: SMTP ayarları yap

---

## 🔥 Emergency Shutdown

Sistem otomatik olarak durur eğer:
- Günlük zarar limiti aşılırsa
- Total drawdown %10'u geçerse
- Flash crash tespit edilirse
- API bağlantısı kesilirse
- Veri kalitesi düşerse

### Manuel Shutdown
```python
# CTRL+C ile durdur
# veya kill switch kullan
```

---

## 📈 Performans Metrikleri

Sistem şunları takip eder:
- **Sharpe Ratio** (hedef: > 1.5)
- **Win Rate** (hedef: > 50%)
- **Max Drawdown** (limit: < 10%)
- **Risk/Reward Ratio** (min: 1.5:1)
- **Daily PnL**
- **Total PnL**

---

## 🛠️ Gelişmiş Ayarlar

### Strateji Ağırlıkları
`config/system_limits.yaml`:
```yaml
ai_engine:
  confidence_calculation:
    weights:
      technical: 0.4   # %40 ağırlık
      news: 0.2        # %20 ağırlık
      onchain: 0.2     # %20 ağırlık
      momentum: 0.2    # %20 ağırlık
```

### AI Model Seçimi
```yaml
ai_engine:
  model_type: "claude"  # veya "gpt"
```

### Teknik Gösterge Ayarları
```yaml
technical_indicators:
  primary_indicators:
    - name: "RSI"
      period: 14
      overbought: 70
      oversold: 30
```

---

## 🚨 Sorun Giderme

### "No API client available" Hatası
→ `.env` dosyasında `ANTHROPIC_API_KEY` veya `OPENAI_API_KEY` ayarlandığından emin ol

### "Daily loss limit exceeded"
→ Risk motoru sistemi durdurdu. Gece yarısı otomatik reset olur veya manuel restart yapabilirsin

### "Data validation failed"
→ Veri kalitesi düşük. API bağlantısını kontrol et veya backup exchange kullan

### "Trade vetoed by risk engine"
→ Normal. Risk motoru kararı güvenli bulmadı. Logları incele

---

## 📚 Dokümantasyon

Detaylı dokümantasyon için `docs/` klasörüne bak:
- [Architecture.md](docs/Architecture.md) - Sistem mimarisi
- [Risk_Management.md](docs/Risk_Management.md) - Risk kuralları
- [API_Integration.md](docs/API_Integration.md) - Exchange entegrasyonu
- [Deployment.md](docs/Deployment.md) - Production deployment

---

## ⚖️ Yasal Uyarı

⚠️ **DİKKAT:**
- Bu yazılım EĞİTİM AMAÇLIDIR
- Kripto trading yüksek risklidir
- Kaybetmeyi göze alamayacağınız parayla trade yapmayın
- Hiçbir kazanç garantisi yoktur
- Yazılımı kullanarak tüm riski kabul edersiniz
- Yazılım geliştiricileri sorumlu tutulamaz

---

## 📝 Lisans

MIT License - Detaylar için [LICENSE](LICENSE) dosyasına bakın

---

## 🤝 Katkıda Bulunma

Pull request'ler memnuniyetle karşılanır! Lütfen:
1. Fork yapın
2. Feature branch oluşturun (`git checkout -b feature/amazing-feature`)
3. Commit yapın (`git commit -m 'Add amazing feature'`)
4. Push yapın (`git push origin feature/amazing-feature`)
5. Pull Request açın

---

## 📞 İletişim

Sorular veya öneriler için issue açın.

---

## 🙏 Teşekkürler

Bu sistem şu teknolojileri kullanır:
- [CCXT](https://github.com/ccxt/ccxt) - Exchange API
- [TA-Lib](https://github.com/mrjbq7/ta-lib) - Teknik analiz
- [Anthropic Claude](https://www.anthropic.com/) - AI karar motoru
- [OpenAI GPT](https://openai.com/) - AI karar motoru

---

**🎯 Sermaye Koruma Önceliktir - Risk Yönetimi Her Şeydir**
