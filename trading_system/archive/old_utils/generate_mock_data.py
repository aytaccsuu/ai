#!/usr/bin/env python3
"""
Generate 2 years of realistic mock OHLCV data for backtesting
"""
import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

print("=" * 80)
print("GENERATING 2 YEARS OF MOCK HISTORICAL DATA")
print("=" * 80)

# Create data directory
os.makedirs('data/historical', exist_ok=True)

# Generate 2 years of hourly data
end_date = datetime.now()
start_date = end_date - timedelta(days=365*2)

# Create hourly timestamps
timestamps = pd.date_range(start=start_date, end=end_date, freq='1h')
print(f"\n📅 Generated timestamps: {len(timestamps)} hours")
print(f"   From: {timestamps[0]}")
print(f"   To:   {timestamps[-1]}")

# Generate realistic BTC price movement
# Using geometric Brownian motion with realistic parameters
np.random.seed(42)  # For reproducibility

n = len(timestamps)
start_price = 42000  # BTC price in Jan 2024
dt = 1/24  # 1 hour in days
mu = 0.0001  # Daily drift
sigma = 0.02  # Daily volatility
returns = np.random.normal(mu * dt, sigma * np.sqrt(dt), n)

# Generate prices
prices = start_price * np.exp(np.cumsum(returns))

# Generate OHLCV
data = []
for i, timestamp in enumerate(timestamps):
    close = prices[i]
    # High/Low around close
    high = close * (1 + abs(np.random.normal(0, 0.005)))
    low = close * (1 - abs(np.random.normal(0, 0.005)))
    # Open around previous close (realistic)
    if i > 0:
        open_price = prices[i-1] * (1 + np.random.normal(0, 0.002))
    else:
        open_price = close
    
    # Volume (BTC)
    volume = np.random.uniform(100, 1000)
    
    data.append({
        'timestamp': timestamp,
        'open': round(open_price, 2),
        'high': round(max(open_price, close, high), 2),
        'low': round(min(open_price, close, low), 2),
        'close': round(close, 2),
        'volume': round(volume, 2)
    })

df = pd.DataFrame(data)

print(f"\n📊 Data Summary:")
print(f"   Records: {len(df)}")
print(f"   Open Price:  ${df['open'].iloc[0]:.2f}")
print(f"   Close Price: ${df['close'].iloc[-1]:.2f}")
print(f"   High:        ${df['high'].max():.2f}")
print(f"   Low:         ${df['low'].min():.2f}")
print(f"   Avg Volume:  {df['volume'].mean():.0f} BTC")
print(f"   Price Change: {((df['close'].iloc[-1] - df['open'].iloc[0]) / df['open'].iloc[0] * 100):.2f}%")

# Save to CSV
csv_path = 'data/historical/btc_usdt_2years.csv'
df.to_csv(csv_path, index=False)
print(f"\n💾 Saved to {csv_path}")

# Save to parquet
parquet_path = 'data/historical/btc_usdt_2years.parquet'
df.to_parquet(parquet_path, index=False)
print(f"💾 Saved to {parquet_path}")

# Also save metadata
metadata = {
    'symbol': 'BTC/USDT',
    'timeframe': '1h',
    'total_records': len(df),
    'start_date': str(df['timestamp'].min()),
    'end_date': str(df['timestamp'].max()),
    'start_price': float(df['open'].iloc[0]),
    'end_price': float(df['close'].iloc[-1]),
    'high': float(df['high'].max()),
    'low': float(df['low'].min()),
    'avg_volume': float(df['volume'].mean())
}

import json
metadata_path = 'data/historical/metadata.json'
with open(metadata_path, 'w') as f:
    json.dump(metadata, f, indent=2)
print(f"📄 Saved to {metadata_path}")

print("\n✅ Historical data generated successfully!")
print("\nNOTE: This is mock/simulated data for testing purposes.")
print("To use real data, connect to Binance API when network is available.")
