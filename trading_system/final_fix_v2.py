
import sqlite3

db_path = "data/trading_autonomous.db"
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("--- FINAL RECOVERY V2 ---")

try:
    # 1. Update status to 'open' for anything without exit data
    cursor.execute("""
        UPDATE trades 
        SET status = 'open' 
        WHERE (exit_price IS NULL OR exit_price = 0) 
          AND (pnl IS NULL OR pnl = 0)
          AND LOWER(status) != 'open'
    """)
    print(f"Recovered {cursor.rowcount} open positions.")

    # 2. Ensure closed trades are indeed closed
    cursor.execute("""
        UPDATE trades 
        SET status = 'closed' 
        WHERE (exit_price > 0) 
          AND LOWER(status) != 'closed'
    """)
    print(f"Standardized {cursor.rowcount} closed trades.")

    conn.commit()
except Exception as e:
    print(f"Error: {e}")
    conn.rollback()
finally:
    conn.close()
