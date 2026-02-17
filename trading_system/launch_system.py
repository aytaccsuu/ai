"""
OTONOM TRADING SISTEMI - PROFESYONEL DASHBOARD LAUNCHER
Dashboard + Trading System entegrasyonu
100 coin monitoring ile tam test ortamı
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import threading
import asyncio
import time
from datetime import datetime
import professional_dashboard_v2
from main_full_autonomous import FullAutonomousTradingSystem
import logging
import os
from dotenv import load_dotenv

load_dotenv("config/.env")

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class IntegratedSystem:
    """Dashboard + Trading System birleşik yönetim"""

    def __init__(self):
        self.dashboard_thread = None
        self.trading_system = None
        self.start_time = datetime.now()

    def update_dashboard_state(self, data: dict):
        """Trading sisteminden dashboard'a veri gönder"""
        try:
            # Update global dashboard state directly from module - ensures thread safety
            state = professional_dashboard_v2.system_state

            state['status'] = 'running'
            state['runtime_seconds'] = int((datetime.now() - self.start_time).total_seconds())
            state['balance_usd'] = data.get('balance_usd', 500.0)
            state['initial_capital'] = data.get('initial_capital', 500.0)
            state['portfolio_value'] = data.get('portfolio_value', 500.0)
            state['open_positions'] = data.get('open_positions', [])
            state['recent_trades'] = data.get('recent_trades', [])
            state['ai_decisions'] = data.get('ai_decisions', [])
            state['coins_analyzed'] = data.get('coins_analyzed', 0)
            state['active_ai_engine'] = data.get('active_ai_engine', 'local').lower()
            state['last_update'] = datetime.now().isoformat()

            # Update performance metrics
            perf_data = data.get('performance', {})
            if perf_data:
                state['performance']['total_trades'] = perf_data.get('total_trades', 0)
                state['performance']['winning_trades'] = perf_data.get('winning_trades', 0)
                state['performance']['losing_trades'] = perf_data.get('losing_trades', 0)
                state['performance']['win_rate'] = perf_data.get('win_rate', 0.0)
                state['performance']['total_pnl_usd'] = perf_data.get('total_pnl_usd', 0.0)
                state['performance']['best_trade'] = perf_data.get('best_trade', 0.0)
                state['performance']['worst_trade'] = perf_data.get('worst_trade', 0.0)

            state['top_performers'] = data.get('top_performers', [])

            # Update market overview
            market_data = data.get('market_overview', {})
            if market_data:
                state['market_overview']['total_coins'] = market_data.get('total_coins', 100)
                state['market_overview']['coins_up'] = market_data.get('coins_up', 0)
                state['market_overview']['coins_down'] = market_data.get('coins_down', 0)
                state['market_overview']['avg_change_24h'] = market_data.get('avg_change_24h', 0.0)

            logger.info(f"✅ Dashboard updated - AI: {state['active_ai_engine']} ({len(state['ai_decisions'])} decisions), Positions: {len(state['open_positions'])}, Trades: {len(state['recent_trades'])}, Balance: ${state['balance_usd']:,.2f}")
        except Exception as e:
            logger.error(f"Dashboard update error: {e}", exc_info=True)

    def start_dashboard(self):
        """Dashboard server'ı başlat"""
        logger.info("Starting dashboard on http://localhost:5009")
        professional_dashboard_v2.run_dashboard(port=5009)

    async def start_trading_system(self):
        """Trading sistemini başlat"""
        logger.info("Starting autonomous trading system...")

        # Initialize system with PROFESSIONAL MODE
        self.trading_system = FullAutonomousTradingSystem(
            initial_capital=float(os.getenv('INITIAL_CAPITAL', 500.0)),
            max_positions=15,    # Balanced positions
            scan_interval_minutes=2.0,  # 2 minutes for more stable analysis
            run_duration_days=21,
            num_coins_to_monitor=100,
            min_confidence=0.85, # YÜKSEK - Güçlü sinyaller (0.85+)
            dashboard_callback=self.update_dashboard_state
        )

        logger.info("System configured for 100 coin monitoring with real-time dashboard")

        # Start trading loop
        await self.trading_system.run()

    def run(self):
        """Her iki sistemi de başlat"""
        print("=" * 80)
        print(" OTONOM TRADING SISTEMI - PROFESYONEL DASHBOARD ".center(80, "="))
        print("=" * 80)
        print()
        print("  Dashboard URL: http://localhost:5009")
        print("  Trading System: Full Autonomous Mode")
        print("  Monitoring: Top 100 Coins")
        print("  Mode: PAPER TRADING (Test)")
        print()
        print("  Durdurmak için: Ctrl + C")
        print()
        print("=" * 80)
        print()

        # Start dashboard in separate thread
        self.dashboard_thread = threading.Thread(
            target=self.start_dashboard,
            daemon=True
        )
        self.dashboard_thread.start()

        # Wait for dashboard to start
        time.sleep(2)
        logger.info("Dashboard started successfully")

        # Start trading system in main thread
        try:
            asyncio.run(self.start_trading_system())
        except KeyboardInterrupt:
            logger.info("System shutdown requested by user")
            print("\n" + "=" * 80)
            print(" SISTEM DURDURULDU ".center(80, "="))
            print("=" * 80)
        except Exception as e:
            logger.error(f"System error: {e}")
            print(f"\nSistem hatası: {e}")


if __name__ == '__main__':
    system = IntegratedSystem()
    system.run()
