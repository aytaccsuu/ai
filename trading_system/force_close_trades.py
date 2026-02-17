
import sqlite3
import datetime
import os

db_path = 'data/trading_autonomous.db'

if not os.path.exists(db_path):
    print(f"Database not found at {db_path}")
    exit(1)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

try:
    # Check trades table
    cursor.execute("SELECT count(*) FROM trades WHERE UPPER(status)='OPEN'")
    count = cursor.fetchone()[0]
    print(f"Found {count} open trades in 'trades' table.")

    if count > 0:
        now = datetime.datetime.now().isoformat()
        cursor.execute("""
            UPDATE trades 
            SET status='CLOSED', 
                exit_price=entry_price, 
                pnl=0, 
                pnl_percent=0,
                ai_reason='User Manual Force Close', 
                timestamp=? 
            WHERE UPPER(status)='OPEN'
        """, (now,))
        conn.commit()
        print(f"Successfully closed {count} trades.")
    else:
        print("No open trades found in 'trades' table.")

    # Also check active_positions table if it exists, just in case
    try:
        cursor.execute("SELECT count(*) FROM active_positions")
        ap_count = cursor.fetchone()[0]
        if ap_count > 0:
            print(f"Found {ap_count} rows in 'active_positions'. Clearing...")
            cursor.execute("DELETE FROM active_positions")
            conn.commit()
            print("Cleared 'active_positions' table.")
    except sqlite3.OperationalError:
        print("'active_positions' table does not exist.")

except Exception as e:
    print(f"Error: {e}")
finally:
    conn.close()
