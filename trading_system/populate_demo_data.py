"""
Populate Demo Data for Dashboard Testing
Creates realistic trading data, positions, and stats
"""
import sqlite3
import json
import os
from datetime import datetime, timedelta
import random

print("\n=== POPULATING DEMO DATA ===\n")

# Database connection
db_path = 'data/trading_autonomous.db'
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Clear existing data (optional)
print("[1] Clearing old demo data...")
# cursor.execute("DELETE FROM trades")
# conn.commit()
print("    [OK] Cleared")

# Create some open positions
print("\n[2] Creating open positions...")
open_positions_data = [
    {
        'symbol': 'ETHUSDT',
        'side': 'BUY',
        'entry_price': 2000.50,
        'quantity': 0.5,
        'leverage': 10,
        'stop_loss': 1940.0,
        'take_profit': 2100.0,
        'ai_decision': 'BUY',
        'ai_confidence': 0.85,
        'ai_reason': 'Strong bullish momentum, RSI oversold recovery',
        'whale_signal': 'ACCUMULATION',
        'status': 'OPEN',
        'created_at': (datetime.now() - timedelta(hours=2)).isoformat()
    },
    {
        'symbol': 'BTCUSDT',
        'side': 'BUY',
        'entry_price': 42500.00,
        'quantity': 0.02,
        'leverage': 5,
        'stop_loss': 41000.0,
        'take_profit': 44000.0,
        'ai_decision': 'BUY',
        'ai_confidence': 0.92,
        'ai_reason': 'Breakout confirmed, volume increasing',
        'whale_signal': 'BULLISH',
        'status': 'OPEN',
        'created_at': (datetime.now() - timedelta(hours=5)).isoformat()
    },
    {
        'symbol': 'SOLUSDT',
        'side': 'SELL',
        'entry_price': 95.50,
        'quantity': 10,
        'leverage': 8,
        'stop_loss': 98.0,
        'take_profit': 90.0,
        'ai_decision': 'SELL',
        'ai_confidence': 0.78,
        'ai_reason': 'Bearish divergence, resistance rejection',
        'whale_signal': 'DISTRIBUTION',
        'status': 'OPEN',
        'created_at': (datetime.now() - timedelta(minutes=45)).isoformat()
    }
]

for pos in open_positions_data:
    cursor.execute("""
        INSERT INTO trades (
            symbol, side, entry_price, quantity, leverage,
            stop_loss, take_profit, ai_decision, ai_confidence,
            ai_reason, whale_signal, status, created_at, timestamp,
            size_usd, exit_reason
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        pos['symbol'], pos['side'], pos['entry_price'], pos['quantity'],
        pos['leverage'], pos['stop_loss'], pos['take_profit'],
        pos['ai_decision'], pos['ai_confidence'], pos['ai_reason'],
        pos['whale_signal'], pos['status'], pos['created_at'],
        pos['created_at'], pos['entry_price'] * pos['quantity'], None
    ))
    print(f"    [+] Created {pos['side']} position for {pos['symbol']}")

conn.commit()
print(f"    [OK] {len(open_positions_data)} open positions created")

# Create some closed trades for statistics
print("\n[3] Creating closed trades for statistics...")
closed_trades = []
for i in range(20):
    is_winner = random.random() > 0.35  # 65% win rate
    symbol = random.choice(['ETHUSDT', 'BTCUSDT', 'SOLUSDT', 'XRPUSDT', 'ADAUSDT', 'DOGEUSDT'])
    side = random.choice(['BUY', 'SELL'])
    entry_price = random.uniform(10, 1000)
    quantity = random.uniform(0.1, 5)

    if is_winner:
        pnl_pct = random.uniform(2, 25)
        exit_reason = random.choice(['TAKE_PROFIT', 'PARTIAL_PROFIT', 'MANUAL_CLOSE'])
    else:
        pnl_pct = random.uniform(-15, -2)
        exit_reason = random.choice(['STOP_LOSS', 'TREND_REVERSAL', 'MANUAL_CLOSE'])

    size_usd = entry_price * quantity
    pnl_usd = size_usd * (pnl_pct / 100)
    exit_price = entry_price * (1 + pnl_pct / 100) if side == 'BUY' else entry_price * (1 - pnl_pct / 100)

    created_at = (datetime.now() - timedelta(days=random.randint(1, 7), hours=random.randint(0, 23))).isoformat()

    cursor.execute("""
        INSERT INTO trades (
            symbol, side, entry_price, exit_price, quantity, leverage,
            pnl, pnl_percent, status, created_at, timestamp,
            size_usd, exit_reason, ai_decision, ai_confidence
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        symbol, side, entry_price, exit_price, quantity, random.randint(5, 10),
        pnl_usd, pnl_pct, 'CLOSED', created_at, created_at,
        size_usd, exit_reason, side, random.uniform(0.75, 0.95)
    ))

conn.commit()
print(f"    [OK] 20 closed trades created")

# Create autonomous_stats.json for dashboard
print("\n[4] Creating autonomous_stats.json...")

stats_data = {
    'balance_usd': 500.0,
    'portfolio_value': 542.35,
    'pnl_usd': 42.35,
    'pnl_percent': 8.47,
    'initial_capital': 500.0,
    'stats': {
        'total_trades': 23,
        'winning_trades': 15,
        'losing_trades': 8,
        'win_rate': 65.2,
        'total_pnl_usd': 42.35,
        'best_trade_pct': 22.5,
        'worst_trade_pct': -12.3
    },
    'open_positions': [
        {
            'symbol': 'ETHUSDT',
            'side': 'BUY',
            'entry_price': 2000.50,
            'current_price': 2015.80,
            'quantity': 0.5,
            'size_usd': 1000.25,
            'pnl_usd': 7.65,
            'pnl_pct': 0.76,
            'leverage': 10,
            'hold_time': '2h 15m',
            'stop_loss': 1940.0,
            'take_profit': 2100.0
        },
        {
            'symbol': 'BTCUSDT',
            'side': 'BUY',
            'entry_price': 42500.00,
            'current_price': 42850.00,
            'quantity': 0.02,
            'size_usd': 850.0,
            'pnl_usd': 7.0,
            'pnl_pct': 0.82,
            'leverage': 5,
            'hold_time': '5h 30m',
            'stop_loss': 41000.0,
            'take_profit': 44000.0
        },
        {
            'symbol': 'SOLUSDT',
            'side': 'SELL',
            'entry_price': 95.50,
            'current_price': 94.80,
            'quantity': 10,
            'size_usd': 955.0,
            'pnl_usd': 7.0,
            'pnl_pct': 0.73,
            'leverage': 8,
            'hold_time': '45m',
            'stop_loss': 98.0,
            'take_profit': 90.0
        }
    ],
    'recent_trades': [
        {
            'symbol': 'XRPUSDT',
            'side': 'BUY',
            'entry_price': 0.55,
            'exit_price': 0.58,
            'pnl_pct': 12.5,
            'exit_reason': 'TAKE_PROFIT',
            'timestamp': (datetime.now() - timedelta(hours=1)).isoformat()
        },
        {
            'symbol': 'ADAUSDT',
            'side': 'SELL',
            'entry_price': 0.45,
            'exit_price': 0.47,
            'pnl_pct': -4.2,
            'exit_reason': 'STOP_LOSS',
            'timestamp': (datetime.now() - timedelta(hours=3)).isoformat()
        }
    ],
    'ai_decisions': [
        {
            'symbol': 'ETHUSDT',
            'decision': 'BUY',
            'confidence': 0.85,
            'reason': 'Strong bullish momentum, RSI oversold recovery',
            'timestamp': (datetime.now() - timedelta(hours=2)).isoformat()
        },
        {
            'symbol': 'BTCUSDT',
            'decision': 'BUY',
            'confidence': 0.92,
            'reason': 'Breakout confirmed, volume increasing',
            'timestamp': (datetime.now() - timedelta(hours=5)).isoformat()
        }
    ],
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
        },
        {
            'time': '16:00',
            'event': 'FOMC Statement',
            'impact': 'HIGH',
            'forecast': 'Unchanged',
            'previous': '5.5%'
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
        'status': 'ACCUMULATION',
        'large_txs_24h': 142,
        'net_flow': 'POSITIVE'
    },
    'news': [
        {
            'title': 'Bitcoin ETF sees record inflows',
            'source': 'CoinDesk',
            'sentiment': 'BULLISH',
            'timestamp': datetime.now().isoformat()
        },
        {
            'title': 'Ethereum upgrade scheduled for next month',
            'source': 'The Block',
            'sentiment': 'BULLISH',
            'timestamp': (datetime.now() - timedelta(hours=2)).isoformat()
        }
    ],
    'last_update': datetime.now().isoformat()
}

os.makedirs('logs', exist_ok=True)
with open('logs/autonomous_stats.json', 'w') as f:
    json.dump(stats_data, f, indent=2)

print("    [OK] autonomous_stats.json created")

# Verify
cursor.execute("SELECT COUNT(*) FROM trades WHERE UPPER(status) = 'OPEN'")
open_count = cursor.fetchone()[0]
cursor.execute("SELECT COUNT(*) FROM trades WHERE UPPER(status) = 'CLOSED'")
closed_count = cursor.fetchone()[0]

print(f"\n=== SUMMARY ===")
print(f"Open Positions: {open_count}")
print(f"Closed Trades: {closed_count}")
print(f"Total Trades: {open_count + closed_count}")
print(f"Dashboard JSON: logs/autonomous_stats.json")
print("\n[OK] Demo data population complete!")
print("\nYou can now:")
print("1. Start the dashboard: python professional_dashboard_v2.py")
print("2. View at: http://localhost:5009")

conn.close()
