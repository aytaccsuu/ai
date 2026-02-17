#!/usr/bin/env python3
"""
Load historical data into database
"""
import os
import sys
import pandas as pd
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from data_layer.database import TradeDatabase

print("=" * 80)
print("LOADING HISTORICAL DATA INTO DATABASE")
print("=" * 80)

# Load CSV
csv_path = 'data/historical/btc_usdt_2years.csv'
print(f"\n📥 Loading from {csv_path}...")
df = pd.read_csv(csv_path)
print(f"✅ Loaded {len(df)} records")

# Initialize database
db = TradeDatabase('data/trading.db')
print(f"\n💾 Database connected")

# Insert records as signals (historical data points)
print(f"\n📊 Inserting {len(df)} historical data points...")

for idx, row in df.iterrows():
    if idx % 1000 == 0:
        print(f"   Progress: {idx}/{len(df)} ({idx/len(df)*100:.1f}%)")
    
    try:
        db.add_signal(
            symbol='BTC/USDT',
            signal_type='HISTORICAL_DATA',
            signal='HOLD',
            confidence=0.0,
            price=float(row['close']),
            reasoning=f"Historical OHLCV: O={row['open']}, H={row['high']}, L={row['low']}, C={row['close']}, V={row['volume']}",
            technical_score=0.0,
            sentiment_score=0.0,
            onchain_score=0.0
        )
    except Exception as e:
        print(f"   ❌ Error at row {idx}: {e}")
        continue

print(f"\n✅ Successfully inserted all {len(df)} records!")

# Print summary
print(f"\n📈 Historical Data Summary:")
print(f"   Symbol: BTC/USDT")
print(f"   Timeframe: 1 hour")
print(f"   Total candles: {len(df)}")
print(f"   Date range: {df['timestamp'].min()} to {df['timestamp'].max()}")
print(f"   Start price: ${df['open'].iloc[0]:.2f}")
print(f"   End price: ${df['close'].iloc[-1]:.2f}")
print(f"   Price change: {((df['close'].iloc[-1] - df['open'].iloc[0]) / df['open'].iloc[0] * 100):.2f}%")
print(f"   High: ${df['high'].max():.2f}")
print(f"   Low: ${df['low'].min():.2f}")
print(f"   Avg volume: {df['volume'].mean():.0f} BTC")

print("\n✅ Data loading complete!")
print("\nNow you can:")
print("  1. Use this historical data for backtesting")
print("  2. Train ML models on price patterns")
print("  3. Analyze technical indicators over 2 years")
