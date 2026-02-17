import requests
import os
import time
from dotenv import load_dotenv

env_path = os.path.join(os.path.dirname(__file__), 'config', '.env')
load_dotenv(env_path)

token = os.getenv('TELEGRAM_BOT_TOKEN')

def get_chat_id():
    if not token or "YOUR_BOT_TOKEN" in token:
        print("❌ HATA: Önce config/.env dosyasına TELEGRAM_BOT_TOKEN eklemelisiniz!")
        return

    print(f"🔍 Bot Token: {token[:10]}...{token[-5:]}")
    print("📢 Lütfen Telegram'da botunuza herhangi bir mesaj gönderin, ardından burada ID görünecek...")
    
    url = f"https://api.telegram.org/bot{token}/getUpdates"
    
    while True:
        try:
            response = requests.get(url).json()
            if response.get("result"):
                # En son mesajdan chat ID'yi al
                last_update = response["result"][-1]
                chat_id = last_update["message"]["chat"]["id"]
                username = last_update["message"]["chat"].get("username", "Bilinmiyor")
                
                print(f"\n✅ Bulundu!")
                print(f"👤 Kullanıcı: @{username}")
                print(f"🆔 Chat ID: {chat_id}")
                print(f"\n💡 Bu ID'yi config/.env dosyasındaki TELEGRAM_CHAT_ID kısmına yapıştırın.")
                break
        except Exception as e:
            pass
        
        time.sleep(2)

if __name__ == "__main__":
    get_chat_id()
