
import sqlite3

db_path = "data/trading_autonomous.db"
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("--- FINAL SYSTEM RECOVERY & STATUS ALIGNMENT ---")

try:
    # 1. Standardize closed trades
    cursor.execute("""
        UPDATE trades 
        SET status = 'closed' 
        WHERE (exit_price IS NOT NULL AND exit_price > 0) 
           OR (pnl IS NOT NULL AND pnl != 0)
    """)
    print(f"Standardized {cursor.rowcount} closed trades.")

    # 2. Critical: Fix missing open positions
    # If it has NO exit price and NO pnl, it MUST be open
    cursor.execute("""
        UPDATE trades 
        SET status = 'open' 
        WHERE (exit_price IS NULL OR exit_price = 0) 
          AND (pnl IS NULL OR pnl = 0)
          AND LOWER(status) != 'open'
    """)
    print(f"Recovered {cursor.rowcount} potential open positions.")

    # 3. Clean up any weird character issues in status
    cursor.execute("UPDATE trades SET status = 'open' WHERE LOWER(status) = 'open'")
    cursor.execute("UPDATE trades SET status = 'closed' WHERE LOWER(status) = 'closed'")
    
    conn.commit()
    print("✅ Database Recovery successful.")
except Exception as e:
    print(f"❌ Recovery Error: {e}")
    conn.rollback()

conn.close()
