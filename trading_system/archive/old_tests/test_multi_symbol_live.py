"""
MULTI-COIN LIVE TEST
Tests scanning all Binance coins
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import asyncio
from dotenv import load_dotenv
from core.multi_symbol_scanner import MultiSymbolScanner
from data_layer.market_collector import MarketDataCollector
from signal_layer.technical_engine import TechnicalEngine

# Load environment
load_dotenv('config/.env')

print("=" * 80)
print("MULTI-COIN LIVE TEST")
print("=" * 80)
print()


async def test_multi_symbol():
    """Multi-coin scanning test"""

    # Market collector
    market_collector = MarketDataCollector({
        'primary_source': 'binance',
        'max_latency_ms': 5000
    })

    # Technical engine
    tech_engine = TechnicalEngine({
        'rsi_period': 14,
        'ema_fast': 12,
        'ema_slow': 26
    })

    # Multi symbol scanner
    scanner = MultiSymbolScanner({
        'min_volume_24h_usd': 500000,  # Minimum 500K$ daily volume
        'max_spread_pct': 1.0,
        'excluded_symbols': ['UP', 'DOWN', 'BULL', 'BEAR']
    })

    print("[*] Initializing scanner...")
    await scanner.initialize()

    print(f"[OK] Found {len(scanner.symbols)} coins total")
    print()

    # Show priority groups
    priority_groups = {
        'high': [],
        'medium': [],
        'low': [],
        'very_low': []
    }

    for symbol_data in scanner.symbols:
        priority = symbol_data['priority']
        priority_groups[priority].append(symbol_data['symbol'])

    print("PRIORITY GROUPS:")
    print(f"  High (5 min)     : {len(priority_groups['high'])} coins")
    print(f"  Medium (15 min)  : {len(priority_groups['medium'])} coins")
    print(f"  Low (30 min)     : {len(priority_groups['low'])} coins")
    print(f"  Very Low (60 min): {len(priority_groups['very_low'])} coins")
    print()

    # Show first 10 high priority coins
    print("TOP 10 HIGH PRIORITY COINS:")
    for symbol in priority_groups['high'][:10]:
        print(f"  - {symbol}")
    print()

    # First scan loop - 30 seconds
    print("Starting first scan (30 seconds)...")
    print("-" * 80)

    scan_count = 0
    start_time = asyncio.get_event_loop().time()

    async for symbol_to_analyze in scanner.continuous_scan():
        elapsed = asyncio.get_event_loop().time() - start_time

        # Stop after 30 seconds
        if elapsed > 30:
            break

        scan_count += 1

        try:
            # Fetch market data
            market_data = await market_collector.get_market_data(symbol_to_analyze)

            if market_data:
                # Calculate technical indicators
                indicators = tech_engine.calculate_indicators(
                    market_data['price_history']
                )

                # Show results
                print(f"[{scan_count:3d}] {symbol_to_analyze:12s} | "
                      f"Price: ${market_data['current_price']:>10,.2f} | "
                      f"Volume: ${market_data.get('volume_24h', 0)/1_000_000:>8.2f}M | "
                      f"RSI: {indicators.get('rsi', 0):>5.1f} | "
                      f"Trend: {indicators.get('trend_direction', 'N/A')}")
            else:
                print(f"[{scan_count:3d}] {symbol_to_analyze:12s} | No data received")

        except Exception as e:
            print(f"[{scan_count:3d}] {symbol_to_analyze:12s} | ERROR: {str(e)[:50]}")

        # Rate limiting check
        rate_status = scanner.rate_limiter.get_status()

        # Show rate limit status every 5 scans
        if scan_count % 5 == 0:
            print(f"           Rate Limit: {rate_status['requests_current_minute']}/{rate_status['max_requests_per_minute']} req/min | "
                  f"{rate_status['weight_current_minute']}/{rate_status['max_weight_per_minute']} weight/min")

    print()
    print("-" * 80)

    # Summary statistics
    final_elapsed = asyncio.get_event_loop().time() - start_time
    rate_status = scanner.rate_limiter.get_status()

    print()
    print("TEST SUMMARY:")
    print(f"  Total time       : {final_elapsed:.1f} seconds")
    print(f"  Coins scanned    : {scan_count}")
    print(f"  Average speed    : {scan_count/final_elapsed:.1f} coins/second")
    print(f"  Total requests   : {rate_status['requests_current_minute']}")
    print(f"  Total weight     : {rate_status['weight_current_minute']}")
    print(f"  Rate limit hit   : {'NO [OK]' if rate_status['requests_current_minute'] < rate_status['max_requests_per_minute'] else 'YES [ERROR]'}")
    print()

    # Cleanup
    await market_collector.close()

    print("=" * 80)
    print("[OK] Test completed")
    print("=" * 80)


# Run test
if __name__ == "__main__":
    asyncio.run(test_multi_symbol())
