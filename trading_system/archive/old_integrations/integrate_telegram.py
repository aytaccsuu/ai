#!/usr/bin/env python3
"""
Integrate Telegram alerts and Database into main_full.py
"""

import re

# Read original file
with open('main_full.py', 'r') as f:
    content = f.read()

# Step 1: Add imports after logger definition
import_marker = 'logger = logging.getLogger(__name__)'
if import_marker in content:
    insert_point = content.find(import_marker) + len(import_marker)
    new_imports = '''

# Import Telegram alert system
from monitoring.alert_system import AlertManager

# Import database layer
from data_layer.database import TradeDatabase
'''
    content = content[:insert_point] + new_imports + content[insert_point:]
    print("✅ Added alert system and database imports")

# Step 2: Find __init__ method and add initialization
class_pattern = r'(class TradingSystem:.*?def __init__\(self[^)]*\):)'
match = re.search(class_pattern, content, re.DOTALL)
if match:
    # Find the end of __init__ (look for next method definition or end of __init__)
    init_start = match.end()
    # Find the first logging.info after super().__init__() or similar
    remaining = content[init_start:]
    
    # Look for "self.virtual_exchange = VirtualExchange"
    ve_match = re.search(r'self\.virtual_exchange = VirtualExchange\([^)]*\)', remaining)
    if ve_match:
        insert_point = init_start + ve_match.end()
        
        # Add initialization code
        init_code = '''
        
        # Initialize Telegram alert system
        telegram_token = os.getenv('TELEGRAM_BOT_TOKEN')
        telegram_chat_id = os.getenv('TELEGRAM_CHAT_ID')
        if telegram_token and telegram_chat_id:
            self.alert_manager = AlertManager(telegram_token, telegram_chat_id)
            logger.info(f"✅ Telegram alert system initialized")
        else:
            self.alert_manager = None
            logger.warning("⚠️  Telegram bot token/chat ID not found in .env")
        
        # Initialize database layer
        os.makedirs('data', exist_ok=True)
        self.database = TradeDatabase('data/trading.db')
        logger.info(f"✅ Database initialized at data/trading.db")
'''
        content = content[:insert_point] + init_code + content[insert_point:]
        print("✅ Added initialization in __init__ method")

# Step 3: Add alert calls in trading_cycle method after signal generation
# Find "Technical: " log line and add alert after it
technical_pattern = r"(logger\.info\(f'Technical: {technical_signal}.*?\n)"
match = re.search(technical_pattern, content)
if match:
    insert_point = match.end()
    alert_code = '''        # Send signal alert to Telegram
        if self.alert_manager:
            asyncio.create_task(self.alert_manager.send_signal_alert(
                symbol=self.symbol,
                signal_type="TECHNICAL",
                signal_value=technical_signal,
                confidence=technical_confidence,
                price=self.current_price,
                reasoning=f"RSI: {rsi:.1f}, MACD: {macd_signal}, BB trend"
            ))
'''
    content = content[:insert_point] + alert_code + content[insert_point:]
    print("✅ Added Telegram alert call after signal generation")

# Step 4: Add database logging for signals
signal_save_code = '''        
        # Log signal to database
        if self.database:
            try:
                self.database.add_signal(
                    symbol=self.symbol,
                    signal_type=fused_action,
                    confidence=fused_confidence,
                    price=self.current_price,
                    technical_signal=technical_signal,
                    sentiment_score=news_sentiment,
                    reasoning=reasoning
                )
            except Exception as e:
                logger.error(f"Error logging signal to database: {e}")
'''

# Find where we should add this - after the fused signal is determined
fused_pattern = r"(logger\.info\(f'Fused: \{fused_action\}.*?\n)"
match = re.search(fused_pattern, content)
if match:
    insert_point = match.end()
    content = content[:insert_point] + signal_save_code + content[insert_point:]
    print("✅ Added database logging for signals")

# Step 5: Add database logging for trades
# Find where trades are executed and add logging
trade_execute_pattern = r"(order = self\.virtual_exchange\.create_order\([^)]*\))"
matches = list(re.finditer(trade_execute_pattern, content))
if matches:
    # Add after the first match (OPEN_LONG)
    match = matches[0]
    insert_point = match.end()
    
    trade_log_code = '''
            
            # Log trade to database
            if self.database and order:
                try:
                    self.database.add_trade(
                        symbol=self.symbol,
                        side='LONG' if action == 'OPEN_LONG' else 'SHORT',
                        quantity=quantity,
                        entry_price=self.current_price,
                        order_id=order.get('order_id', str(uuid.uuid4())),
                        stop_loss=stop_loss,
                        take_profit=take_profit,
                        risk_percent=risk_pct,
                        reasoning=reasoning
                    )
                    
                    # Send trade alert
                    if self.alert_manager:
                        asyncio.create_task(self.alert_manager.send_trade_alert(
                            symbol=self.symbol,
                            side='LONG' if action == 'OPEN_LONG' else 'SHORT',
                            quantity=quantity,
                            entry_price=self.current_price,
                            order_id=order.get('order_id', str(uuid.uuid4())),
                            stop_loss=stop_loss,
                            take_profit=take_profit,
                            risk_percent=risk_pct
                        ))
                except Exception as e:
                    logger.error(f"Error logging trade: {e}")
'''
    content = content[:insert_point] + trade_log_code + content[insert_point:]
    print("✅ Added database logging and alerts for trades")

# Step 6: Add import for uuid at the top
if 'import uuid' not in content:
    # Find the imports section
    import_section_end = content.find('from paper_trading.virtual_exchange import')
    if import_section_end > 0:
        # Find the end of the line
        line_end = content.find('\n', import_section_end)
        content = content[:line_end+1] + 'import uuid\n' + content[line_end+1:]
        print("✅ Added uuid import")

# Write back
with open('main_full.py', 'w') as f:
    f.write(content)

print("\n✅ SUCCESS: main_full.py has been updated with Telegram and Database integration!")
print("\n📋 Next steps:")
print("1. Update config/.env with TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID")
print("2. Run the trading system: python run_with_dashboard.py")
print("3. Check logs/full_system.log for Telegram connection status")
