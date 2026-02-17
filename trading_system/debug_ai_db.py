import sqlite3
import time

def check_ai_decisions():
    db_path = "data/trading_autonomous.db"
    try:
        conn = sqlite3.connect(db_path, timeout=10)
        cursor = conn.cursor()
        
        print("Checking AI Decisions Query...")
        query = """
                SELECT symbol, ai_decision, ai_confidence, ai_reason, created_at
                FROM trades 
                ORDER BY created_at DESC
                LIMIT 5
            """
        cursor.execute(query)
        rows = cursor.fetchall()
        print(f"Rows found: {len(rows)}")
        for r in rows:
            print(r)
            
        print("\nChecking Recent Trades Query (CLOSED)...")
        query_trades = """
                SELECT id, symbol, status, entry_price, exit_price, pnl, pnl_percent, created_at
                FROM trades 
                WHERE status = 'CLOSED'
                ORDER BY created_at DESC
                LIMIT 10
            """
        cursor.execute(query_trades)
        rows_t = cursor.fetchall()
        print(f"Trades found: {len(rows_t)}")
        for r in rows_t:
            print(r)

        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_ai_decisions()
