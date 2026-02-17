#!/usr/bin/env python3
"""
Fix indentation in main_full.py
"""

with open('main_full.py', 'r') as f:
    lines = f.readlines()

# Find problematic indentation
# The issue is likely from the integration code

# Find the block with 'Initialize Telegram'
start_idx = None
for i, line in enumerate(lines):
    if 'Initialize Telegram' in line:
        start_idx = i
        break

if start_idx:
    # Look at indentation around this area
    # Find the correct indentation (should match other class method content - 8 spaces)
    # Fix all lines from start_idx onwards that are part of this block
    
    # Replace the wrong indentation
    # First, remove the entire problematic block
    end_idx = None
    for i in range(start_idx, len(lines)):
        if lines[i].strip() and not lines[i].startswith('        ') and lines[i][0] not in [' ', '\t']:
            end_idx = i
            break
    
    if not end_idx:
        end_idx = len(lines)
    
    # Remove these lines
    del lines[start_idx:end_idx]
    
    # Now add proper code back
    proper_code = '''        # Initialize Telegram alert system
        try:
            telegram_token = os.getenv('TELEGRAM_BOT_TOKEN')
            telegram_chat_id = os.getenv('TELEGRAM_CHAT_ID')
            if telegram_token and telegram_chat_id:
                self.alert_manager = AlertManager(telegram_token, telegram_chat_id)
                logger.info('Telegram alert system ready')
            else:
                self.alert_manager = None
                logger.info('Telegram disabled - no bot token in .env')
        except Exception as e:
            logger.error(f'Failed to init Telegram: {e}')
            self.alert_manager = None
        
        # Initialize database
        try:
            os.makedirs('data', exist_ok=True)
            self.database = TradeDatabase('data/trading.db')
            logger.info('Database initialized at data/trading.db')
        except Exception as e:
            logger.error(f'Failed to init database: {e}')
            self.database = None

'''
    
    lines.insert(start_idx, proper_code)
    
    # Write back
    with open('main_full.py', 'w') as f:
        f.writelines(lines)
    
    print('✅ Fixed indentation in main_full.py')
else:
    print('❌ Could not find integration block')
