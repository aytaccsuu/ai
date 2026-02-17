
import sqlite3
import json
import os

dbs = ['data/trading_autonomous.db', 'data/trading_history.db', 'data/trading.db']

for db_path in dbs:
    if not os.path.exists(db_path):
        continue
    
    print(f"\n--- Checking {db_path} ---")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    try:
        # Check tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [r[0] for r in cursor.fetchall()]
        print(f"Tables: {tables}")
        
        for table in tables:
            # Check for potential open positions (missing exit_price)
            # First check if column exists
            cursor.execute(f"PRAGMA table_info({table})")
            cols = [c[1] for c in cursor.fetchall()]
            
            if 'exit_price' in cols or 'status' in cols:
                query = f"SELECT * FROM {table} WHERE 1=1 "
                if 'exit_price' in cols: query += " AND (exit_price IS NULL OR exit_price = 0)"
                if 'status' in cols: query += " AND LOWER(status) = 'open'"
                
                cursor.execute(query)
                rows = [dict(r) for r in cursor.fetchall()]
                if rows:
                    print(f"Found {len(rows)} potential open rows in {table}:")
                    for r in rows:
                        print(f"  - {r.get('symbol')} ({r.get('created_at', 'no date')})")
                else:
                    print(f"No open rows in {table}.")
            else:
                print(f"Skipping table {table} (no exit_price/status col)")
                
    except Exception as e:
        print(f"Error checking {db_path}: {e}")
    finally:
        conn.close()
