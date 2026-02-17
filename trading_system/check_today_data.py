"""
Check today's data in trading database
"""

import sqlite3
from datetime import datetime

conn = sqlite3.connect('data/trading.db')
cursor = conn.cursor()

print("="*80)
print("DATABASE CHECK - Today's Data")
print("="*80)

# Check tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [row[0] for row in cursor.fetchall()]
print(f"\nTables: {tables}")

# Today's date
today = datetime.now().strftime('%Y-%m-%d')
print(f"\nToday's date: {today}")

# Check trades
cursor.execute(f"SELECT COUNT(*) FROM trades WHERE created_at LIKE '{today}%'")
trade_count = cursor.fetchone()[0]
print(f"\nTrades today: {trade_count}")

if trade_count > 0:
    cursor.execute(f"SELECT * FROM trades WHERE created_at LIKE '{today}%' ORDER BY created_at DESC LIMIT 5")
    print("\nRecent trades today:")
    for row in cursor.fetchall():
        print(row)

# Check system events
cursor.execute(f"SELECT COUNT(*) FROM system_events WHERE timestamp LIKE '{today}%'")
event_count = cursor.fetchone()[0]
print(f"\nSystem events today: {event_count}")

if event_count > 0:
    cursor.execute(f"SELECT * FROM system_events WHERE timestamp LIKE '{today}%' ORDER BY timestamp DESC LIMIT 5")
    print("\nRecent system events today:")
    for row in cursor.fetchall():
        print(row)

# Check active positions
cursor.execute("SELECT COUNT(*) FROM active_positions")
pos_count = cursor.fetchone()[0]
print(f"\nActive positions: {pos_count}")

# Get latest data
cursor.execute("SELECT * FROM trades ORDER BY created_at DESC LIMIT 1")
latest_trade = cursor.fetchone()
print(f"\nLatest trade: {latest_trade}")

cursor.execute("SELECT * FROM system_events ORDER BY timestamp DESC LIMIT 1")
latest_event = cursor.fetchone()
print(f"\nLatest system event: {latest_event}")

conn.close()
print("\n" + "="*80)
