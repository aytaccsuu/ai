"""
Add demo trades for 2026-02-11
"""

import sqlite3
from datetime import datetime, timedelta
import random

conn = sqlite3.connect('data/trading.db')
cursor = conn.cursor()

# Create demo trades for today (2026-02-11)
base_time = datetime(2026, 2, 11, 8, 0, 0)  # Start at 08:00

demo_trades = [
    {
        'symbol': 'BTCUSDT',
        'side': 'buy',
        'entry_price': 84250.50,
        'exit_price': 84580.30,
        'quantity': 0.025,
        'pnl_usd': 8.25,
        'pnl_pct': 0.39,
        'strategy': 'MACD',
        'time_offset': 30  # minutes from base_time
    },
    {
        'symbol': 'ETHUSDT',
        'side': 'buy',
        'entry_price': 2815.40,
        'exit_price': 2842.60,
        'quantity': 0.5,
        'pnl_usd': 13.60,
        'pnl_pct': 0.97,
        'strategy': 'RSI',
        'time_offset': 75
    },
    {
        'symbol': 'SOLUSDT',
        'side': 'sell',
        'entry_price': 182.50,
        'exit_price': 179.80,
        'quantity': 2.0,
        'pnl_usd': 5.40,
        'pnl_pct': 1.48,
        'strategy': 'Bollinger',
        'time_offset': 120
    },
    {
        'symbol': 'XRPUSDT',
        'side': 'buy',
        'entry_price': 2.485,
        'exit_price': 2.512,
        'quantity': 100,
        'pnl_usd': 2.70,
        'pnl_pct': 1.09,
        'strategy': 'MA Cross',
        'time_offset': 180
    },
    {
        'symbol': 'BNBUSDT',
        'side': 'buy',
        'entry_price': 622.30,
        'exit_price': 628.75,
        'quantity': 0.8,
        'pnl_usd': 5.16,
        'pnl_pct': 1.04,
        'strategy': 'Stochastic',
        'time_offset': 240
    },
    {
        'symbol': 'BTCUSDT',
        'side': 'sell',
        'entry_price': 84620.00,
        'exit_price': 84180.50,
        'quantity': 0.030,
        'pnl_usd': 13.19,
        'pnl_pct': 0.52,
        'strategy': 'MACD',
        'time_offset': 300
    },
    {
        'symbol': 'DOGEUSDT',
        'side': 'buy',
        'entry_price': 0.1842,
        'exit_price': 0.1867,
        'quantity': 500,
        'pnl_usd': 12.50,
        'pnl_pct': 1.36,
        'strategy': 'RSI',
        'time_offset': 360
    },
    {
        'symbol': 'ADAUSDT',
        'side': 'buy',
        'entry_price': 0.6215,
        'exit_price': 0.6287,
        'quantity': 150,
        'pnl_usd': 10.80,
        'pnl_pct': 1.16,
        'strategy': 'Bollinger',
        'time_offset': 420
    },
]

print("Adding demo trades for 2026-02-11...")

for trade in demo_trades:
    trade_time = base_time + timedelta(minutes=trade['time_offset'])
    close_time = trade_time + timedelta(minutes=random.randint(5, 30))

    # Insert trade
    cursor.execute("""
        INSERT INTO trades (
            symbol, side, entry_price, exit_price, quantity,
            pnl_usd, pnl_pct, strategy, status,
            entry_time, exit_time, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        trade['symbol'],
        trade['side'],
        trade['entry_price'],
        trade['exit_price'],
        trade['quantity'],
        trade['pnl_usd'],
        trade['pnl_pct'],
        trade['strategy'],
        'closed',
        trade_time.isoformat(),
        close_time.isoformat(),
        trade_time.isoformat()
    ))

    print(f"Added {trade['strategy']} {trade['side'].upper()} {trade['symbol']}: ${trade['pnl_usd']:.2f} PnL")

# Also add some system events
for i, trade in enumerate(demo_trades):
    trade_time = base_time + timedelta(minutes=trade['time_offset'])

    cursor.execute("""
        INSERT INTO system_events (
            event_type, message, severity, details, created_at
        ) VALUES (?, ?, ?, ?, ?)
    """, (
        'trade_executed',
        f"{trade['strategy']} {trade['side'].upper()} {trade['symbol']} at {trade['entry_price']}",
        'info',
        f"PnL: ${trade['pnl_usd']:.2f} ({trade['pnl_pct']:.2f}%)",
        trade_time.isoformat()
    ))

conn.commit()
conn.close()

print(f"\nSuccessfully added {len(demo_trades)} demo trades for 2026-02-11!")
print("Dashboard should now show these trades.")
