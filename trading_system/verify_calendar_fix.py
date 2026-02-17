import sqlite3
import os

def check_db():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    db_path = os.path.join(base_dir, "data", "trading_autonomous.db")
    
    print(f"Checking DB: {db_path}")
    if not os.path.exists(db_path):
        print("❌ DB file does not exist!")
        return

    try:
        # Use a high timeout and WAL mode for reading
        conn = sqlite3.connect(db_path, timeout=60)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [r[0] for r in cursor.fetchall()]
        print(f"Tables: {tables}")
        
        if 'economic_events' in tables:
            cursor.execute("SELECT COUNT(*) FROM economic_events")
            count = cursor.fetchone()[0]
            print(f"Economic Events Count: {count}")
            
            if count > 0:
                cursor.execute("SELECT * FROM economic_events LIMIT 5")
                for row in cursor.fetchall():
                    print(dict(row))
        else:
            print("❌ Table 'economic_events' not found!")
            
        conn.close()
    except Exception as e:
        print(f"❌ DB Check Error: {e}")

if __name__ == "__main__":
    check_db()
