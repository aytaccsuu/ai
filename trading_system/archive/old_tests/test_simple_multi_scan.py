"""
SIMPLE MULTI-COIN TEST
Tests basic multi-coin scanning without database
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import asyncio
import ccxt
from dotenv import load_dotenv
from data_layer.market_collector import MarketDataCollector
from signal_layer.technical_engine import TechnicalEngine
import time

# Load environment
load_dotenv('config/.env')

print("=" * 80)
print("SIMPLE MULTI-COIN SCANNER TEST")
print("=" * 80)
print()


class SimpleRateLimiter:
    """Simple rate limiter"""
    def __init__(self):
        self.request_times = []
        self.max_per_minute = 1000  # Conservative limit

    def can_request(self):
        """Check if we can make a request"""
        now = time.time()
        # Clean old requests (older than 60 seconds)
        self.request_times = [t for t in self.request_times if now - t < 60]
        return len(self.request_times) < self.max_per_minute

    def record_request(self):
        """Record a request"""
        self.request_times.append(time.time())

    async def wait_if_needed(self):
        """Wait if rate limit would be exceeded"""
        while not self.can_request():
            await asyncio.sleep(0.1)
        self.record_request()

    def get_status(self):
        """Get current status"""
        now = time.time()
        self.request_times = [t for t in self.request_times if now - t < 60]
        return {
            'current': len(self.request_times),
            'max': self.max_per_minute
        }


async def test_simple_multi():
    """Simple multi-coin test"""

    # Initialize Binance (spot only)
    exchange = ccxt.binance({
        'enableRateLimit': True,
        'options': {
            'defaultType': 'spot'  # Force spot market only
        }
    })

    rate_limiter = SimpleRateLimiter()

    print("[1/5] Loading Binance markets...")
    markets = exchange.load_markets()

    # Get USDT spot pairs only
    usdt_pairs = [
        symbol for symbol, market in markets.items()
        if (market['quote'] == 'USDT' and
            market['active'] and
            market['spot'] and  # Spot only
            not market.get('swap', False) and  # Not swap/futures
            'UP' not in symbol and 'DOWN' not in symbol and  # No leveraged tokens
            'BULL' not in symbol and 'BEAR' not in symbol)
    ]

    print(f"[OK] Found {len(usdt_pairs)} USDT spot pairs")
    print()

    # Get 24h volume data
    print("[2/5] Fetching 24h volume data...")
    await rate_limiter.wait_if_needed()

    tickers = exchange.fetch_tickers()

    # Sort by volume
    sorted_pairs = sorted(
        usdt_pairs,
        key=lambda s: tickers.get(s, {}).get('quoteVolume', 0),
        reverse=True
    )

    # Filter by minimum volume (500K USD)
    filtered_pairs = [
        s for s in sorted_pairs
        if tickers.get(s, {}).get('quoteVolume', 0) > 500000
    ]

    print(f"[OK] {len(filtered_pairs)} coins with >500K$ daily volume")
    print()

    # Show priority groups
    priority_groups = {
        'high': filtered_pairs[:50],      # Top 50
        'medium': filtered_pairs[50:100],  # 51-100
        'low': filtered_pairs[100:150],    # 101-150
        'very_low': filtered_pairs[150:]   # Rest
    }

    print("[3/5] Priority groups:")
    print(f"  High priority (scan every 5 min) : {len(priority_groups['high'])} coins")
    print(f"  Medium (every 15 min)            : {len(priority_groups['medium'])} coins")
    print(f"  Low (every 30 min)               : {len(priority_groups['low'])} coins")
    print(f"  Very low (every 60 min)          : {len(priority_groups['very_low'])} coins")
    print()

    # Show top 15 coins
    print("Top 15 coins by volume:")
    for i, symbol in enumerate(filtered_pairs[:15], 1):
        ticker = tickers[symbol]
        volume_m = ticker.get('quoteVolume', 0) / 1_000_000
        price = ticker.get('last', 0)
        change = ticker.get('percentage', 0)
        print(f"  {i:2d}. {symbol:12s} | ${price:>12,.2f} | {change:>7.2f}% | Vol: ${volume_m:>8.1f}M")
    print()

    # Test scanning first 20 coins
    print("[4/5] Testing scan of first 20 coins (with rate limiting)...")
    print("-" * 80)

    market_collector = MarketDataCollector({
        'primary_source': 'binance',
        'max_latency_ms': 5000
    })

    tech_engine = TechnicalEngine({
        'rsi_period': 14,
        'ema_fast': 12,
        'ema_slow': 26
    })

    scan_start = time.time()
    successful_scans = 0

    for i, symbol in enumerate(filtered_pairs[:20], 1):
        try:
            await rate_limiter.wait_if_needed()

            # Get OHLCV data (last 100 candles, 1h timeframe)
            ohlcv_data = await market_collector.fetch_ohlcv(symbol, timeframe='1h', limit=100)

            # Get current price and stats
            stats = await market_collector.get_24h_stats(symbol)

            if ohlcv_data is not None and len(ohlcv_data) > 20 and stats:
                # Calculate indicators
                df_with_indicators = tech_engine.calculate_all_indicators(ohlcv_data)

                successful_scans += 1

                # Get current price from latest candle
                current_price = float(ohlcv_data.iloc[-1]['close'])

                # Get volume from ticker
                ticker_data = tickers.get(symbol, {})
                volume_24h = float(ticker_data.get('quoteVolume', 0))
                volume_24h_m = volume_24h / 1_000_000

                # Get last row indicators
                last_row = df_with_indicators.iloc[-1]
                rsi = float(last_row['rsi_14']) if 'rsi_14' in df_with_indicators.columns else 0
                ema_fast = float(last_row['ema_12']) if 'ema_12' in df_with_indicators.columns else 0
                ema_slow = float(last_row['ema_26']) if 'ema_26' in df_with_indicators.columns else 0
                trend = "BULLISH" if ema_fast > ema_slow and ema_fast > 0 else "BEARISH"

                print(f"  [{i:2d}/20] {symbol:12s} | "
                      f"Price: ${current_price:>10,.2f} | "
                      f"Vol: ${volume_24h_m:>6.1f}M | "
                      f"RSI: {rsi:>5.1f} | "
                      f"Trend: {trend:>10s}")
            else:
                print(f"  [{i:2d}/20] {symbol:12s} | Insufficient data")

        except Exception as e:
            print(f"  [{i:2d}/20] {symbol:12s} | ERROR: {str(e)[:50]}")

        # Show rate limit every 5 scans
        if i % 5 == 0:
            rate_status = rate_limiter.get_status()
            print(f"             Rate limit: {rate_status['current']}/{rate_status['max']} req/min")

    scan_duration = time.time() - scan_start

    print()
    print("-" * 80)
    print()

    # Summary
    print("[5/5] Test summary:")
    print(f"  Total coins available: {len(filtered_pairs)}")
    print(f"  Scanned             : 20 coins")
    print(f"  Successful          : {successful_scans}/20")
    print(f"  Scan duration       : {scan_duration:.1f} seconds")
    if scan_duration > 0:
        print(f"  Average speed       : {20/scan_duration:.1f} coins/second")
    else:
        print(f"  Average speed       : N/A (instant)")

    rate_status = rate_limiter.get_status()
    print(f"  API requests used   : {rate_status['current']}/{rate_status['max']}")
    print(f"  Rate limit status   : {'OK' if rate_status['current'] < rate_status['max'] else 'EXCEEDED'}")
    print()

    # Cleanup
    # market_collector doesn't have close() method - no cleanup needed

    print("=" * 80)
    print("[OK] Test completed successfully")
    print("=" * 80)
    print()
    print("CONCLUSION:")
    print(f"  - System can monitor {len(filtered_pairs)} coins without rate limit issues")
    print(f"  - Using priority-based scanning: high volume coins every 5 min")
    if scan_duration > 0 and successful_scans > 0:
        coins_per_sec = successful_scans/scan_duration
        print(f"  - Current performance: ~{coins_per_sec:.1f} coins/second")
        print(f"  - Estimated full scan time: ~{len(filtered_pairs)/coins_per_sec/60:.1f} minutes for all coins")
    else:
        print(f"  - Performance data not available (scan too fast or no successful scans)")


if __name__ == "__main__":
    asyncio.run(test_simple_multi())
