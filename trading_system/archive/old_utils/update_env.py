#!/usr/bin/env python3
"""
Update .env file with Telegram bot token
"""

# Read the current .env file
with open('config/.env', 'r') as f:
    content = f.read()

# Find the telegram section and uncomment it
old_telegram = """# === NOTIFICATION SERVICES (Optional) ===
# Telegram Bot
# TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
# TELEGRAM_CHAT_ID=your_telegram_chat_id_here"""

new_telegram = """# === NOTIFICATION SERVICES (Optional) ===
# Telegram Bot
TELEGRAM_BOT_TOKEN=8323142440:AAH8Kwr_py6WhHXPkhjhkNv-QjiAGJcpx0k
TELEGRAM_CHAT_ID=YOUR_CHAT_ID_HERE"""

content = content.replace(old_telegram, new_telegram)

# Write back
with open('config/.env', 'w') as f:
    f.write(content)

print("✅ Updated .env with Telegram bot token")
print("\n⚠️  IMPORTANT: Set your Telegram Chat ID!")
print("\nTo find your chat ID:")
print("1. Start a chat with your bot on Telegram")
print("2. Send a message to the bot")
print("3. Visit: https://api.telegram.org/bot8323142440:AAH8Kwr_py6WhHXPkhjhkNv-QjiAGJcpx0k/getUpdates")
print("4. Find 'chat'->{'id': YOUR_CHAT_ID}")
print("5. Replace YOUR_CHAT_ID_HERE with your actual chat ID in config/.env")
