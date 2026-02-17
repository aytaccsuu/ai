import sqlite3
import requests
import time

def check_open_positions():
    db_path = 'data/trading.db'
    try:
        conn = sqlite3.connect(db_path)
        c = conn.cursor()
        c.execute("SELECT count(*) FROM trades WHERE status='open'")
        count = c.fetchone()[0]
        print(f"TRADING.DB Open Positions: {count}")
        
        if count > 0:
            c.execute("SELECT * FROM trades WHERE status='open'")
            rows = c.fetchall()
            print("Open Positions Details:")
            for row in rows:
                print(row)
        conn.close()
    except Exception as e:
        print(f"Error checking TRADING.DB: {e}")

def test_ai():
    print("\nTesting DeepSeek-R1 (Local)...")
    try:
        payload = {
            "model": "deepseek-r1:8b",
            "prompt": "Say 'AI is working' in one sentence.",
            "stream": False,
            "options": {"num_ctx": 2048}
        }
        start = time.time()
        resp = requests.post("http://localhost:11434/api/generate", json=payload, timeout=30)
        end = time.time()
        
        if resp.status_code == 200:
            print(f"✅ AI Response ({end-start:.2f}s): {resp.json().get('response', '').strip()}")
        else:
            print(f"❌ AI Error: {resp.status_code}")
    except Exception as e:
        print(f"❌ AI Connection Failed: {e}")

if __name__ == "__main__":
    check_open_positions()
    test_ai()
