import requests
import os
import logging
from dotenv import load_dotenv

# Path to the .env file
env_path = os.path.join(os.path.dirname(__file__), 'config', '.env')
load_dotenv(env_path)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("TelegramNotifier")

class TelegramNotifier:
    def __init__(self):
        self.token = os.getenv('TELEGRAM_BOT_TOKEN')
        self.chat_id = os.getenv('TELEGRAM_CHAT_ID')
        self.enabled = bool(self.token and self.chat_id and "YOUR_CHAT_ID" not in self.chat_id)
        self.last_update_id = 0
        
        if not self.enabled:
            logger.warning("⚠️ Telegram bildirimleri pasif! (Token veya Chat ID eksik)")

    def send_message(self, message: str, chat_id=None):
        """Telegram üzerinden mesaj gönder"""
        if not self.enabled:
            return False
            
        target_chat_id = chat_id if chat_id else self.chat_id
        
        try:
            url = f"https://api.telegram.org/bot{self.token}/sendMessage"
            payload = {
                "chat_id": target_chat_id,
                "text": message,
                "parse_mode": "Markdown"
            }
            response = requests.post(url, json=payload, timeout=10)
            if response.status_code == 200:
                return True
            else:
                logger.error(f"Telegram hatası: {response.text}")
                return False
        except Exception as e:
            logger.error(f"Telegram gönderim hatası: {e}")
            return False

    def get_new_messages(self):
        """Gelen yeni mesajları kontrol et"""
        if not self.enabled:
            return []
            
        try:
            url = f"https://api.telegram.org/bot{self.token}/getUpdates"
            params = {"offset": self.last_update_id + 1, "timeout": 1}
            response = requests.get(url, params=params, timeout=15)  # 15 saniye timeout
            
            if response.status_code == 200:
                data = response.json()
                messages = []
                for update in data.get("result", []):
                    self.last_update_id = update["update_id"]
                    
                    # 1. Normal Mesaj (DM veya Grup)
                    if "message" in update:
                        msg = update["message"]
                        if "text" in msg:
                            messages.append({
                                'text': msg["text"].strip(),
                                'chat_id': msg["chat"]["id"],
                                'sender': msg.get("from", {}).get("username", "Unknown"),
                                'type': msg["chat"].get("type", "private")
                            })
                        
                    # 2. Kanal Mesajı (Channel Post)
                    elif "channel_post" in update:
                        post = update["channel_post"]
                        if "text" in post:
                            messages.append({
                                'text': post["text"].strip(),
                                'chat_id': post["chat"]["id"],
                                'sender': "Channel Admin",
                                'type': "channel"
                            })
                        
                return messages
        except Exception as e:
            logger.error(f"Telegram mesaj alma hatası: {e}")
            
        return []

    def send_trade_notification(self, symbol, side, price, quantity, pnl=None, pnl_pct=None, size_usd=None, tp=None, sl=None):
        """İşlem bildirimi gönder"""
        side_tr = "ALIM (BUY)" if side == "BUY" else "SATIM (SELL)"
        
        if pnl is None:
            # POZİSYON AÇILIŞI
            emoji = "🟢" if side == "BUY" else "🔴"
            title = f"{emoji} {side_tr} POZİSYONU AÇILDI"
            
            message = f"*{title}*\n\n"
            message += f"🪙 *Sembol:* {symbol}\n"
            message += f"💵 *Giriş Fiyatı:* ${price:,.4f}\n"
            message += f"💰 *İşlem Tutarı:* ${size_usd:,.2f} ({quantity:.6f})\n"
            
            if tp:
                message += f"🎯 *Take Profit:* ${tp:,.4f}\n"
            if sl:
                message += f"🛑 *Stop Loss:* ${sl:,.4f}\n"
                
        else:
            # POZİSYON KAPANIŞI
            emoji = "✅" if pnl > 0 else "❌"
            title = f"{emoji} {side_tr} İŞLEM KAPATILDI"
            
            message = f"*{title}*\n\n"
            message += f"🪙 *Sembol:* {symbol}\n"
            message += f"💵 *Çıkış Fiyatı:* ${price:,.4f}\n"
            
            pnl_emoji = "🔥 KÂR" if pnl >= 0 else "🔻 ZARAR"
            message += f"\n{pnl_emoji}: ${pnl:,.2f} (%{pnl_pct:.2f})"

        message += f"\n\n🤖 _AI Trading Bot_"
        return self.send_message(message)

    def send_pnl_report(self, balance, equity, positions, stats):
        """Mevcut PnL durumunu raporla (DEVRE DIŞI BIRAKILDI - DUPLICATE FIX)"""
        # BU FONKSİYON OTOMATİK OLARAK ÇAĞRILIYOR VE DUPLICATE MESAJ ATIYOR
        # O YÜZDEN GEÇİCİ OLARAK DEVRE DIŞI BIRAKILDI.
        # Asıl detaylı rapor main_full_autonomous.py içinde send_detailed_pnl_report tarafından gönderiliyor.
        logger.warning("send_pnl_report çağrıldı ancak duplicate mesajı önlemek için engellendi.")
        return True

    def send_error_notification(self, error_msg):
        """Hata bildirimi gönder"""
        message = f"🚨 *SİSTEM HATASI*\n\n"
        message += f"❌ `{error_msg}`\n\n"
        message += f"⚠️ Lütfen sistemi kontrol edin."
        return self.send_message(message)

if __name__ == "__main__":
    # Test
    notifier = TelegramNotifier()
    if notifier.enabled:
        notifier.send_message("🚀 *AI Trading Sistemi* başlatıldı ve Telegram bağlantısı aktif!")
    else:
        print("Telegram konfigürasyonu eksik! Lütfen config/.env dosyasını güncelleyin.")
