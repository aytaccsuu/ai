
import sqlite3
import os

db_path = "data/trading_autonomous.db"
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("--- Detailed Status Check ---")

cursor.execute("SELECT DISTINCT status FROM trades")
statuses = cursor.fetchall()
print(f"Unique statuses found: {statuses}")

cursor.execute("SELECT COUNT(*) FROM trades WHERE status='CLOSED'")
print(f"Count for status 'CLOSED': {cursor.fetchone()[0]}")

cursor.execute("SELECT COUNT(*) FROM trades WHERE status='Closed'")
print(f"Count for status 'Closed': {cursor.fetchone()[0]}")

cursor.execute("SELECT COUNT(*) FROM trades WHERE status='closed'")
print(f"Count for status 'closed': {cursor.fetchone()[0]}")

cursor.execute("SELECT symbol, status, created_at FROM trades LIMIT 5")
print(f"First 5 records: {cursor.fetchall()}")

conn.close()
