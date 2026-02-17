import requests
import json
import sqlite3
import os
from datetime import datetime

# Mock the database connection to check what SHOULD be in the report
def check_db():
    try:
        db_path = r'c:\Users\HP\Desktop\ai\trading_system\data\trading_autonomous.db'
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        today = datetime.now().strftime('%Y-%m-%d')
        print(f"Checking DB for trades on {today}...")
        
        cursor.execute("SELECT COUNT(*), SUM(pnl) FROM trades WHERE created_at LIKE ?", (f"{today}%",))
        stats = cursor.fetchone()
        print(f"DB Stats for Today: {stats[0]} trades, Total PnL: {stats[1]}")
        
        conn.close()
    except Exception as e:
        print(f"DB Check Error: {e}")

# Check the running API (if available) - simulation since we can't easily curl local port from here if auth/state is complex
# But we can try to hit the local endpoint if the user has it running.
# If not, we rely on the code review.

if __name__ == "__main__":
    check_db()
    
    print("\nManual Verification Checklist:")
    print("1. Restart 'professional_dashboard_v2.py'")
    print("2. Open Dashboard -> Reports Tab")
    print("3. Verify that 'Today's' date appears in the list.")
    print("4. Verify that PnL matches the sum of open positions + closed trades.")
