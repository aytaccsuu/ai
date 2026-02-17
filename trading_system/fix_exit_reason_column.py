"""
Add missing exit_reason column to trades table
"""
import sqlite3
import os
import sys

# Fix encoding for Windows console
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

db_files = [
    'trading_system.db',
    'trading_autonomous.db',
    'data/trading_autonomous.db'
]

for db_file in db_files:
    if os.path.exists(db_file):
        print(f"\n[FIX] Fixing {db_file}...")

        try:
            conn = sqlite3.connect(db_file)
            cursor = conn.cursor()

            # Check if column exists
            cursor.execute("PRAGMA table_info(trades)")
            columns = [col[1] for col in cursor.fetchall()]

            if 'exit_reason' not in columns:
                print(f"  [+] Adding exit_reason column...")
                cursor.execute("""
                    ALTER TABLE trades
                    ADD COLUMN exit_reason TEXT DEFAULT NULL
                """)
                conn.commit()
                print(f"  [OK] exit_reason column added!")
            else:
                print(f"  [OK] exit_reason column already exists")

            # Verify
            cursor.execute("PRAGMA table_info(trades)")
            columns = cursor.fetchall()
            print(f"  [INFO] Total columns: {len(columns)}")

            conn.close()

        except Exception as e:
            print(f"  [ERROR] {e}")
    else:
        print(f"[WARN] {db_file} not found")

print("\n[OK] Database fix complete!")
