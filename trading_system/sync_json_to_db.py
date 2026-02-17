"""
Sync autonomous_stats.json trades to database
"""

import sqlite3
import json
from datetime import datetime
from pathlib import Path

# Read autonomous stats
stats_file = Path('logs/autonomous_stats.json')
if not stats_file.exists():
    print("Error: logs/autonomous_stats.json not found")
    exit(1)

with open(stats_file, 'r', encoding='utf-8') as f:
    data = json.load(f)

conn = sqlite3.connect('data/trading_autonomous.db')
cursor = conn.cursor()

print("="*80)
print("SYNCING TRADES FROM autonomous_stats.json TO DATABASE")
print("="*80)

# Get recent trades from JSON
recent_trades = data.get('recent_trades', [])
print(f"\nFound {len(recent_trades)} recent trades in JSON")

# Check existing trades in DB
cursor.execute("SELECT COUNT(*) FROM trades")
existing_count = cursor.fetchone()[0]
print(f"Existing trades in DB: {existing_count}")

# Sync each trade
synced = 0
skipped = 0

for trade in recent_trades:
    symbol = trade.get('symbol', 'UNKNOWN')
    entry_price = trade.get('entry_price', 0)
    exit_price = trade.get('exit_price', 0)
    timestamp = trade.get('timestamp', datetime.now().isoformat())

    # Check if trade already exists (by symbol, entry_price, timestamp)
    cursor.execute("""
        SELECT id FROM trades
        WHERE symbol = ? AND entry_price = ? AND created_at = ?
    """, (symbol, entry_price, timestamp))

    if cursor.fetchone():
        skipped += 1
        continue

    # Insert trade
    try:
        # Generate unique order_id
        order_id = f"AUTO_{symbol}_{timestamp.replace(':', '').replace('-', '').replace('.', '')[:17]}"

        cursor.execute("""
            INSERT INTO trades (
                order_id, symbol, side, entry_price, exit_price, quantity,
                pnl, pnl_percent, status, created_at, closed_at, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            order_id,
            symbol,
            trade.get('action', 'UNKNOWN'),
            entry_price,
            exit_price,
            trade.get('quantity', 0),
            trade.get('profit_usd', 0),
            trade.get('profit_pct', 0),
            'closed',
            timestamp,
            timestamp,
            f"{trade.get('exit_reason', '')} | {trade.get('reasoning', '')}"
        ))
        synced += 1
        profit = trade.get('profit_usd', 0)
        print(f"[OK] Synced: {symbol} - ${profit:.2f} PnL")
    except Exception as e:
        print(f"[ERROR] Error syncing {symbol}: {e}")

conn.commit()
conn.close()

print("\n" + "="*80)
print(f"SYNC COMPLETED")
print(f"Synced: {synced} trades")
print(f"Skipped (duplicates): {skipped} trades")
print("="*80)
