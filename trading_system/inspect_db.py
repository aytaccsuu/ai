import sqlite3
import os

db_path = "data/trading_autonomous.db"

if not os.path.exists(db_path):
    print(f"Database not found at {db_path}")
    exit(1)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

tables = ["trades", "active_positions"]

for table in tables:
    print(f"--- Schema for {table} ---")
    try:
        cursor.execute(f"PRAGMA table_info({table})")
        columns = cursor.fetchall()
        for col in columns:
            print(col)
    except Exception as e:
        print(f"Error fetching schema for {table}: {e}")
    print("\n")

conn.close()
