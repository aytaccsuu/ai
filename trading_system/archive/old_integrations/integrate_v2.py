#!/usr/bin/env python3
"""
Better integration script for Telegram and Database
"""
import re
import os

def integrate_telegram_database():
    # Read the file
    with open('main_full.py', 'r') as f:
        lines = f.readlines()
    
    # Find class TradingSystem line
    class_line = None
    init_line = None
    virtual_exchange_line = None
    
    for i, line in enumerate(lines):
        if 'class TradingSystem:' in line:
            class_line = i
        if init_line is None and class_line is not None and 'def __init__' in line:
            init_line = i
        if 'self.virtual_exchange = VirtualExchange' in line:
            virtual_exchange_line = i
    
    if not all([class_line, init_line, virtual_exchange_line]):
        print(f"❌ Could not find key locations: class={class_line}, init={init_line}, virt_ex={virtual_exchange_line}")
        return False
    
    print(f"✅ Found class at line {class_line}, __init__ at {init_line}, virtual_exchange at {virtual_exchange_line}")
    
    # Insert initialization after virtual_exchange
    init_code = '''        
        # Initialize Telegram alert system
        telegram_token = os.getenv('TELEGRAM_BOT_TOKEN')
        telegram_chat_id = os.getenv('TELEGRAM_CHAT_ID')
        if telegram_token and telegram_chat_id:
            self.alert_manager = AlertManager(telegram_token, telegram_chat_id)
            logger.info(f"✅ Telegram alert system initialized for chat {telegram_chat_id}")
        else:
            self.alert_manager = None
            logger.warning("⚠️  Telegram bot token/chat ID not found in .env - alerts disabled")
        
        # Initialize database layer
        os.makedirs('data', exist_ok=True)
        self.database = TradeDatabase('data/trading.db')
        logger.info(f"✅ Database initialized at data/trading.db")
'''
    
    # Find the line after virtual_exchange
    next_line = virtual_exchange_line + 1
    while next_line < len(lines) and lines[next_line].strip() == '':
        next_line += 1
    
    lines.insert(next_line, init_code + '\n')
    print(f"✅ Added initialization code at line {next_line}")
    
    # Now save
    with open('main_full.py', 'w') as f:
        f.writelines(lines)
    
    return True

# Run it
if integrate_telegram_database():
    print("\n✅ SUCCESS: Telegram and Database initialization added to main_full.py")
else:
    print("\n❌ FAILED: Could not integrate properly")
