#!/usr/bin/env python3
"""
2 years of historical OHLCV data from Binance
"""
import os
import sys
import asyncio
from pathlib import Path
from datetime import datetime, timedelta
import pandas as pd
import aiohttp

sys.path.insert(0, str(Path(__file__).parent))

async def download_historical_data():
    """Download 2 years of BTC/USDT data"""
    
    print("=" * 80)
    print("DOWNLOADING 2 YEARS OF HISTORICAL DATA")
    print("=" * 80)
    
    # Calculate date range: 2 years ago to today
    end_date = datetime.now()
    start_date = end_date - timedelta(days=365*2)
    
    print(f"\n📅 Date Range: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")
    print(f"⏱️  Duration: 2 years (~17,500 hours)")
    
    # Create data directory
    os.makedirs('data/historical', exist_ok=True)
    
    try:
        print("\n🔄 Fetching data from Binance...")
        
        # Binance can return max 1000 candles per request
        # For 2 years of hourly data = ~17,520 hours
        # We need ~18 requests
        
        all_candles = []
        current_date = start_date
        request_count = 0
        max_requests = 20  # Safety limit
        
        async with aiohttp.ClientSession() as session:
            while current_date < end_date and request_count < max_requests:
                request_count += 1
                
                # Calculate how many hours from current_date to end
                hours_left = (end_date - current_date).total_seconds() / 3600
                batch_hours = min(1000, int(hours_left))
                
                batch_end = current_date + timedelta(hours=batch_hours)
                
                print(f"  Request {request_count}: {current_date.strftime('%Y-%m-%d %H:%M')} -> {batch_end.strftime('%Y-%m-%d %H:%M')}")
                
                # Fetch candles for this batch
                url = f"https://api.binance.com/api/v3/klines"
                params = {
                    'symbol': 'BTCUSDT',
                    'interval': '1h',
                    'startTime': int(current_date.timestamp() * 1000),
                    'endTime': int(batch_end.timestamp() * 1000),
                    'limit': 1000
                }
                
                try:
                    async with session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=30)) as resp:
                        if resp.status == 200:
                            candles = await resp.json()
                            all_candles.extend(candles)
                            print(f"    ✅ Got {len(candles)} candles")
                        else:
                            print(f"    ⚠️  Status {resp.status}")
                except Exception as e:
                    print(f"    ❌ Error: {e}")
                
                current_date = batch_end
                await asyncio.sleep(0.5)  # Rate limit
        
        # Convert to DataFrame
        print(f"\n📊 Processing {len(all_candles)} candles...")
        
        df = pd.DataFrame(all_candles, columns=[
            'timestamp', 'open', 'high', 'low', 'close', 'volume',
            'close_time', 'quote_volume', 'trades', 'taker_buy_base', 'taker_buy_quote', 'ignore'
        ])
        
        # Convert timestamp to datetime
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        
        # Convert prices to float
        for col in ['open', 'high', 'low', 'close', 'volume']:
            df[col] = df[col].astype(float)
        
        # Remove duplicates
        df = df.drop_duplicates(subset=['timestamp']).sort_values('timestamp')
        
        print(f"✅ Total unique candles: {len(df)}")
        print(f"   Date range: {df['timestamp'].min()} to {df['timestamp'].max()}")
        
        # Save to CSV
        csv_path = 'data/historical/btc_usdt_2years.csv'
        df.to_csv(csv_path, index=False)
        print(f"\n💾 Saved to {csv_path}")
        
        # Also save to parquet for faster loading
        parquet_path = 'data/historical/btc_usdt_2years.parquet'
        df.to_parquet(parquet_path, index=False)
        print(f"💾 Saved to {parquet_path}")
        
        # Save summary
        print(f"\n📈 Data Summary:")
        print(f"   Open Price:  ${df['open'].iloc[0]:.2f}")
        print(f"   Close Price: ${df['close'].iloc[-1]:.2f}")
        print(f"   High:        ${df['high'].max():.2f}")
        print(f"   Low:         ${df['low'].min():.2f}")
        print(f"   Avg Volume:  {df['volume'].mean():.0f} BTC")
        
        return df
        
    except Exception as e:
        print(f"\n❌ Error downloading data: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == '__main__':
    asyncio.run(download_historical_data())
    print("\n✅ Data download complete!")
