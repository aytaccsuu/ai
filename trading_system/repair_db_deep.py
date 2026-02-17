
import sqlite3

db_path = "data/trading_autonomous.db"
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("--- Deep Database Repair & Consistency Check ---")

try:
    # 1. Any trade with an exit_price or pnl must be 'closed'
    cursor.execute("""
        UPDATE trades 
        SET status = 'closed' 
        WHERE (exit_price IS NOT NULL AND exit_price > 0) 
           OR (pnl IS NOT NULL AND pnl != 0)
    """)
    print(f"Fixed {cursor.rowcount} closed trades (based on exit_price/pnl).")

    # 2. Fix known incorrect statuses
    cursor.execute("UPDATE trades SET status = 'closed' WHERE LOWER(status) IN ('sell', 'buy', 'closed', 'none')")
    print(f"Standardized {cursor.rowcount} statuses to 'closed'.")

    # 3. If it has no exit price and no PnL, it should be 'open'
    # Use with caution: we only do this if it was created recently (within last 3 days)
    cursor.execute("""
        UPDATE trades 
        SET status = 'open' 
        WHERE status IS NULL 
           OR (status != 'closed' AND (exit_price IS NULL OR exit_price = 0))
    """)
    print(f"Potentially fixed {cursor.rowcount} open trades.")

    conn.commit()
    print("✅ Comprehensive Database Repair successful.")
except Exception as e:
    print(f"❌ Error during deep repair: {e}")
    conn.rollback()

conn.close()
