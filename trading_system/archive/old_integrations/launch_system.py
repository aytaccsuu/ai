#!/usr/bin/env python3
"""
Complete AI Trading System Launcher - Multi-Coin with Multiple Strategies
Starts both the analyzer and dashboard together
"""

import subprocess
import time
import sys
import os
import webbrowser
from pathlib import Path

def main():
    """Launch complete trading system"""
    
    print("\n" + "="*80)
    print("🚀 MULTI-COIN AI TRADING SYSTEM LAUNCHER")
    print("="*80)
    print("\nStarting 5-coin analysis with 5 independent strategies...\n")
    
    # Get the directory of this script
    script_dir = Path(__file__).parent.absolute()
    os.chdir(script_dir)
    
    # Set environment
    os.environ['PYTHONIOENCODING'] = 'utf-8'
    
    try:
        # Start multi-coin analyzer
        print("[1/2] Starting Multi-Coin Analyzer...")
        analyzer_process = subprocess.Popen(
            [sys.executable, 'multi_coin_analyzer.py'],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1
        )
        print("✅ Multi-Coin Analyzer started (PID: {})".format(analyzer_process.pid))
        
        # Wait for analyzer to initialize
        time.sleep(3)
        
        # Start dashboard
        print("\n[2/2] Starting Advanced Dashboard...")
        dashboard_process = subprocess.Popen(
            [sys.executable, 'advanced_dashboard.py'],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1
        )
        print("✅ Advanced Dashboard started (PID: {})".format(dashboard_process.pid))
        
        # Wait for dashboard to be ready
        time.sleep(2)
        
        # Open browser
        print("\n[3/3] Opening Dashboard in browser...")
        try:
            webbrowser.open('http://localhost:8080')
            print("✅ Dashboard opened at http://localhost:8080")
        except Exception as e:
            print(f"⚠️  Could not open browser automatically: {e}")
            print("   Please visit: http://localhost:8080")
        
        print("\n" + "="*80)
        print("✅ SYSTEM FULLY OPERATIONAL")
        print("="*80)
        print("\n📊 System Status:")
        print("   ├─ Multi-Coin Analyzer: RUNNING")
        print("   │  └─ Analyzing: BTC, ETH, BNB, SOL, XRP")
        print("   │  └─ Strategies: MACD, RSI, Bollinger Bands, MA Crossover, Stochastic")
        print("   │  └─ Interval: 15 minutes")
        print("   │")
        print("   └─ Advanced Dashboard: RUNNING")
        print("      └─ URL: http://localhost:8080")
        print("      └─ Displays: All coins, strategies, trades, performance metrics")
        print("\n💼 Trading Configuration:")
        print("   ├─ Total Capital: $5,000")
        print("   ├─ Per Coin Capital: $1,000")
        print("   ├─ Trading Mode: PAPER (No Real Money)")
        print("   └─ Trade Minimum Interval: 15 minutes")
        print("\n📈 Next Analysis: In 15 minutes")
        print("🔔 Press CTRL+C in any terminal to stop the system")
        print("="*80 + "\n")
        
        # Wait for processes
        while True:
            # Check if processes are still running
            if analyzer_process.poll() is not None:
                print("❌ Analyzer process stopped")
                break
            if dashboard_process.poll() is not None:
                print("❌ Dashboard process stopped")
                break
            time.sleep(1)
    
    except KeyboardInterrupt:
        print("\n\n⏹️  Shutting down system...")
        analyzer_process.terminate()
        dashboard_process.terminate()
        time.sleep(1)
        analyzer_process.kill()
        dashboard_process.kill()
        print("✅ System stopped")
        sys.exit(0)
    
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
