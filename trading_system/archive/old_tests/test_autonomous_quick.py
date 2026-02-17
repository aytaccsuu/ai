"""
Quick test of autonomous system (30 seconds)
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from main_autonomous import AutonomousTradingSystem, TradingConfig
import asyncio

async def main():
    print("="*80)
    print("QUICK AUTONOMOUS SYSTEM TEST (30 seconds)")
    print("="*80)

    config = TradingConfig(
        initial_capital_usd=10000.0,
        max_positions=2,
        scan_interval_seconds=15,  # 15 seconds between scans
        high_priority_coins=10,  # Only top 10 coins
        run_duration_days=0  # Will stop after 30 seconds manually
    )

    system = AutonomousTradingSystem(config)
    await system.initialize()

    # Run 2 cycles (30 seconds total)
    for cycle in range(2):
        print(f"\n>>> CYCLE #{cycle+1} <<<\n")
        await system.scan_and_trade_cycle()

        if cycle < 1:
            print(f"\nWaiting 15 seconds...")
            await asyncio.sleep(15)

    print("\n" + "="*80)
    print("TEST COMPLETED")
    print("="*80)
    await system.print_status()

if __name__ == "__main__":
    asyncio.run(main())
