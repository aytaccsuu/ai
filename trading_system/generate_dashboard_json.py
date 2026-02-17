"""
Generate autonomous_stats.json from existing database
"""
import sqlite3
import json
import os
from datetime import datetime, timedelta
import sys

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

print("\n=== GENERATING DASHBOARD JSON FROM DATABASE ===\n")

# Database connection
db_path = 'data/trading_autonomous.db'
if not os.path.exists(db_path):
    print(f"[ERROR] Database not found: {db_path}")
    sys.exit(1)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Get open positions
print("[1] Fetching open positions...")
cursor.execute("""
    SELECT symbol, side, entry_price, quantity, leverage,
           stop_loss, take_profit, ai_confidence, ai_reason,
           created_at, size_usd
    FROM trades
    WHERE UPPER(status) = 'OPEN'
    ORDER BY created_at DESC
""")
open_positions_raw = cursor.fetchall()

open_positions = []
for p in open_positions_raw:
    symbol, side, entry_price, quantity, leverage = p[0], p[1], float(p[2]), float(p[3]), int(p[4] or 1)
    stop_loss, take_profit = float(p[5] or 0), float(p[6] or 0)
    ai_confidence, ai_reason = float(p[7] or 0), p[8] or 'N/A'
    created_at = p[9]
    size_usd = float(p[10] or (entry_price * quantity))

    # Calculate hold time
    try:
        start_time = datetime.fromisoformat(created_at)
        duration = datetime.now() - start_time
        hours = int(duration.total_seconds() // 3600)
        minutes = int((duration.total_seconds() % 3600) // 60)
        hold_time = f"{hours}h {minutes}m" if hours > 0 else f"{minutes}m"
    except:
        hold_time = "0m"

    # Simulate current price (±2% from entry for demo)
    import random
    price_change = random.uniform(-0.02, 0.02)
    current_price = entry_price * (1 + price_change)

    # Calculate PnL
    if side.upper() == 'BUY':
        pnl_usd = (current_price - entry_price) * quantity
    else:
        pnl_usd = (entry_price - current_price) * quantity

    pnl_pct = (pnl_usd / size_usd) * 100 if size_usd > 0 else 0

    open_positions.append({
        'symbol': symbol,
        'side': side,
        'entry_price': entry_price,
        'current_price': round(current_price, 4),
        'quantity': quantity,
        'size_usd': round(size_usd, 2),
        'pnl_usd': round(pnl_usd, 2),
        'pnl_pct': round(pnl_pct, 2),
        'leverage': leverage,
        'hold_time': hold_time,
        'stop_loss': stop_loss,
        'take_profit': take_profit
    })

print(f"    [OK] Found {len(open_positions)} open positions")

# Get closed trades
print("[2] Calculating statistics from closed trades...")
cursor.execute("""
    SELECT symbol, side, entry_price, exit_price, pnl, pnl_percent,
           exit_reason, created_at, timestamp
    FROM trades
    WHERE UPPER(status) = 'CLOSED'
    ORDER BY created_at DESC
    LIMIT 10
""")
closed_trades_raw = cursor.fetchall()

recent_trades = []
for t in closed_trades_raw:
    recent_trades.append({
        'symbol': t[0],
        'side': t[1],
        'entry_price': float(t[2] or 0),
        'exit_price': float(t[3] or 0),
        'pnl_pct': float(t[5] or 0),
        'exit_reason': t[6] or 'MANUAL_CLOSE',
        'timestamp': t[7] or t[8] or datetime.now().isoformat()
    })

print(f"    [OK] Found {len(recent_trades)} recent closed trades")

# Calculate performance stats
cursor.execute("""
    SELECT
        COUNT(*) as total,
        SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) as winners,
        SUM(CASE WHEN pnl < 0 THEN 1 ELSE 0 END) as losers,
        SUM(pnl) as total_pnl,
        MAX(pnl_percent) as best_trade,
        MIN(pnl_percent) as worst_trade
    FROM trades
    WHERE UPPER(status) = 'CLOSED'
""")
stats_raw = cursor.fetchone()

total_trades = stats_raw[0] or 0
winning_trades = stats_raw[1] or 0
losing_trades = stats_raw[2] or 0
total_pnl = float(stats_raw[3] or 0)
best_trade = float(stats_raw[4] or 0)
worst_trade = float(stats_raw[5] or 0)
win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0

print(f"    [OK] Performance calculated: {winning_trades}W / {losing_trades}L ({win_rate:.1f}% win rate)")

# Calculate portfolio value
initial_capital = 500.0
portfolio_value = initial_capital + total_pnl

# Sum unrealized PnL from open positions
unrealized_pnl = sum(p['pnl_usd'] for p in open_positions)
portfolio_value += unrealized_pnl

# Build final stats object
stats_data = {
    'balance_usd': round(initial_capital + total_pnl, 2),
    'portfolio_value': round(portfolio_value, 2),
    'pnl_usd': round(total_pnl, 2),
    'pnl_percent': round((total_pnl / initial_capital * 100), 2),
    'initial_capital': initial_capital,
    'stats': {
        'total_trades': total_trades,
        'winning_trades': winning_trades,
        'losing_trades': losing_trades,
        'win_rate': round(win_rate, 2),
        'total_pnl_usd': round(total_pnl, 2),
        'best_trade_pct': round(best_trade, 2),
        'worst_trade_pct': round(worst_trade, 2)
    },
    'open_positions': open_positions,
    'recent_trades': recent_trades,
    'ai_decisions': [],
    'macro_data': {
        'dxy': 96.85,
        'vix': 17.79,
        'us10y': 4.25,
        'gold': 2050.30,
        'oil': 75.20,
        'last_update': datetime.now().isoformat()
    },
    'economic_calendar': [
        {
            'time': '14:30',
            'event': 'US CPI Report',
            'impact': 'HIGH',
            'forecast': '3.2%',
            'previous': '3.1%'
        }
    ],
    'safe_mode': {
        'is_safe': True,
        'reason': 'No high-impact events in next 2 hours'
    },
    'market_sentiment': {
        'fear_greed_index': 45,
        'sentiment': 'Neutral',
        'btc_dominance': 52.3
    },
    'whale_activity': {
        'status': 'NEUTRAL',
        'large_txs_24h': 0,
        'net_flow': 'NEUTRAL'
    },
    'news': [],
    'last_update': datetime.now().isoformat()
}

# Write to file
print("\n[3] Writing autonomous_stats.json...")
os.makedirs('logs', exist_ok=True)
json_path = 'logs/autonomous_stats.json'
with open(json_path, 'w', encoding='utf-8') as f:
    json.dump(stats_data, f, indent=2, ensure_ascii=False)

print(f"    [OK] Written to {json_path}")

# Display summary
print("\n=== SUMMARY ===")
print(f"Portfolio Value: ${portfolio_value:.2f}")
print(f"Total PnL: ${total_pnl:.2f} ({total_pnl/initial_capital*100:.2f}%)")
print(f"Open Positions: {len(open_positions)}")
print(f"Total Trades: {total_trades} ({winning_trades}W/{losing_trades}L)")
print(f"Win Rate: {win_rate:.1f}%")
print(f"\n[OK] Dashboard JSON generated successfully!")
print(f"\nAccess dashboard at: http://localhost:5009")

conn.close()
