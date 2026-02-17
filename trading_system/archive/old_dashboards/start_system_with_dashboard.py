"""
Start Trading System with Dashboard
Runs both the trading system and monitoring dashboard
"""

import asyncio
import threading
import time
import sys
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import uvicorn
from monitoring.dashboard import app as dashboard_app
from main import TradingSystem


def run_dashboard():
    """Run dashboard server in background thread"""
    print("\n" + "="*80)
    print("🚀 DASHBOARD STARTING ON: http://localhost:8082")
    print("="*80 + "\n")
    
    # Auto-open browser after 3 seconds
    def open_browser():
        time.sleep(3)
        webbrowser.open('http://localhost:8082')
    
    browser_thread = threading.Thread(target=open_browser, daemon=True)
    browser_thread.start()
    
    # Start dashboard server
    uvicorn.run(dashboard_app, host="0.0.0.0", port=8082, log_level="warning")


async def run_trading_system():
    """Run the trading system continuously"""
    system = TradingSystem(config_dir='config')
    
    # Run continuous trading - 15 minute intervals
    await system.run_continuous('BTC/USDT', interval_minutes=15)


def main():
    """Main entry point"""
    print("\n" + "="*80)
    print("🤖 AI TRADING SYSTEM WITH DASHBOARD")
    print("="*80)
    print("📊 Dashboard: http://localhost:8082")
    print("⏱️  Trading Cycle: Every 15 minutes")
    print("💰 Mode: Paper Trading (No real money)")
    print("="*80 + "\n")
    
    # Start dashboard in background thread
    dashboard_thread = threading.Thread(target=run_dashboard, daemon=True)
    dashboard_thread.start()
    
    # Give dashboard time to start
    time.sleep(2)
    
    # Run trading system in main thread
    try:
        asyncio.run(run_trading_system())
    except KeyboardInterrupt:
        print("\n\n⏹️  Shutting down gracefully...")
        print("✅ System stopped")
        sys.exit(0)


if __name__ == "__main__":
    main()
