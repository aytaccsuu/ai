import sqlite3
import os

db_paths = [
    'data/trading_autonomous.db', 
    'trading_autonomous.db',
    'data/trading.db',
    'data/trading_data.db',
    'trading_system.db'
]

for db_path in db_paths:
    print(f"\nChecking DB: {db_path}")
    if not os.path.exists(db_path):
        print("  - File not found.")
        continue
        
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM trades WHERE status='closed' OR status='CLOSED'")
        total_closed = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM trades WHERE (status='closed' OR status='CLOSED') AND closed_at IS NOT NULL")
        closed_with_date = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM trades WHERE (status='closed' OR status='CLOSED') AND created_at IS NOT NULL")
        created_with_date = cursor.fetchone()[0]

        print(f"  - Total Closed Trades: {total_closed}")
        print(f"  - Trades with 'closed_at': {closed_with_date}")
        print(f"  - Trades with 'created_at': {created_with_date}")
        
        if total_closed > 0:
            print("  - Sample Trade Statuses:")
            cursor.execute("SELECT status, count(*) FROM trades GROUP BY status")
            for row in cursor.fetchall():
                 print(f"    {row[0]}: {row[1]}")

        # List the trades missing closed_at
        if total_closed > closed_with_date:
            print("  - Trades MISSING closed_at (First 5):")
            cursor.execute("SELECT symbol, created_at FROM trades WHERE (status='closed' OR status='CLOSED') AND closed_at IS NULL LIMIT 5")
            for row in cursor.fetchall():
                print(f"    - {row[0]} (Created: {row[1]})")

        conn.close()
    except Exception as e:
        print(f"  - Error: {e}")
