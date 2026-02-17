# 🚀 Hızlı Başlangıç Rehberi

**5 Dakikada sistemi çalıştırın!**

---

## ⚡ Hızlı Kurulum

### 1️⃣ Projeyi İndirin
```bash
cd C:\Users\HP\Desktop\ai\trading_system
```

### 2️⃣ Python Virtual Environment Oluşturun
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 3️⃣ Bağımlılıkları Yükleyin
```bash
pip install -r requirements.txt
```

### 4️⃣ Ortam Değişkenlerini Ayarlayın
```bash
# .env dosyasını oluştur
copy config\.env.example config\.env
```

**Minimum gerekli ayarlar** (`.env` dosyasını düzenle):
```env
# AI API Key (en az birini ayarlayın)
ANTHROPIC_API_KEY=sk-ant-...    # Claude için
# veya
OPENAI_API_KEY=sk-...           # GPT için

# Exchange API (test için gerekli değil ama önerilen)
BINANCE_API_KEY=your_binance_key
BINANCE_API_SECRET=your_binance_secret
```

### 5️⃣ İlk Test Çalıştırması
```bash
python main.py
```

**Beklenen Çıktı:**
```
==============================================================================
🤖 INITIALIZING AUTONOMOUS AI TRADING SYSTEM
==============================================================================
✅ System initialized with $10,000.00 capital
Initializing system components...
✅ All components initialized

==============================================================================
🔄 STARTING TRADING CYCLE - BTC/USDT
==============================================================================

📊 Step 1: Collecting market data...
✅ Market data collected (quality: 1.00)

📈 Step 2: Generating technical signals...
✅ Technical signal: BUY (confidence: 0.75)

📰 Step 3: Analyzing news sentiment...
✅ News sentiment: 0.30 (10 items)

⛓️ Step 4: Analyzing on-chain data...
✅ On-chain signal: BULLISH (confidence: 0.65)

🔀 Step 5: Fusing all signals...
✅ Fused signal: BUY (confidence: 0.76)

🧠 Step 6: AI decision making...
✅ AI Decision: OPEN_LONG (confidence: 0.76)
   Stop-loss: $42,000.00
   Take-profit 1: $44,500.00

🛡️ Step 7: Risk engine approval...
✅ TRADE APPROVED by Risk Engine (position size: 5.00%)

📤 Step 8: Executing trade...
⚠️ PAPER TRADING MODE - No real orders sent

==============================================================================
📊 SYSTEM STATUS
==============================================================================
Capital: $10,000.00
Total PnL: $0.00 (0.00%)
Daily PnL: $0.00 (0.00%)
Open positions: 0
Consecutive losses: 0
Emergency shutdown: False
==============================================================================
```

✅ **Başarılı!** Sistem çalışıyor!

---

## 🎯 Sonraki Adımlar

### Option 1: Paper Trading Modu (Önerilen)
Gerçek para kullanmadan, canlı verilerle test edin:

```python
# main.py dosyasını düzenle
async def main():
    system = TradingSystem(config_dir='config')

    # Sürekli çalışma - her 60 dakikada bir cycle
    await system.run_continuous('BTC/USDT', interval_minutes=60)

if __name__ == "__main__":
    asyncio.run(main())
```

Sonra çalıştır:
```bash
python main.py
```

### Option 2: Backtesting (Geçmiş Veri Testi)
Geçmiş verilerle strateji performansını test edin:

```bash
# TODO: Backtesting modülü eklenecek
python backtesting/simulator.py --symbol BTC/USDT --start 2023-01-01 --end 2024-01-01
```

### Option 3: Production Modu (Gerçek Para)
⚠️ **SADECE test ve paper trading başarılı olduktan sonra!**

1. `config/system_limits.yaml` → `environment: production`
2. Exchange API'sinde withdrawal iznini **KAPALI** tutun
3. IP whitelist ekleyin
4. Küçük sermaye ile başlayın ($100-$500)

---

## 🔧 Ayarları Özelleştirin

### Risk Limitleri
`config/risk_rules.yaml` dosyasını düzenle:

```yaml
capital_preservation:
  max_daily_loss_pct: 2.0      # Günlük max kayıp %2 (değiştir: 1.0, 3.0, vb.)
  max_trade_loss_pct: 0.5       # Trade başına max kayıp %0.5
  max_total_drawdown_pct: 10.0  # Total max drawdown %10
```

### Trading Sembolü
`main.py`:
```python
await system.run_trading_cycle('ETH/USDT')  # Ethereum
await system.run_trading_cycle('SOL/USDT')  # Solana
await system.run_trading_cycle('BNB/USDT')  # BNB
```

### Cycle Sıklığı
```python
# Her 30 dakikada bir
await system.run_continuous('BTC/USDT', interval_minutes=30)

# Her 15 dakikada bir (agresif)
await system.run_continuous('BTC/USDT', interval_minutes=15)

# Her 2 saatte bir (konservatif)
await system.run_continuous('BTC/USDT', interval_minutes=120)
```

### AI Model Seçimi
`config/system_limits.yaml`:
```yaml
ai_engine:
  model_type: "claude"  # veya "gpt"
```

---

## 📊 Logları İzleme

### Real-time Log Takibi
```bash
# Windows PowerShell
Get-Content logs\trading_system.log -Wait -Tail 50

# Linux/Mac
tail -f logs/trading_system.log
```

### Log Seviyeleri
`main.py`:
```python
logging.basicConfig(
    level=logging.DEBUG,  # DEBUG, INFO, WARNING, ERROR
    ...
)
```

---

## 🧪 Test Komutları

### Test 1: Veri Toplama
```bash
python -m data_layer.market_collector
```

### Test 2: Teknik Analiz
```bash
python -m signal_layer.technical_engine
```

### Test 3: AI Karar
```bash
python -m ai_engine.decision_model
```

### Test 4: Risk Motoru
```bash
python -m risk_engine.risk_gatekeeper
```

---

## 🐳 Docker ile Çalıştırma

### Build
```bash
docker-compose build
```

### Run
```bash
docker-compose up -d
```

### Logları İzle
```bash
docker-compose logs -f trading-system
```

### Durdur
```bash
docker-compose down
```

---

## ❓ Sık Karşılaşılan Sorunlar

### Problem: "ModuleNotFoundError: No module named 'ta'"
**Çözüm:**
```bash
pip install ta ta-lib pandas-ta
```

### Problem: "No API client available"
**Çözüm:**
`.env` dosyasında `ANTHROPIC_API_KEY` veya `OPENAI_API_KEY` ayarla

### Problem: "Failed to fetch market data"
**Çözüm:**
- İnternet bağlantınızı kontrol edin
- Binance API'nin erişilebilir olduğunu doğrulayın
- VPN kullanıyorsanız kapatmayı deneyin

### Problem: "TRADE VETOED by Risk Engine"
**Çözüm:**
Bu normal! Risk motoru işlemi güvenli bulmadı. Logları incele:
```
❌ TRADE REJECTED by Risk Engine: Max positions reached: 3/3
```

---

## 📈 İlk 24 Saat Kontrol Listesi

- [ ] Sistem başarıyla çalışıyor
- [ ] Loglar düzgün oluşuyor
- [ ] Market data düzgün çekiliyor
- [ ] AI kararlar veriyor
- [ ] Risk motoru çalışıyor
- [ ] Paper trading sonuçları kayıt ediliyor
- [ ] Emergency shutdown test edildi
- [ ] Sistem 24 saat kesintisiz çalıştı

---

## 🚨 Emergency Shutdown Test

Sistemi manuel olarak test edin:

```python
# risk_gatekeeper.py içinde
gatekeeper._trigger_emergency_shutdown("Manual test")
```

veya günlük zarar limitini test için düşürün:
```yaml
max_daily_loss_pct: 0.1  # %0.1 (test için)
```

---

## 📞 Yardım

Sorun mu yaşıyorsunuz?

1. **README.md** dosyasını okuyun
2. **Logları** kontrol edin: `logs/trading_system.log`
3. **GitHub Issues** açın (varsa)
4. **Discord/Telegram** topluluğuna katılın (varsa)

---

## ✅ Başarılı Kurulum Kontrolü

Sistem düzgün çalışıyorsa şunları görmelisiniz:

✅ Market data quality score > 0.95
✅ Technical signals üretiliyor
✅ AI confidence scores > 0.70
✅ Risk engine approval çalışıyor
✅ Paper trades loglanıyor
✅ System status güncel

---

**🎉 Tebrikler! Sisteminiz çalışıyor!**

Şimdi:
1. **Paper trading** ile birkaç gün test edin
2. **Backtest** sonuçlarını inceleyin
3. **Risk parametrelerini** optimize edin
4. **Production**a geçmeye hazır olun

**📌 Unutmayın: Sermaye koruma her şeyden önceliklidir!**
