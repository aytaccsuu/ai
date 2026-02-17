import os
import re

file_path = r'c:\Users\HP\Desktop\ai\trading_system\professional_dashboard_v2.py'

with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Improved fetch_crypto_news replacement
new_fetch_news = """def fetch_crypto_news():
    \"\"\"Fetch latest crypto news - Prioritize Database\"\"\"
    news = []
    try:
        import sqlite3
        db_path = "data/trading_autonomous.db"
        if not os.path.exists(db_path):
            db_path = "../data/trading_autonomous.db"
        
        conn = sqlite3.connect(db_path, timeout=30)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT title, source, url, created_at as published_at FROM news_data ORDER BY created_at DESC LIMIT 15")
        rows = cursor.fetchall()
        news = [dict(r) for r in rows]
        conn.close()
        if news: return news
    except Exception as e:
        print(f"DB news fetch error: {e}")

    # Fallback to standard behaviors
    return []
"""

pattern_news = re.compile(r'def fetch_crypto_news\(\):.*?return \[\]', re.DOTALL)
if pattern_news.search(content):
    content = pattern_news.sub(new_fetch_news, content)
    print("Patched fetch_crypto_news")

# 2. Inject DB Sync only ONCE into get_status
# Remove any previously injected status sync sections if they exist to avoid double injection
content = re.sub(r'# --- PRE-RENDERED DATA SYNC \(DB\) ---.*?# -----------------------------------', '', content, flags=re.DOTALL)

status_sync_patch = """
        # --- PRE-RENDERED DATA SYNC (DB) ---
        if not system_state.get('news') or len(system_state.get('news')) == 0:
            system_state['news'] = fetch_crypto_news()

        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            today = datetime.now().strftime('%Y-%m-%d')
            cursor.execute(\"\"\"
                SELECT title, event_date as date, impact, currency, forecast, previous 
                FROM economic_events 
                WHERE event_date LIKE ? 
                ORDER BY event_date ASC
            \"\"\", (f\"{today}%\",))
            db_calendar = [dict(r) for r in cursor.fetchall()]
            if db_calendar:
                system_state['economic_calendar'] = db_calendar
            conn.close()
        except: pass
        # -----------------------------------
"""

# Injection point: before the final sanitize_for_json return in get_status
injection_marker = "return jsonify(sanitize_for_json(system_state))"
if injection_marker in content:
    content = content.replace(injection_marker, status_sync_patch + "\n        " + injection_marker)
    print("Injected DB sync into get_status")

# 3. Layout Adjustments
if 'repeat(3, 1fr)' in content:
    content = content.replace('repeat(3, 1fr)', 'repeat(2, 1fr)')
    print("Adjusted layout grid")

# Fix iframe height if not already fixed
if 'height="450"' in content:
    content = content.replace('height="450"', 'height="650"')
if 'min-height:450px;' in content:
    content = content.replace('min-height:450px;', 'min-height:650px;')

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

print("Dashboard re-patched successfully.")
