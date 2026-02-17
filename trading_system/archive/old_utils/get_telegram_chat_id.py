#!/usr/bin/env python3
"""
Telegram Chat ID Bulma Scripti
"""

import os
import sys
import requests

# .env dosyasından token'ı oku
env_path = 'config/.env'
token = None

with open(env_path, 'r', encoding='utf-8') as f:
    for line in f:
        if line.startswith('TELEGRAM_BOT_TOKEN='):
            token = line.split('=')[1].strip()
            break

if not token:
    print("❌ TELEGRAM_BOT_TOKEN bulunamadı!")
    sys.exit(1)

print(f"✅ Token bulundu: {token[:20]}...")

# Bot bilgilerini al
url = f"https://api.telegram.org/bot{token}/getMe"
response = requests.get(url)
bot_info = response.json()

if bot_info.get('ok'):
    print(f"\n✅ Bot Bilgileri:")
    print(f"   Bot Adı: {bot_info['result']['first_name']}")
    print(f"   Username: @{bot_info['result']['username']}")
    print(f"   Bot ID: {bot_info['result']['id']}")
else:
    print(f"❌ Bot bilgileri alınamadı: {bot_info}")
    sys.exit(1)

# Son mesajları al
print(f"\n📨 Son mesajları kontrol ediliyor...")
url = f"https://api.telegram.org/bot{token}/getUpdates"
response = requests.get(url)
updates = response.json()

if updates.get('ok') and updates.get('result'):
    print(f"\n✅ {len(updates['result'])} mesaj bulundu!")
    
    # Chat ID'leri topla
    chat_ids = set()
    for update in updates['result']:
        if 'message' in update:
            chat_id = update['message']['chat']['id']
            chat_type = update['message']['chat']['type']
            chat_ids.add(chat_id)
            
            if chat_type == 'private':
                first_name = update['message']['chat'].get('first_name', 'N/A')
                username = update['message']['chat'].get('username', 'N/A')
                print(f"\n   💬 Özel Sohbet:")
                print(f"      Chat ID: {chat_id}")
                print(f"      İsim: {first_name}")
                print(f"      Username: @{username}")
    
    if chat_ids:
        print(f"\n\n🎯 BULUNDU! Chat ID'niz:")
        for chat_id in chat_ids:
            print(f"   {chat_id}")
        
        print(f"\n\n📝 Şimdi config/.env dosyasını güncelleyin:")
        print(f"   TELEGRAM_CHAT_ID={list(chat_ids)[0]}")
    else:
        print(f"\n⚠️ Chat ID bulunamadı!")
        print(f"\n📱 Yapmanız gerekenler:")
        print(f"   1. Telegram'da @{bot_info['result']['username']} botunu bulun")
        print(f"   2. Bota /start yazın")
        print(f"   3. Bu scripti tekrar çalıştırın")
else:
    print(f"\n⚠️ Henüz mesaj yok!")
    print(f"\n📱 Yapmanız gerekenler:")
    print(f"   1. Telegram'da @{bot_info['result']['username']} botunu bulun")
    print(f"   2. Bota /start yazın")
    print(f"   3. Bu scripti tekrar çalıştırın")
