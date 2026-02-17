import sqlite3
import os
import json
from datetime import datetime, timedelta

def test_status_logic():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    db_path = os.path.join(base_dir, "data", "trading_autonomous.db")
    
    # Mock some data for the check
    yesterday_val = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
    future_val = (datetime.now() + timedelta(days=7)).strftime('%Y-%m-%d') + "Z"
    
    print(f"Testing Range: {yesterday_val} to {future_val}")
    
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT title, event_date as date, impact, currency, forecast, previous 
            FROM economic_events 
            WHERE event_date >= ? AND event_date <= ?
            ORDER BY event_date ASC
        """, (yesterday_val, future_val))
        
        rows = cursor.fetchall()
        print(f"Found {len(rows)} events in range.")
        for r in rows[:3]:
            print(f" - {r['date']}: {r['title']} ({r['impact']})")
            
        conn.close()
    except Exception as e:
        print(f"Test error: {e}")

if __name__ == "__main__":
    test_status_logic()
