
import sqlite3
import os

def migrate_db():
    db_path = "data/trading_autonomous.db"
    if not os.path.exists(db_path):
        print(f"❌ Database not found at {db_path}")
        return

    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check columns in 'trades' table
        cursor.execute("PRAGMA table_info(trades)")
        columns = [column[1] for column in cursor.fetchall()]
        
        needed_columns = {
            'ai_reasoning': 'TEXT',
            'exit_reason': 'TEXT',
            'leverage': 'INTEGER DEFAULT 1',
            'side': 'TEXT DEFAULT "BUY"',
            'size_usd': 'REAL DEFAULT 0',
            'loss_analysis': 'TEXT'
        }
        
        for col, col_type in needed_columns.items():
            if col not in columns:
                print(f"➕ Adding column {col} to trades table...")
                cursor.execute(f"ALTER TABLE trades ADD COLUMN {col} {col_type}")
        
        conn.commit()
        print("✅ Database migration completed successfully!")
        
    except Exception as e:
        print(f"❌ Migration error: {e}")
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    migrate_db()
