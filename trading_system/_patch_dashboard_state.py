"""
Dashboard State Persistence Patch
- Adds DASHBOARD_STATE_FILE constant
- Adds _load_dashboard_state() called at startup
- Adds _save_dashboard_state() called on every /api/update
"""
import os
os.chdir('c:/Users/HP/Desktop/ai/trading_system')

with open('professional_dashboard_v2.py', 'r', encoding='utf-8-sig') as f:
    content = f.read()

# ── PATCH 1: Add state file constant and load function after global state dict ──
PATCH1_OLD = '''# Global price cache
latest_prices = {}'''

PATCH1_NEW = '''# Dashboard persistent state file - survives restarts
DASHBOARD_STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'dashboard_state.json')

# Keys to persist across restarts (exclude volatile/time-based keys)
PERSISTENT_STATE_KEYS = [
    'balance_usd', 'portfolio_value', 'open_positions', 'recent_trades',
    'ai_decisions', 'performance', 'macro_data', 'economic_calendar',
    'safe_mode', 'coins_analyzed', 'news', 'market_overview',
    'top_performers', 'initial_capital', 'ai_lessons',
    'market_sentiment', 'whale_activity'
]

def _load_dashboard_state():
    """Load persisted state from disk on startup."""
    global system_state
    try:
        if os.path.exists(DASHBOARD_STATE_FILE):
            with open(DASHBOARD_STATE_FILE, 'r', encoding='utf-8') as f:
                saved = json.load(f)
            loaded = 0
            for key in PERSISTENT_STATE_KEYS:
                if key in saved and saved[key]:  # Don't overwrite with empty
                    system_state[key] = saved[key]
                    loaded += 1
            saved_ts = saved.get('_saved_at', 'unknown')
            logger.info(f"[STATE] Loaded {loaded} keys from dashboard_state.json (saved: {saved_ts})")
            # Log what we restored
            pos = system_state.get('open_positions', [])
            trades = system_state.get('recent_trades', [])
            ai_dec = system_state.get('ai_decisions', [])
            logger.info(f"[STATE] Restored: {len(pos)} positions, {len(trades)} trades, {len(ai_dec)} AI decisions")
    except Exception as e:
        logger.warning(f"[STATE] Could not load dashboard state: {e}")

def _save_dashboard_state():
    """Persist current state to disk."""
    try:
        os.makedirs(os.path.dirname(DASHBOARD_STATE_FILE), exist_ok=True)
        save_data = {'_saved_at': datetime.now().isoformat()}
        for key in PERSISTENT_STATE_KEYS:
            val = system_state.get(key)
            if val is not None:
                save_data[key] = val
        # Convert datetime objects
        json_str = json.dumps(save_data, indent=2, default=str)
        tmp = DASHBOARD_STATE_FILE + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            f.write(json_str)
        os.replace(tmp, DASHBOARD_STATE_FILE)
    except Exception as e:
        logger.warning(f"[STATE] Could not save dashboard state: {e}")

# Global price cache
latest_prices = {}'''

if PATCH1_OLD in content:
    content = content.replace(PATCH1_OLD, PATCH1_NEW, 1)
    print('PATCH 1 OK: State persistence functions added')
else:
    print('PATCH 1 FAILED: Could not find insertion point')


# ── PATCH 2: Call _load_dashboard_state() at startup ──
# Find where Flask app starts and add state load call
PATCH2_OLD = '''@app.route('/api/status')'''

# Find the startup section - look for "if __name__ == '__main__':" or app.run
# Actually better: look for the data_sync_loop or live_price_loop start
STARTUP_MARKER = "logger.info('Starting data sync loop...')"
if STARTUP_MARKER in content:
    content = content.replace(
        STARTUP_MARKER,
        "# Load persisted state before starting\n    _load_dashboard_state()\n    logger.info('Starting data sync loop...')"
    )
    print('PATCH 2 OK: _load_dashboard_state() added at startup')
else:
    # Try alternative startup marker
    alt = "logger.info(\"Starting data sync loop...\")"
    if alt in content:
        content = content.replace(
            alt,
            "# Load persisted state before starting\n    _load_dashboard_state()\n    logger.info(\"Starting data sync loop...\")"
        )
        print('PATCH 2 OK (alt): _load_dashboard_state() added at startup')
    else:
        print('PATCH 2 FAILED: Could not find startup marker')


# ── PATCH 3: Call _save_dashboard_state() in /api/update after applying updates ──
PATCH3_OLD = '''        # Persist open positions to database
        if POSITION_PERSISTENCE_ENABLED and 'open_positions' in data:'''

PATCH3_NEW = '''        # Persist full dashboard state to disk (survives restarts)
        _save_dashboard_state()

        # Persist open positions to database
        if POSITION_PERSISTENCE_ENABLED and 'open_positions' in data:'''

if PATCH3_OLD in content:
    content = content.replace(PATCH3_OLD, PATCH3_NEW, 1)
    print('PATCH 3 OK: _save_dashboard_state() added to /api/update')
else:
    print('PATCH 3 FAILED: Could not find /api/update insertion point')


# ── PATCH 4: Also save state when reading from autonomous_stats.json ──
# After "system_state['ai_decisions'] = bot_state['ai_decisions']" in the sync loop
PATCH4_OLD = '''                    # Sync Recent Trades from JSON
                    if 'recent_trades' in bot_state:
                        system_state['recent_trades'] = bot_state['recent_trades']'''

PATCH4_NEW = '''                    # Sync Recent Trades from JSON
                    if 'recent_trades' in bot_state:
                        system_state['recent_trades'] = bot_state['recent_trades']
                    # Persist state to disk after JSON sync
                    _save_dashboard_state()'''

if PATCH4_OLD in content:
    content = content.replace(PATCH4_OLD, PATCH4_NEW, 1)
    print('PATCH 4 OK: _save_dashboard_state() added after JSON sync')
else:
    print('PATCH 4 FAILED')


# Write the patched file
with open('professional_dashboard_v2.py', 'w', encoding='utf-8') as f:
    f.write(content)
print('\nAll patches written to professional_dashboard_v2.py')
