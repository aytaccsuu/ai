#!/usr/bin/env python3
"""
Properly integrate Telegram alerts and Database into main_full.py
"""

with open('main_full.py', 'r') as f:
    content = f.read()

# Find VirtualExchange initialization
ve_pattern = 'self.virtual_exchange = VirtualExchange('
ve_idx = content.find(ve_pattern)

if ve_idx > 0:
    # Find end of this statement (find the matching closing paren)
    idx = ve_idx + len(ve_pattern)
    paren_count = 1
    while idx < len(content) and paren_count > 0:
        if content[idx] == '(':
            paren_count += 1
        elif content[idx] == ')':
            paren_count -= 1
        idx += 1
    
    # Find the next newline
    next_newline = content.find('\n', idx)
    
    # Insert initialization code
    init_code = '''
        
        # Initialize Telegram alert system
        try:
            telegram_token = os.getenv('TELEGRAM_BOT_TOKEN')
            telegram_chat_id = os.getenv('TELEGRAM_CHAT_ID')
            if telegram_token and telegram_chat_id:
                self.alert_manager = AlertManager(telegram_token, telegram_chat_id)
                logger.info("Telegram alert system initialized")
            else:
                self.alert_manager = None
                logger.info("Telegram disabled - no bot token configured")
        except Exception as e:
            logger.error(f"Failed to initialize Telegram: {e}")
            self.alert_manager = None
        
        # Initialize database layer
        try:
            os.makedirs('data', exist_ok=True)
            self.database = TradeDatabase('data/trading.db')
            logger.info("Database initialized at data/trading.db")
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            self.database = None
'''
    
    content = content[:next_newline] + init_code + content[next_newline:]
    
    with open('main_full.py', 'w') as f:
        f.write(content)
    
    print("✅ Successfully added Telegram and Database initialization to main_full.py")
else:
    print("❌ Could not find VirtualExchange initialization")
