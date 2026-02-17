# -*- coding: utf-8 -*-
import sqlite3
import os

db_path = 'data/trading_autonomous.db'

if not os.path.exists(db_path):
    print(f"Error: {db_path} not found")
    exit(1)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

try:
    cursor.execute("ALTER TABLE trades ADD COLUMN notes TEXT")
    print("INFO: Added 'notes' column successfully.")
    conn.commit()
except sqlite3.OperationalError as e:
    if 'duplicate column name' in str(e):
        print("INFO: 'notes' column already exists.")
    else:
        print(f"ERROR: {e}")

conn.close()
