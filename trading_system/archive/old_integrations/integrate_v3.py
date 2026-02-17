#!/usr/bin/env python3
"""
Integration script for Telegram and Database
"""

with open('main_full.py', 'r') as f:
    content = f.read()

# Step 1: Check and add imports if missing
if 'from monitoring.alert_system import AlertManager' not in content:
    # Find where to add (after other imports)
    import_insert = content.find('from paper_trading.virtual_exchange import')
    if import_insert > 0:
        line_end = content.find('\n', import_insert)
        new_imports = '\nfrom monitoring.alert_system import AlertManager\nfrom data_layer.database import TradeDatabase'
        content = content[:line_end] + new_imports + content[line_end:]
        print("✅ Added alert_system and database imports")

# Step 2: Find __init__ and add initialization
# Look for "self.virtual_exchange = VirtualExchange"
if 'self.alert_manager' not in content:
    # Find where virtual_exchange is created
    ve_search = 'self.virtual_exchange = VirtualExchange('
    ve_idx = content.find(ve_search)
    if ve_idx > 0:
        # Find the end of this statement
        bracket_count = 0
        idx = ve_idx + len(ve_search)
        while idx < len(content) and (bracket_count > 0 or content[idx] != '\n'):
            if content[idx] == '(':
                bracket_count += 1
            elif content[idx] == ')':
                bracket_count -= 1
            idx += 1
        
        # Find next newline
        insert_point = content.find('\n', idx)
        
        init_code = '''
        
        # Initialize Telegram alert system
        telegram_token = os.getenv('TELEGRAM_BOT_TOKEN')
        telegram_chat_id = os.getenv('TELEGRAM_CHAT_ID')
        if telegram_token and telegram_chat_id:
            self.alert_manager = AlertManager(telegram_token, telegram_chat_id)
            logger.info(f"✅ Telegram alert system ready for {telegram_chat_id}")
        else:
            self.alert_manager = None
            logger.warning("⚠️  Telegram disabled - no bot token in .env")
        
        # Initialize database
        os.makedirs('data', exist_ok=True)
        self.database = TradeDatabase('data/trading.db')
        logger.info("✅ Database initialized at data/trading.db")
'''
        content = content[:insert_point] + init_code + content[insert_point:]
        print("✅ Added Telegram and Database initialization")

# Step 3: Save the modified content
with open('main_full.py', 'w') as f:
    f.write(content)

print("✅ main_full.py successfully updated with Telegram and Database integration!")
