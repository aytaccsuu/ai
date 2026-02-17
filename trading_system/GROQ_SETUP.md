# GROQ API KURULUMU - TAMAMEN ÜCRETSIZ! 🚀

## Groq Nedir?

Groq, **tamamen ücretsiz** ve **dünyada en hızlı** AI inference sağlayıcısıdır.

### Avantajlar
- ✅ **100% ÜCRETSIZ**: Kredi kartı gerekmez
- ✅ **ÇOK HIZLI**: 70-300 token/saniye (Claude'dan 10x daha hızlı!)
- ✅ **GÜÇLÜ**: Llama 3.1 70B model
- ✅ **YETERLİ LIMIT**: 30 request/dk, 6000 token/dk (bizim için yeterli)
- ✅ **FİNANSAL ANALİZ**: Llama specialized models

## API Key Alma (2 Dakika)

### Adım 1: Kayıt Ol
1. https://console.groq.com adresine git
2. "Sign Up" tıkla
3. Email ile kayıt ol (Google/GitHub da olur)
4. Email doğrula

### Adım 2: API Key Oluştur
1. Dashboard'a gir
2. Sol menüden "API Keys" tıkla
3. "Create API Key" tıkla
4. İsim ver (örn: "Trading Bot")
5. **API Key'i kopyala** (bir daha gösterilmeyecek!)

### Adım 3: .env Dosyasına Ekle

`config/.env` dosyasını aç ve ekle:

```env
# GROQ AI (ÜCRETSIZ)
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

**ÖNEMLİ**: `gsk_` ile başlayan key'i yapıştır

## Kullanım Limitleri (Ücretsiz Plan)

```
✅ 30 request/dakika
✅ 6000 token/dakika
✅ 14,400 request/gün
✅ 3,456,000 token/gün
```

### Bizim Sistemimiz için Yeterli mi?

**EVET!** Hesaplama:

```
Tarama aralığı: 2 dakika
50 coin analizi/tarama
= 50 request / 2 dakika
= 25 request/dakika

Groq limit: 30 request/dakika
SONUÇ: %100 yeterli! ✅
```

## Kullanılan Model

```python
Model: "llama-3.1-70b-versatile"
Parametreler: 70 milyar
Hız: ~150 token/saniye
Kalite: GPT-4 seviyesinde
Fiyat: ÜCRETSIZ
```

## Sistem Değişiklikleri

### Önceki Sistem (Ücretli)
```
Claude AI ($$$) → OpenAI ($$) → Local (zayıf)
```

### Yeni Sistem (ÜCRETSIZ)
```
Groq AI (ÜCRETSIZ & HIZLI) → Local (fallback)
```

## Test Etme

API key'i ekledikten sonra test et:

```bash
cd C:\Users\HP\Desktop\ai\trading_system\ai_engine
python groq_decision_engine.py
```

Başarılı output:
```
[GROQ AI] Initialized with model: llama-3.1-70b-versatile
[GROQ AI] BTC/USDT: BUY (confidence: 75.0%)
[REASONING] OVERSOLD + UPTREND: RSI 32.0 < 35, bullish trend
```

## Sistem Başlatma

```bash
cd C:\Users\HP\Desktop\ai\trading_system
python launch_system.py
```

Log'da göreceksiniz:
```
[HYBRID AI] Groq AI engine loaded (ÜCRETSIZ)
[HYBRID AI] Active engine: GROQ
```

## Hata Giderme

### "GROQ_API_KEY not found"
**Çözüm**: .env dosyasını kontrol et, key'i doğru yapıştırdın mı?

### "groq module not found"
**Çözüm**:
```bash
pip install groq
```

### "Rate limit exceeded"
**Çözüm**: 1 dakika bekle, sistem otomatik Local AI'ya geçecek

### "Invalid API key"
**Çözüm**:
1. https://console.groq.com → API Keys
2. Yeni key oluştur
3. .env dosyasını güncelle

## Performans Karşılaştırma

| AI | Hız | Maliyet | Kalite |
|---|---|---|---|
| Claude Sonnet | 20 t/s | $$$ | 10/10 |
| GPT-4 | 15 t/s | $$$ | 10/10 |
| **Groq Llama 3.1 70B** | **150 t/s** | **ÜCRETSIZ** | **9/10** |
| Local AI | Hızlı | Ücretsiz | 6/10 |

## Özet

1. ✅ https://console.groq.com → Kayıt ol
2. ✅ API Key oluştur
3. ✅ .env dosyasına ekle: `GROQ_API_KEY=gsk_...`
4. ✅ Sistemi başlat: `python launch_system.py`
5. ✅ Dashboard'da izle: http://localhost:5000

**Tebrikler! Artık ÜCRETSIZ ve ÇOK HIZLI AI kullanıyorsunuz!** 🚀
