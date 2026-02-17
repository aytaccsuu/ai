import sqlite3

db_path = 'data/trading.db'

try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print(f"Checkpointing {db_path}...")
    cursor.execute("PRAGMA wal_checkpoint(FULL)")
    result = cursor.fetchone()
    print(f"Checkpoint Result (0=OK): {result}")
    
    cursor.execute("SELECT COUNT(*) FROM trades WHERE status='closed' OR status='CLOSED'")
    count = cursor.fetchone()[0]
    print(f"Total Closed Trades after checkpoint: {count}")
    
    conn.close()

except Exception as e:
    print(f"Error: {e}")
