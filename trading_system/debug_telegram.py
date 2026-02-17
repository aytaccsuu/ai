import requests
import os
import time
from dotenv import load_dotenv

env_path = os.path.join(os.path.dirname(__file__), 'config', '.env')
load_dotenv(env_path)

token = os.getenv('TELEGRAM_BOT_TOKEN')

def debug_updates():
    if not token or "YOUR_BOT_TOKEN" in token:
        print("❌ HATA: Config yok!")
        return

    print(f"🔍 Bot Token: {token[:10]}...")
    print("📡 Telegram güncellemeleri dinleniyor (tüm mesajlar)...")
    
    url = f"https://api.telegram.org/bot{token}/getUpdates"
    last_update_id = 0
    
    while True:
        try:
            params = {"offset": last_update_id + 1, "timeout": 1}
            response = requests.get(url, params=params, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                for update in data.get("result", []):
                    last_update_id = update["update_id"]
                    print("\n📩 YENİ GÜNCELLEME ALINDI:")
                    print("-" * 50)
                    print(update)  # Raw JSON bas
                    print("-" * 50)
                    
                    # Detaylı analiz
                    if "channel_post" in update:
                         post = update["channel_post"]
                         print(f"📢 KANAL MESAJI: {post.get('text')} (ChatID: {post['chat']['id']})")
                    elif "message" in update:
                         msg = update["message"]
                         print(f"👤 DM/GRUP MESAJI: {msg.get('text')} (ChatID: {msg['chat']['id']})")
                    
        except Exception as e:
            print(f"Hata: {e}")
        
        time.sleep(1)

if __name__ == "__main__":
    debug_updates()
