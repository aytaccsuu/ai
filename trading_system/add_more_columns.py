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

# Add ai_decision (e.g. BUY/SELL/HOLD - specific from AI JSON)
add_column("trades", "ai_decision", "TEXT")

# Add ai_reason (Short reason from AI JSON) - currently we have ai_reasoning, maybe unify?
# But line 233 SELECT symbol, ai_decision, ai_confidence, ai_reason... expects it.
add_column("trades", "ai_reason", "TEXT")

# Add market_data (JSON dump of indicators at entry)
add_column("trades", "market_data", "TEXT")

conn.commit()
conn.close()
