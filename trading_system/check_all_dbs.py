import sqlite3
import json
import os

def check_sqlite(db_path):
    try:
        if not os.path.exists(db_path):
            return f"{db_path} not found"
        conn = sqlite3.connect(db_path)
        c = conn.cursor()
        c.execute("SELECT count(*) FROM trades")
        count = c.fetchone()[0]
        conn.close()
        return count
    except Exception as e:
        return f"Error: {e}"

def check_json(json_path):
    try:
        if not os.path.exists(json_path):
            return f"{json_path} not found"
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return len(data.get('recent_trades', []))
    except Exception as e:
        return f"Error: {e}"

print(f"TRADING.DB: {check_sqlite('data/trading.db')}")
print(f"TRADING_AUTONOMOUS.DB: {check_sqlite('data/trading_autonomous.db')}")
print(f"JSON RECENT TRADES: {check_json('logs/autonomous_stats.json')}")
