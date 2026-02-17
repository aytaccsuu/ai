
import sqlite3
import os

db_path = "data/trading_autonomous.db"
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("--- Migrating history from 'trade_history' to 'trades' ---")

try:
    # 1. Get data from trade_history
    cursor.execute("""
        SELECT symbol, action as side, entry_price, exit_price, quantity, 
               leverage, stop_loss, take_profit, profit_usd as pnl, 
               profit_pct as pnl_percent, exit_reason, ai_confidence, 
               ai_reasoning, timestamp, position_size_usd as size_usd
        FROM trade_history
    """)
    rows = cursor.fetchall()
    print(f"Found {len(rows)} records in trade_history.")

    # 2. Insert into trades
    for r in rows:
        # Check if already exists (optional but safe)
        cursor.execute("""
            INSERT INTO trades (
                symbol, side, entry_price, exit_price, quantity, 
                leverage, stop_loss, take_profit, pnl, pnl_percent, 
                status, exit_reason, ai_confidence, ai_reasoning, 
                created_at, size_usd
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            r[0], r[1], r[2], r[3], r[4], 
            r[5], r[6], r[7], r[8], r[9],
            'closed', r[10], r[11], r[12],
            r[13], r[14]
        ))

    conn.commit()
    print("✅ Migration successful.")
except Exception as e:
    print(f"❌ Migration Error: {e}")
    conn.rollback()

conn.close()
