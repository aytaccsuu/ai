"""
Run trading system with dashboard
Starts FastAPI dashboard on port 8000 and trading system
"""

import asyncio
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import uvicorn
import threading

# Set working directory
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from main_full import FullTradingSystem
from monitoring.dashboard import app as dashboard_app

def run_dashboard():
    """Run FastAPI dashboard in a separate thread"""
    print("\n" + "="*80)
    print("🚀 DASHBOARD STARTING ON: http://localhost:8082")
    print("="*80 + "\n")
    uvicorn.run(dashboard_app, host="0.0.0.0", port=8082, log_level="info")

async def run_trading_system():
    """Run the trading system"""
    system = FullTradingSystem(paper_trading=True)
    await system.run_continuous('BTC/USDT', interval_minutes=15)

def main():
    """Start both dashboard and trading system"""
    print("\n" + "="*80)
    print("STARTING AI TRADING SYSTEM WITH DASHBOARD")
    print("="*80)
    
    # Start dashboard in separate thread
    dashboard_thread = threading.Thread(target=run_dashboard, daemon=True)
    dashboard_thread.start()
    
    # Give dashboard time to start
    import time
    time.sleep(2)
    
    # Run trading system in main thread
    try:
        asyncio.run(run_trading_system())
    except KeyboardInterrupt:
        print("\n\nShutting down...")
        sys.exit(0)

if __name__ == "__main__":
    main()
