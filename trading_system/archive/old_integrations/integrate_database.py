#!/usr/bin/env python3
"""
Add database logging calls to trading_cycle method
"""

import re

with open('main_full.py', 'r') as f:
    content = f.read()

# 1. Add database call after signal generation
# Find "Technical: " log and add database logging

# Pattern: logger.info(f'Technical: {technical_signal}
pattern = r"(logger\.info\(f'Technical: \{technical_signal\}.*?\n)"
match = re.search(pattern, content)
if match:
    insert_point = match.end()
    code = '''        
        # Log technical signal to database
        if self.database:
            try:
                self.database.add_signal(
                    symbol=self.symbol,
                    signal_type='TECHNICAL',
                    confidence=technical_confidence,
                    price=self.current_price,
                    technical_signal=str(technical_signal),
                    sentiment_score=0.0,
                    reasoning=f'RSI: {rsi:.1f}, MACD: {macd_signal}'
                )
            except Exception as e:
                logger.error(f"Error logging technical signal: {e}")
'''
    content = content[:insert_point] + code + content[insert_point:]
    print("✅ Added database logging for technical signals")

# 2. Add database logging after fused signal
pattern = r"(logger\.info\(f'Fused: \{fused_action\}.*?\n)"
match = re.search(pattern, content)
if match:
    insert_point = match.end()
    code = '''        
        # Log fused signal to database
        if self.database:
            try:
                self.database.add_signal(
                    symbol=self.symbol,
                    signal_type='FUSED',
                    confidence=fused_confidence,
                    price=self.current_price,
                    technical_signal=str(fused_action),
                    sentiment_score=news_sentiment,
                    reasoning=reasoning
                )
            except Exception as e:
                logger.error(f"Error logging fused signal: {e}")
'''
    content = content[:insert_point] + code + content[insert_point:]
    print("✅ Added database logging for fused signals")

# 3. Add database logging for trades when they execute
# Find "order = self.virtual_exchange.create_order" and add database logging
pattern = r"(order = self\.virtual_exchange\.create_order\([^)]+\))"
matches = list(re.finditer(pattern, content))
if matches:
    # Add after first match (OPEN_LONG case)
    for i, match in enumerate(matches[:2]):  # Do first 2 (OPEN_LONG and OPEN_SHORT)
        insert_point = match.end()
        trade_code = f'''
            
            # Log trade to database (match {i})
            if self.database and order:
                try:
                    self.database.add_trade(
                        symbol=self.symbol,
                        side='LONG' if action == 'OPEN_LONG' else 'SHORT',
                        quantity=quantity,
                        entry_price=self.current_price,
                        order_id=str(order.get('order_id', '')),
                        stop_loss=stop_loss,
                        take_profit=take_profit,
                        risk_percent=risk_pct,
                        reasoning=reasoning
                    )
                except Exception as e:
                    logger.error(f"Error logging trade: {{e}}")
'''
        # We'll add this later since we need to do it properly
    print("ℹ️  Trade database logging requires manual adjustment")

# Save the file
with open('main_full.py', 'w') as f:
    f.write(content)

print("\n✅ Database integration code added to main_full.py")
print("\nNote: Trade execution logging requires manual code review")
print("Check trading_cycle() method for OPEN_LONG and OPEN_SHORT blocks")
