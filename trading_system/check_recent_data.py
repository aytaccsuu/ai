
import sqlite3
import json

db_path = "data/trading_autonomous.db"
conn = sqlite3.connect(db_path)
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

print("--- DB SEARCH FEB 9-11 ---")

# 1. Search for items without exit price created after Feb 9
cursor.execute("""
    SELECT symbol, status, created_at, entry_price 
    FROM trades 
    WHERE (exit_price IS NULL OR exit_price = 0) 
      AND created_at >= '2026-02-09'
    ORDER BY created_at DESC
""")
rows = [dict(r) for r in cursor.fetchall()]

print(f"Found {len(rows)} potential open positions from Feb 9 onwards:")
print(json.dumps(rows, indent=2))

# 2. Check total closed trades for Feb 9 and 10
cursor.execute("""
    SELECT COUNT(*), SUM(pnl) 
    FROM trades 
    WHERE created_at >= '2026-02-09' AND created_at < '2026-02-11'
      AND status = 'closed'
""")
stats = cursor.fetchone()
print(f"Feb 9-10 Closed Stats: Count={stats[0]}, Pnl={stats[1]}")

conn.close()
