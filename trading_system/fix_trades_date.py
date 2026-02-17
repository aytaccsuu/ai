import sqlite3
from datetime import datetime

try:
    conn = sqlite3.connect('data/trading_autonomous.db')
    cursor = conn.cursor()
    
    # Check how many need update
    cursor.execute("SELECT COUNT(*) FROM trades WHERE (status='closed' OR status='CLOSED') AND closed_at IS NULL")
    count = cursor.fetchone()[0]
    print(f"Found {count} trades with missing closed_at timestamp.")
    
    if count > 0:
        # Update closed_at with created_at for these old trades
        # (It's an approximation, but better than NULL)
        cursor.execute("""
            UPDATE trades 
            SET closed_at = created_at 
            WHERE (status='closed' OR status='CLOSED') AND closed_at IS NULL
        """)
        conn.commit()
        print(f"Successfully updated {cursor.rowcount} trades.")
    else:
        print("No updates needed.")

    conn.close()
except Exception as e:
    print(f"Error: {e}")
