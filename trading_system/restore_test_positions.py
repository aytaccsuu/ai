
import sqlite3
import os

db_path = 'data/trading_autonomous.db'
if not os.path.exists(db_path):
    print(f"Error: {db_path} not found")
    exit(1)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Get the most recent closed trades
cursor.execute("SELECT id, symbol, closed_at FROM trades WHERE status='closed' ORDER BY closed_at DESC LIMIT 5")
recent = cursor.fetchall()

if not recent:
    print("No closed trades found.")
    conn.close()
    exit(0)

print("Recent closed trades:")
for r in recent:
    print(f"ID: {r[0]}, Symbol: {r[1]}, Closed At: {r[2]}")

# Re-open the top 2
ids_to_open = [r[0] for r in recent[:2]]
cursor.execute(f"UPDATE trades SET status='open' WHERE id IN ({','.join(map(str, ids_to_open))})")
conn.commit()

print(f"\nSuccessfully re-opened {cursor.rowcount} trades.")
conn.close()
