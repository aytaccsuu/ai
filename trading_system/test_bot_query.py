
import sqlite3
import os

db_path = "data/trading_autonomous.db"
conn = sqlite3.connect(db_path)
conn.row_factory = sqlite3.Row  # Exact same as bot
cursor = conn.cursor()

print("--- Bot Simulation Check ---")

query = "SELECT symbol, side, entry_price, exit_price, pnl_percent, pnl, created_at, exit_reason, ai_confidence, ai_reasoning, loss_analysis FROM trades WHERE LOWER(status)='closed' ORDER BY created_at DESC LIMIT 50"
cursor.execute(query)
trades = cursor.fetchall()

print(f"Rows found: {len(trades)}")
if len(trades) > 0:
    for t in trades:
        print(f"  - {t['symbol']} | {t['side']} | PnL: {t['pnl']} | Status: {t.get('status', 'N/A')}")
        # Note: 'status' is not in the SELECT list, so t.get('status') will be N/A
else:
    # Check if they exist without LOWER(status)
    cursor.execute("SELECT COUNT(*) FROM trades WHERE status='closed'")
    print(f"Count for lowercase 'closed': {cursor.fetchone()[0]}")
    cursor.execute("SELECT COUNT(*) FROM trades WHERE status='CLOSED'")
    print(f"Count for uppercase 'CLOSED': {cursor.fetchone()[0]}")

conn.close()
