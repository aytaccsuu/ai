# 📱 TELEGRAM BOT KURULUMU - ÖNEMLİ!

Botunuzun kullanıcı adı: **@Arinaitest_bot**
(Görünen ad: Paramakk_bot)

Telegram bildirimlerinin çalışması için **Chat ID**'nizi almamız gerekiyor. Lütfen aşağıdaki adımları sırasıyla uygulayın:

## Adım 1: Bota Mesaj Gönderin

1. Telegram'da arama kısmına **@Arinaitest_bot** yazın (veya [tıklayın](https://t.me/Arinaitest_bot)).
2. Botu başlatın (`/start` komutunu gönderin).
3. "Merhaba" gibi herhangi bir mesaj gönderin.

## Adım 2: Chat ID'nizi Otomatik Bulun

Terminalde şu komutu çalıştırın:

```bash
python get_telegram_chat_id.py
```

Bu komut Chat ID'nizi bulup size gösterecektir.

## Adım 3: Ayarları Güncelleyin

Bulunan Chat ID'yi `config/.env` dosyasına ekleyin:

1. `config/.env` dosyasını açın.
2. `TELEGRAM_CHAT_ID=YOUR_CHAT_ID_HERE` satırını bulun.
3. `YOUR_CHAT_ID_HERE` yerine bulduğunuz numarayı yazın.
   - Örnek: `TELEGRAM_CHAT_ID=123456789`

---

## 🚀 Sistemi Başlatma

Ayarları yaptıktan sonra sistemi başlatmak için:

```bash
python start_complete_system.py
```

Sistem durumu artık "ÇALIŞIYOR" olarak görünecektir.
