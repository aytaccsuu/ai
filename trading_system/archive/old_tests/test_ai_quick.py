"""
Quick AI test - analyze 5 coins with Claude
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from main_autonomous_ai import AutonomousAITradingSystem, TradingConfig
import asyncio

async def main():
    print("="*80)
    print("CLAUDE AI TRADING TEST (5 coins)")
    print("="*80)

    config = TradingConfig(
        initial_capital_usd=10000.0,
        max_positions=2,
        high_priority_coins=5,  # Only 5 coins
        run_duration_days=0
    )

    system = AutonomousAITradingSystem(config)
    await system.initialize()

    print("\n>>> ANALYZING 5 COINS WITH CLAUDE AI <<<\n")
    await system.scan_cycle()

    print("\n" + "="*80)
    print("TEST COMPLETED")
    print("="*80)

if __name__ == "__main__":
    asyncio.run(main())
