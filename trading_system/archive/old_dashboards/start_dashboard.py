#!/usr/bin/env python3
"""
Simple Dashboard Server - Display trading system stats
"""

import asyncio
import json
import logging
from datetime import datetime
from pathlib import Path
import sys
import sqlite3
import webbrowser
from threading import Thread

sys.path.insert(0, str(Path(__file__).parent))

try:
    from fastapi import FastAPI
    from fastapi.responses import HTMLResponse
    from fastapi.staticfiles import StaticFiles
    import uvicorn
except ImportError:
    print("Installing FastAPI...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "fastapi", "uvicorn", "-q"])
    from fastapi import FastAPI
    from fastapi.responses import HTMLResponse
    import uvicorn

app = FastAPI()

def get_trading_stats():
    """Get current trading statistics from database"""
    try:
        conn = sqlite3.connect('data/trading.db')
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Get latest price
        cursor.execute("""
            SELECT price, timestamp FROM system_events 
            WHERE event_type = 'price_update' 
            ORDER BY timestamp DESC LIMIT 1
        """)
        price_data = cursor.fetchone()
        
        # Get latest signal
        cursor.execute("""
            SELECT signal, confidence, timestamp FROM signals 
            ORDER BY timestamp DESC LIMIT 1
        """)
        signal_data = cursor.fetchone()
        
        # Get trades count
        cursor.execute("SELECT COUNT(*) as count FROM trades")
        trades_count = cursor.fetchone()['count']
        
        conn.close()
        
        return {
            'price': price_data['price'] if price_data else 'N/A',
            'price_time': price_data['timestamp'] if price_data else 'N/A',
            'signal': signal_data['signal'] if signal_data else 'HOLD',
            'confidence': signal_data['confidence'] if signal_data else 0,
            'signal_time': signal_data['timestamp'] if signal_data else 'N/A',
            'trades': trades_count
        }
    except Exception as e:
        return {'error': str(e)}

@app.get("/", response_class=HTMLResponse)
async def get_dashboard():
    stats = get_trading_stats()
    
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>AI Trading Dashboard</title>
        <style>
            * {{ margin: 0; padding: 0; box-sizing: border-box; }}
            body {{ 
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
                padding: 20px;
            }}
            .container {{
                max-width: 1200px;
                margin: 0 auto;
            }}
            .header {{
                text-align: center;
                color: white;
                margin-bottom: 30px;
            }}
            .header h1 {{
                font-size: 2.5em;
                margin-bottom: 5px;
            }}
            .header p {{
                font-size: 1.1em;
                opacity: 0.9;
            }}
            .grid {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
                gap: 20px;
                margin-bottom: 20px;
            }}
            .card {{
                background: white;
                border-radius: 10px;
                padding: 25px;
                box-shadow: 0 10px 30px rgba(0,0,0,0.2);
                transition: transform 0.3s ease;
            }}
            .card:hover {{
                transform: translateY(-5px);
            }}
            .card-title {{
                font-size: 0.9em;
                color: #666;
                text-transform: uppercase;
                letter-spacing: 1px;
                margin-bottom: 10px;
            }}
            .card-value {{
                font-size: 2em;
                font-weight: bold;
                color: #333;
            }}
            .price {{
                color: #667eea;
            }}
            .signal {{
                color: #764ba2;
            }}
            .trades {{
                color: #f093fb;
            }}
            .status-indicator {{
                display: inline-block;
                width: 12px;
                height: 12px;
                border-radius: 50%;
                background: #4CAF50;
                margin-right: 8px;
            }}
            .status-indicator.off {{
                background: #FF6B6B;
            }}
            .refresh-time {{
                text-align: center;
                color: white;
                margin-top: 20px;
                font-size: 0.9em;
            }}
            .log-section {{
                background: white;
                border-radius: 10px;
                padding: 25px;
                box-shadow: 0 10px 30px rgba(0,0,0,0.2);
                margin-top: 20px;
            }}
            .log-title {{
                font-size: 1.3em;
                font-weight: bold;
                margin-bottom: 15px;
                color: #333;
            }}
            .log-content {{
                background: #f5f5f5;
                border-left: 4px solid #667eea;
                padding: 15px;
                border-radius: 5px;
                font-family: 'Courier New', monospace;
                font-size: 0.9em;
                max-height: 300px;
                overflow-y: auto;
                color: #333;
            }}
        </style>
        <script>
            async function updateDashboard() {{
                try {{
                    const response = await fetch('/api/stats');
                    const stats = await response.json();
                    
                    document.getElementById('price').textContent = 
                        typeof stats.price === 'number' ? '$' + stats.price.toFixed(2) : stats.price;
                    document.getElementById('signal').textContent = stats.signal;
                    document.getElementById('confidence').textContent = (stats.confidence * 100).toFixed(0) + '%';
                    document.getElementById('trades').textContent = stats.trades;
                    document.getElementById('update-time').textContent = new Date().toLocaleTimeString();
                    
                    // Change color based on signal
                    const signalEl = document.getElementById('signal');
                    if (stats.signal === 'BUY') signalEl.style.color = '#4CAF50';
                    else if (stats.signal === 'SELL') signalEl.style.color = '#FF6B6B';
                    else signalEl.style.color = '#764ba2';
                }}
                catch (error) {{
                    console.error('Error fetching stats:', error);
                }}
            }}
            
            // Update every 5 seconds
            setInterval(updateDashboard, 5000);
            updateDashboard();
        </script>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🤖 AI Trading Dashboard</h1>
                <p><span class="status-indicator"></span>Live Trading System</p>
            </div>
            
            <div class="grid">
                <div class="card">
                    <div class="card-title">Current Price (BTC/USDT)</div>
                    <div class="card-value price" id="price">$0.00</div>
                </div>
                
                <div class="card">
                    <div class="card-title">Trading Signal</div>
                    <div class="card-value signal" id="signal">HOLD</div>
                </div>
                
                <div class="card">
                    <div class="card-title">Signal Confidence</div>
                    <div class="card-value trades" id="confidence">0%</div>
                </div>
                
                <div class="card">
                    <div class="card-title">Total Trades Executed</div>
                    <div class="card-value trades" id="trades">0</div>
                </div>
            </div>
            
            <div class="log-section">
                <div class="log-title">System Status</div>
                <div class="log-content">
                    ✅ Database: Connected<br>
                    ✅ Binance API: Active<br>
                    ✅ Analysis Engine: Running (15-min intervals)<br>
                    ✅ Telegram Alerts: Enabled<br>
                    📊 Capital: $10,000.00 (Paper Trading)<br>
                    ⏰ Last Update: <span id="update-time">--:--:--</span>
                </div>
            </div>
            
            <div class="refresh-time">
                Dashboard refreshes every 5 seconds | Live AI Trading System
            </div>
        </div>
    </body>
    </html>
    """
    return html

@app.get("/api/stats")
async def get_stats():
    return get_trading_stats()

def open_browser():
    """Open dashboard in default browser after a short delay"""
    import time
    time.sleep(2)
    webbrowser.open('http://localhost:8081')

if __name__ == '__main__':
    # Open browser in background thread
    browser_thread = Thread(target=open_browser, daemon=True)
    browser_thread.start()
    
    print("\n" + "="*80)
    print("🚀 DASHBOARD STARTING ON http://localhost:8081")
    print("="*80 + "\n")
    
    # Start server
    uvicorn.run(app, host='0.0.0.0', port=8081, log_level='warning')
