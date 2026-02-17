
import sys
import os
from datetime import datetime

print("--- System Verification ---")
# 1. Check DB
try:
    import sqlite3
    db_path = "data/trading_autonomous.db"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("PRAGMA table_info(trades)")
    cols = [c[1] for c in cursor.fetchall()]
    print(f"✅ DB Connected. Columns in 'trades': {cols}")
    if 'ai_reasoning' not in cols:
        print("❌ CRITICAL: ai_reasoning column missing!")
    else:
        print("✅ ai_reasoning column exists.")
except Exception as e:
    print(f"❌ DB Error: {e}")

# 2. Check WhaleTracker
try:
    from whale_tracker import WhaleTracker
    wt = WhaleTracker()
    has_method = hasattr(wt, 'analyze_whale_activity')
    has_old_method = hasattr(wt, 'get_whale_activity')
    print(f"✅ WhaleTracker check: analyze_whale_activity={has_method}, get_whale_activity={has_old_method}")
except Exception as e:
    print(f"❌ WhaleTracker class error: {e}")

# 3. Check imports and basic bot class
try:
    import json
    from pathlib import Path
    print("✅ Basic imports OK.")
except Exception as e:
    print(f"❌ Import error: {e}")

print("--- Verification End ---")
