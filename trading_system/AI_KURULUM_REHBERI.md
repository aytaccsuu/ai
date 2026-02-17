# 🤖 Lokal AI Kurulum ve Kullanım Rehberi

## 📋 Sistem Özellikleri
- **İşlemci**: Intel Core i7-1165G7 (11. Nesil, 4 çekirdek, 8 thread)
- **RAM**: 16 GB
- **Önerilen Model**: Llama 3.2 (3B) - Sisteminiz için ideal!

## 🚀 Kurulum Adımları

### 1. Ollama Kurulumu

Ollama indirme işlemi devam ediyor. İndirme tamamlandığında:

```powershell
# İndirilen dosyayı çalıştırın
Start-Process "$env:TEMP\OllamaSetup.exe"
```

Kurulum sihirbazını takip edin:
- ✅ "Next" butonuna tıklayın
- ✅ Kurulum klasörünü seçin (varsayılan önerilir)
- ✅ "Install" butonuna tıklayın
- ✅ Kurulum tamamlandığında "Finish"

### 2. Ollama Servisini Başlatma

Kurulum sonrası Ollama otomatik başlar. Manuel başlatmak için:

```powershell
# Yeni PowerShell penceresi açın ve çalıştırın
ollama serve
```

Bu pencereyi açık tutun! Ollama arka planda çalışacak.

### 3. AI Modelini İndirme

Yeni bir PowerShell penceresi açın:

```powershell
# Llama 3.2 (3B) modelini indirin - 16GB RAM için ideal
ollama pull llama3.2:3b
```

**Model Boyutu**: ~2GB (indirme süresi: 5-10 dakika)

**Alternatif Modeller**:
```powershell
# Daha küçük model (1.5GB)
ollama pull llama3.2:1b

# Daha büyük model (daha iyi performans, 4.5GB)
ollama pull llama3.2
```

### 4. AI Asistanı Test Etme

```powershell
cd c:\Users\HP\Desktop\ai\trading_system
python ai_assistant.py
```

Başarılı ise şu çıktıyı göreceksiniz:
```
🤖 AI Asistan Test Ediliyor...
✅ Ollama bağlantısı başarılı!
📦 Mevcut modeller: llama3.2:3b
💬 Test sorusu gönderiliyor...
🤖 AI Yanıtı: [AI'ın yanıtı]
```

## 💡 Kullanım Örnekleri

### Python'da Kullanım

```python
from ai_assistant import LocalAIAssistant

# AI asistanı başlat
ai = LocalAIAssistant()

# Piyasa analizi
coin_data = {
    "BTC": {"price": 84000, "change_24h": 2.5},
    "ETH": {"price": 2800, "change_24h": 1.8}
}
analysis = ai.analyze_market_data(coin_data)
print(analysis)

# Sohbet
response = ai.chat("Bitcoin için stop loss nerede olmalı?")
print(response)

# Piyasa özeti
prices = {"BTC": 84000, "ETH": 2800, "SOL": 180}
summary = ai.get_market_summary(prices)
print(summary)
```

### Trading Dashboard'a Entegrasyon

AI önerileri trading dashboard'unuzda otomatik görünecek:
- 📊 Gerçek zamanlı piyasa analizi
- 🎯 AI destekli trading önerileri
- ⚠️ Risk uyarıları
- 💬 Sohbet asistanı

## 🔧 Sorun Giderme

### Ollama Çalışmıyor
```powershell
# Servisi yeniden başlatın
taskkill /F /IM ollama.exe
ollama serve
```

### Model İndirilemiyor
```powershell
# İnternet bağlantısını kontrol edin
# Proxy kullanıyorsanız:
$env:HTTP_PROXY="http://proxy:port"
ollama pull llama3.2:3b
```

### Python Bağlantı Hatası
```powershell
# Ollama'nın çalıştığından emin olun
curl http://localhost:11434/api/tags
```

## 📊 Performans Beklentileri

**Sisteminizde (i7-1165G7, 16GB RAM)**:
- ✅ Llama 3.2 (3B): **Mükemmel** - Yanıt süresi 2-5 saniye
- ✅ Llama 3.2 (1B): **Çok Hızlı** - Yanıt süresi 1-2 saniye
- ⚠️ Llama 3.2 (7B+): **Yavaş** - Önerilmez

## 🎯 Sonraki Adımlar

1. ✅ Ollama kurulumunu tamamlayın
2. ✅ Llama 3.2:3b modelini indirin
3. ✅ `ai_assistant.py` ile test edin
4. 🔄 Trading dashboard'a AI entegrasyonu (otomatik)

## 📚 Ek Kaynaklar

- **Ollama Dokümantasyonu**: https://github.com/ollama/ollama
- **Model Listesi**: https://ollama.com/library
- **API Referansı**: https://github.com/ollama/ollama/blob/main/docs/api.md

## 💬 Destek

Herhangi bir sorun yaşarsanız:
1. Ollama servisinin çalıştığından emin olun
2. Model indirildiğini kontrol edin: `ollama list`
3. Test scriptini çalıştırın: `python ai_assistant.py`

---

**Not**: Bu AI tamamen bilgisayarınızda çalışır, internet gerektirmez (model indirildikten sonra)!
