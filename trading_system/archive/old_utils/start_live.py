#!/usr/bin/env python3
"""
Live Trading System Launcher
Starts dashboard and live trading with Binance data
"""

import asyncio
import subprocess
import time
import logging
import sys
import webbrowser
from pathlib import Path
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/launcher.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def print_header():
    """Print system header"""
    print("\n" + "=" * 80)
    print("🚀 AI TRADING SYSTEM - LIVE MODE")
    print("=" * 80)
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80 + "\n")

def print_status():
    """Print system status"""
    print("\n" + "=" * 80)
    print("📊 SYSTEM STATUS")
    print("=" * 80)
    print("✅ Components Starting:")
    print("   [1] Dashboard Server (FastAPI)")
    print("   [2] Live Trading Engine (AI)")
    print("   [3] Real-time Price Tracker (Binance)")
    print("   [4] Technical Analysis")
    print("")
    print("📋 Configuration:")
    print("   • Symbol: BTC/USDT")
    print("   • Analysis Interval: 15 minutes")
    print("   • Trade Execution: Every 15 minutes (if signal)")
    print("   • Capital: $10,000 (paper trading)")
    print("")
    print("🔗 Access Points:")
    print("   • Dashboard: http://localhost:8080")
    print("   • Trading Logs: logs/live_trading.log")
    print("   • System Logs: logs/launcher.log")
    print("")
    print("=" * 80 + "\n")

def start_dashboard():
    """Start dashboard server"""
    logger.info("Starting Dashboard Server...")
    try:
        # This will start the dashboard in background
        proc = subprocess.Popen(
            [sys.executable, "run_with_dashboard.py"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        logger.info(f"✅ Dashboard started (PID: {proc.pid})")
        return proc
    except Exception as e:
        logger.error(f"❌ Failed to start dashboard: {e}")
        return None

def start_trading():
    """Start live trading system"""
    logger.info("Starting Live Trading System...")
    try:
        # This will run the trading system
        return subprocess.Popen(
            [sys.executable, "live_trading_system.py"],
            stdout=sys.stdout,
            stderr=sys.stderr
        )
    except Exception as e:
        logger.error(f"❌ Failed to start trading: {e}")
        return None

async def main():
    """Main launcher"""
    # Create logs directory
    Path("logs").mkdir(exist_ok=True)
    
    print_header()
    print_status()
    
    logger.info("=" * 80)
    logger.info("🚀 INITIALIZING SYSTEM")
    logger.info("=" * 80)
    
    # Start dashboard in background
    logger.info("\n[1/2] Starting Dashboard Server...")
    dashboard_proc = start_dashboard()
    time.sleep(3)  # Wait for dashboard to start
    
    # Open dashboard in browser
    try:
        logger.info("Opening dashboard in browser...")
        webbrowser.open("http://localhost:8080")
    except Exception as e:
        logger.warning(f"Could not open browser: {e}")
    
    print("\n" + "=" * 80)
    print("✅ SYSTEM INITIALIZED")
    print("=" * 80)
    print("\n📊 Dashboard: http://localhost:8080")
    print("🤖 AI Trading: Starting live analysis...")
    print("\nPress CTRL+C to stop all systems\n")
    print("=" * 80 + "\n")
    
    # Start live trading (this blocks)
    logger.info("\n[2/2] Starting Live Trading System...")
    
    try:
        await start_live_trading()
    except KeyboardInterrupt:
        logger.info("\n\n⏹️ Shutting down...")
        if dashboard_proc:
            dashboard_proc.terminate()
            dashboard_proc.wait(timeout=5)
        logger.info("✅ All systems stopped")

async def start_live_trading():
    """Start trading system"""
    try:
        # Import and run the trading system
        from live_trading_system import LiveTradingAI
        
        trading = LiveTradingAI(symbol='BTCUSDT', initial_capital=10000)
        await trading.run_continuous(interval_minutes=15)
    
    except ImportError:
        logger.error("❌ Could not import trading system")
    except Exception as e:
        logger.error(f"❌ Error running trading: {e}", exc_info=True)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n" + "=" * 80)
        print("⏹️ SYSTEM STOPPED")
        print("=" * 80)
