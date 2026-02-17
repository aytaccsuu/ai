import sqlite3
import os

dbs = ['data/trading_autonomous.db', 'trading_autonomous.db']

for db in dbs:
    print(f"--- Checking {db} ---")
    if not os.path.exists(db):
        print("Does not exist")
        continue
    try:
        conn = sqlite3.connect(db)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [r[0] for r in cursor.fetchall()]
        print(f"Tables: {tables}")
        
        if 'economic_events' in tables:
            cursor.execute("SELECT COUNT(*) FROM economic_events")
            print(f"Economic Events count: {cursor.fetchone()[0]}")
            
        if 'news_data' in tables:
            cursor.execute("SELECT COUNT(*) FROM news_data")
            print(f"News Items count: {cursor.fetchone()[0]}")
            
        conn.close()
    except Exception as e:
        print(f"Error checking {db}: {e}")
