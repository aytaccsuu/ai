# 🤖 Lokal AI Trading Sistemi - Hızlı Başlangıç

## 📋 Sistem Bilgileri

**Bilgisayar Özellikleri:**
- İşlemci: Intel Core i7-1165G7 (11. Nesil, 4 çekirdek, 8 thread)
- RAM: 16 GB
- İşletim Sistemi: Windows

**Önerilen AI Modeli:**
- Llama 3.2 (3B) - Sisteminiz için MÜKEMMEL!
- Model Boyutu: ~2GB
- Yanıt Süresi: 2-5 saniye
- RAM Kullanımı: ~4-6GB

---

## 🚀 3 ADIMDA KURULUM

### ADIM 1: Ollama Kurulumu

Ollama indirme işlemi devam ediyor. İndirme tamamlandığında:

```powershell
# Otomatik kurulum scripti (ÖNERİLEN)
cd c:\Users\HP\Desktop\ai\trading_system
.\install_ollama.ps1
```

**VEYA Manuel Kurulum:**

```powershell
# 1. İndirilen dosyayı çalıştırın
Start-Process "$env:TEMP\OllamaSetup.exe"

# 2. Kurulum sihirbazını takip edin
#    - Next > Install > Finish
```

### ADIM 2: Ollama Servisi ve Model

```powershell
# 1. Yeni PowerShell penceresi açın ve servisi başlatın
ollama serve
# ⚠️ Bu pencereyi AÇIK TUTUN!

# 2. Başka bir PowerShell penceresi açın ve model indirin
ollama pull llama3.2:3b
# ⏳ İndirme süresi: 5-10 dakika
```

### ADIM 3: Test ve Çalıştırma

```powershell
# AI asistanını test edin
cd c:\Users\HP\Desktop\ai\trading_system
python ai_assistant.py
```

Başarılı ise şunu göreceksiniz:
```
🤖 AI Asistan Test Ediliyor...
✅ Ollama bağlantısı başarılı!
📦 Mevcut modeller: llama3.2:3b
💬 Test sorusu gönderiliyor...
🤖 AI Yanıtı: [AI'ın yanıtı]
```

---

## 💡 KULLANIM

### Seçenek 1: Hızlı Başlangıç Menüsü (ÖNERİLEN)

```powershell
.\start_ai.ps1
```

Menüden seçim yapın:
1. 🧪 AI Asistanı Test Et
2. 🌐 AI API Sunucusunu Başlat
3. 📊 Trading Dashboard'u Başlat
4. 🔧 Ollama Servisi Başlat
5. 📥 Model İndir

### Seçenek 2: Manuel Başlatma

**AI API Sunucusu:**
```powershell
python ai_api.py
# API: http://localhost:8001
# Docs: http://localhost:8001/docs
```

**Trading Dashboard (AI Entegreli):**
```powershell
python turkish_dashboard.py
# Dashboard: http://localhost:8000
```

**AI Asistan Test:**
```powershell
python ai_assistant.py
```

---

## 🎯 ÖZELLİKLER

### AI Asistan Yetenekleri

1. **📊 Piyasa Analizi**
   - Gerçek zamanlı coin analizi
   - Trend tespiti
   - Risk değerlendirmesi

2. **🎯 Trading Önerileri**
   - AL/SAT/BEKLE sinyalleri
   - Güven skorları
   - Stop-loss önerileri

3. **💬 Sohbet Asistanı**
   - Trading stratejileri
   - Teknik analiz soruları
   - Piyasa yorumları

4. **📈 Sinyal Analizi**
   - Strateji değerlendirmesi
   - Risk/ödül analizi
   - Performans önerileri

### API Endpoints

```
GET  /ai/status          - AI servis durumu
POST /ai/chat            - AI ile sohbet
POST /ai/analyze/market  - Piyasa analizi
POST /ai/analyze/signal  - Sinyal analizi
GET  /ai/summary         - Piyasa özeti
```

---

## 🔧 SORUN GİDERME

### Ollama Çalışmıyor

```powershell
# Servisi yeniden başlatın
taskkill /F /IM ollama.exe
ollama serve
```

### Model Bulunamıyor

```powershell
# Mevcut modelleri kontrol edin
ollama list

# Model yoksa indirin
ollama pull llama3.2:3b
```

### Python Bağlantı Hatası

```powershell
# Ollama'nın çalıştığını kontrol edin
curl http://localhost:11434/api/tags

# Çalışmıyorsa başlatın
ollama serve
```

### Port Zaten Kullanımda

```powershell
# 8001 portunu kullanan programı bulun
netstat -ano | findstr :8001

# Programı sonlandırın (PID ile)
taskkill /F /PID <PID_NUMARASI>
```

---

## 📚 PYTHON KULLANIM ÖRNEKLERİ

### Örnek 1: Basit Sohbet

```python
from ai_assistant import LocalAIAssistant

ai = LocalAIAssistant()
response = ai.chat("Bitcoin için stop loss nerede olmalı?")
print(response)
```

### Örnek 2: Piyasa Analizi

```python
from ai_assistant import LocalAIAssistant

ai = LocalAIAssistant()

coin_data = {
    "BTC": {"price": 84000, "change_24h": 2.5, "volume": 28000000000},
    "ETH": {"price": 2800, "change_24h": 1.8, "volume": 15000000000}
}

analysis = ai.analyze_market_data(coin_data)
print(f"AI Analizi:\n{analysis}")
```

### Örnek 3: Trading Sinyali Analizi

```python
from ai_assistant import LocalAIAssistant

ai = LocalAIAssistant()

signal_data = {
    "coin": "BTC/USDT",
    "signal": "AL",
    "confidence": 0.75,
    "strategy": "MACD",
    "price": 84000
}

analysis = ai.analyze_trading_signal(signal_data)
print(f"Sinyal Analizi:\n{analysis}")
```

### Örnek 4: API Kullanımı

```python
import requests

# Piyasa özeti al
response = requests.get(
    "http://localhost:8001/ai/summary",
    params={"btc": 84000, "eth": 2800, "sol": 180}
)
print(response.json()["summary"])

# Sohbet
response = requests.post(
    "http://localhost:8001/ai/chat",
    json={"message": "Bugün hangi coini önerirsin?"}
)
print(response.json()["response"])
```

---

## 📊 PERFORMANS İPUÇLARI

### RAM Optimizasyonu

```powershell
# Daha küçük model kullanın (daha hızlı)
ollama pull llama3.2:1b

# Veya Python'da belirtin
ai = LocalAIAssistant(model="llama3.2:1b")
```

### Yanıt Hızını Artırma

```python
# Temperature'ı düşürün (daha deterministik)
response = ai.generate(prompt, temperature=0.1)

# Kısa promptlar kullanın
# ❌ Kötü: Uzun ve detaylı açıklamalar
# ✅ İyi: Kısa ve net sorular
```

---

## 🎯 SONRAKI ADIMLAR

1. ✅ Ollama'yı kurun ve test edin
2. ✅ Llama 3.2:3b modelini indirin
3. ✅ `ai_assistant.py` ile test edin
4. 🔄 Trading dashboard'a AI entegrasyonu (otomatik)
5. 🔄 Kendi stratejilerinizi AI ile geliştirin

---

## 📖 EK KAYNAKLAR

- **Detaylı Kurulum**: `AI_KURULUM_REHBERI.md`
- **Trading Dashboard**: `DASHBOARD_KULLANIM.md`
- **Ollama Dokümantasyonu**: https://github.com/ollama/ollama
- **Model Listesi**: https://ollama.com/library

---

## ⚡ HIZLI KOMUTLAR

```powershell
# Kurulum
.\install_ollama.ps1

# Hızlı başlangıç
.\start_ai.ps1

# AI test
python ai_assistant.py

# API başlat
python ai_api.py

# Dashboard başlat
python turkish_dashboard.py

# Ollama servis
ollama serve

# Model indir
ollama pull llama3.2:3b

# Model listesi
ollama list
```

---

**🎉 Başarılar! Artık lokal AI trading sisteminiz hazır!**

**Not**: Bu AI tamamen bilgisayarınızda çalışır, internet gerektirmez (model indirildikten sonra)!
