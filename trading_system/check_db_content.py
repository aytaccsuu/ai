
import sqlite3
import os

db_path = "data/trading_autonomous.db"
if not os.path.exists(db_path):
    print(f"❌ DB not found at {db_path}")
    exit()

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("--- DB Status Check ---")

# Check Open Positions
cursor.execute("SELECT COUNT(*) FROM trades WHERE status='OPEN'")
open_count = cursor.fetchone()[0]
print(f"Open Positions in DB: {open_count}")

if open_count > 0:
    cursor.execute("SELECT symbol, side, entry_price, quantity, created_at FROM trades WHERE status='OPEN'")
    rows = cursor.fetchall()
    for r in rows:
        print(f"  - {r}")

# Check Closed Trades
cursor.execute("SELECT COUNT(*) FROM trades WHERE status='CLOSED'")
closed_count = cursor.fetchone()[0]
print(f"Closed Trades in DB: {closed_count}")

# Check Columns
cursor.execute("PRAGMA table_info(trades)")
print(f"Columns: {[c[1] for c in cursor.fetchall()]}")

conn.close()
