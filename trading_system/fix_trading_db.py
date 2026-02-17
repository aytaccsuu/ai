import sqlite3

db_path = 'data/trading.db'

try:
    print(f"Connecting to {db_path}...")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Check counts
    cursor.execute("SELECT COUNT(*) FROM trades WHERE status='closed' OR status='CLOSED'")
    total = cursor.fetchone()[0]
    print(f"Total Closed Trades: {total}")
    
    cursor.execute("SELECT COUNT(*) FROM trades WHERE (status='closed' OR status='CLOSED') AND closed_at IS NULL")
    missing = cursor.fetchone()[0]
    print(f"Trades missing closed_at: {missing}")
    
    if missing > 0:
        print("Updating missing closed_at timestamps...")
        cursor.execute("""
            UPDATE trades 
            SET closed_at = created_at 
            WHERE (status='closed' OR status='CLOSED') AND closed_at IS NULL
        """)
        conn.commit()
        print(f"Updated {cursor.rowcount} rows.")
    else:
        print("No updates needed.")
        
    conn.close()

except Exception as e:
    print(f"Error: {e}")
