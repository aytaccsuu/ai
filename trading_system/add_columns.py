import sqlite3
import os

db_path = "data/trading_autonomous.db"

if not os.path.exists(db_path):
    print(f"Database not found at {db_path}")
    exit(1)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

def add_column(table, column, type_def):
    try:
        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {type_def}")
        print(f"Added column {column} to {table}")
    except sqlite3.OperationalError as e:
        if "duplicate column" in str(e).lower():
            print(f"Column {column} already exists in {table}")
        else:
            print(f"Error adding {column} to {table}: {e}")

# Add closed_at column to trades
add_column("trades", "closed_at", "TIMESTAMP")

# Add ai_model column to trades
add_column("trades", "ai_model", "TEXT")

conn.commit()
conn.close()
