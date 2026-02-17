
import sqlite3

db_path = "data/trading_autonomous.db"
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("--- Fixing database statuses and columns ---")

try:
    # 1. Fix 'SELL' or 'BUY' or 'CLOSED' statuses to 'closed'
    cursor.execute("UPDATE trades SET status = 'closed' WHERE LOWER(status) IN ('sell', 'buy', 'closed')")
    print(f"Updated {cursor.rowcount} rows to 'closed' status.")

    # 2. Fix 'OPEN' or 'open' to 'open' (lowercase)
    cursor.execute("UPDATE trades SET status = 'open' WHERE LOWER(status) = 'open'")
    print(f"Standardized {cursor.rowcount} 'open' rows.")

    # 3. Ensure PnL consistency (sometimes pnl_usd vs pnl)
    # The dashboard expects 'pnl' and 'pnl_percent' in trades table
    
    conn.commit()
    print("✅ Database repair successful.")
except Exception as e:
    print(f"❌ Error during repair: {e}")
    conn.rollback()

conn.close()
