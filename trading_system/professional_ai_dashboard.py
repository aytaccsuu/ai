#!/usr/bin/env python3
"""
Profesyonel AI Trading Dashboard
Modern, agresif tasarım - Gerçek Binance verileri
"""

from fastapi import FastAPI, WebSocket
from fastapi.responses import HTMLResponse
import sqlite3
import json
from datetime import datetime
import uvicorn

app = FastAPI()

def get_dashboard_data():
    """Dashboard verileri"""
    try:
        conn = sqlite3.connect('data/trading.db')
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Hesap bilgileri
        cursor.execute("""
            SELECT balance, equity FROM account_balance 
            ORDER BY timestamp DESC LIMIT 1
        """)
        account = cursor.fetchone()
        
        # Açık pozisyonlar
        cursor.execute("""
            SELECT * FROM active_positions 
            ORDER BY opened_at DESC
        """)
        open_positions = [dict(row) for row in cursor.fetchall()]
        
        # Kapalı işlemler
        cursor.execute("""
            SELECT * FROM trades 
            WHERE status = 'CLOSED'
            ORDER BY closed_at DESC LIMIT 20
        """)
        closed_trades = [dict(row) for row in cursor.fetchall()]
        
        # Canlı fiyatlar
        cursor.execute("""
            SELECT DISTINCT ON (symbol) * FROM live_prices 
            ORDER BY symbol, timestamp DESC
            LIMIT 20
        """)
        live_prices = [dict(row) for row in cursor.fetchall()]
        
        conn.close()
        
        return {
            'account': dict(account) if account else {'balance': 10000, 'equity': 10000},
            'open_positions': open_positions,
            'closed_trades': closed_trades,
            'live_prices': live_prices
        }
    except Exception as e:
        return {
            'account': {'balance': 10000, 'equity': 10000},
            'open_positions': [],
            'closed_trades': [],
            'live_prices': []
        }

@app.get("/", response_class=HTMLResponse)
async def get_dashboard():
    """Profesyonel dashboard HTML"""
    
    html = """
    <!DOCTYPE html>
    <html lang="tr">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>🤖 AI Trading Pro - Live Dashboard</title>
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            
            body {
                font-family: 'Inter', 'Segoe UI', sans-serif;
                background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
                min-height: 100vh;
                color: #fff;
                padding: 20px;
            }
            
            .container {
                max-width: 1800px;
                margin: 0 auto;
            }
            
            /* Header */
            .header {
                background: rgba(255,255,255,0.05);
                backdrop-filter: blur(20px);
                border: 1px solid rgba(255,255,255,0.1);
                border-radius: 20px;
                padding: 30px;
                margin-bottom: 30px;
                box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            }
            
            .header h1 {
                font-size: 2.5em;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
                margin-bottom: 10px;
                font-weight: 900;
            }
            
            .header-stats {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                gap: 20px;
                margin-top: 20px;
            }
            
            .stat-box {
                background: linear-gradient(135deg, rgba(102,126,234,0.1) 0%, rgba(118,75,162,0.1) 100%);
                border: 1px solid rgba(255,255,255,0.1);
                border-radius: 15px;
                padding: 20px;
                text-align: center;
            }
            
            .stat-label {
                font-size: 0.85em;
                color: rgba(255,255,255,0.6);
                text-transform: uppercase;
                letter-spacing: 1px;
                margin-bottom: 10px;
            }
            
            .stat-value {
                font-size: 2em;
                font-weight: 900;
                background: linear-gradient(135deg, #00f260 0%, #0575e6 100%);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
            }
            
            .stat-value.negative {
                background: linear-gradient(135deg, #ff6b6b 0%, #ee5a6f 100%);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
            }
            
            /* Grid Layout */
            .grid-2 {
                display: grid;
                grid-template-columns: 1fr 1fr;
                gap: 30px;
                margin-bottom: 30px;
            }
            
            /* Cards */
            .card {
                background: rgba(255,255,255,0.05);
                backdrop-filter: blur(20px);
                border: 1px solid rgba(255,255,255,0.1);
                border-radius: 20px;
                padding: 30px;
                box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            }
            
            .card-title {
                font-size: 1.5em;
                font-weight: 700;
                margin-bottom: 20px;
                display: flex;
                align-items: center;
                gap: 10px;
            }
            
            .card-title .icon {
                font-size: 1.2em;
            }
            
            /* Table */
            .table {
                width: 100%;
                border-collapse: collapse;
            }
            
            .table thead {
                background: rgba(255,255,255,0.05);
            }
            
            .table th {
                padding: 15px;
                text-align: left;
                font-weight: 600;
                font-size: 0.85em;
                text-transform: uppercase;
                letter-spacing: 1px;
                color: rgba(255,255,255,0.7);
                border-bottom: 2px solid rgba(255,255,255,0.1);
            }
            
            .table td {
                padding: 15px;
                border-bottom: 1px solid rgba(255,255,255,0.05);
            }
            
            .table tbody tr {
                transition: all 0.3s ease;
            }
            
            .table tbody tr:hover {
                background: rgba(255,255,255,0.03);
                transform: translateX(5px);
            }
            
            /* Badges */
            .badge {
                display: inline-block;
                padding: 6px 12px;
                border-radius: 20px;
                font-size: 0.75em;
                font-weight: 700;
                text-transform: uppercase;
                letter-spacing: 0.5px;
            }
            
            .badge-buy {
                background: linear-gradient(135deg, #00f260 0%, #0575e6 100%);
                color: #fff;
            }
            
            .badge-sell {
                background: linear-gradient(135deg, #ff6b6b 0%, #ee5a6f 100%);
                color: #fff;
            }
            
            .badge-open {
                background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
                color: #fff;
            }
            
            .badge-closed {
                background: rgba(255,255,255,0.1);
                color: rgba(255,255,255,0.7);
            }
            
            /* Price */
            .price-up {
                color: #00f260;
                font-weight: 700;
            }
            
            .price-down {
                color: #ff6b6b;
                font-weight: 700;
            }
            
            /* Live Indicator */
            .live-indicator {
                display: inline-flex;
                align-items: center;
                gap: 8px;
                padding: 8px 16px;
                background: rgba(0,242,96,0.1);
                border: 1px solid rgba(0,242,96,0.3);
                border-radius: 20px;
                font-size: 0.85em;
                font-weight: 600;
            }
            
            .live-dot {
                width: 8px;
                height: 8px;
                background: #00f260;
                border-radius: 50%;
                animation: pulse 2s infinite;
            }
            
            @keyframes pulse {
                0%, 100% { opacity: 1; transform: scale(1); }
                50% { opacity: 0.5; transform: scale(1.2); }
            }
            
            /* Scrollbar */
            ::-webkit-scrollbar {
                width: 8px;
                height: 8px;
            }
            
            ::-webkit-scrollbar-track {
                background: rgba(255,255,255,0.05);
            }
            
            ::-webkit-scrollbar-thumb {
                background: rgba(255,255,255,0.2);
                border-radius: 4px;
            }
            
            ::-webkit-scrollbar-thumb:hover {
                background: rgba(255,255,255,0.3);
            }
            
            /* Responsive */
            @media (max-width: 1200px) {
                .grid-2 {
                    grid-template-columns: 1fr;
                }
            }
            
            /* Animation */
            .fade-in {
                animation: fadeIn 0.5s ease-in;
            }
            
            @keyframes fadeIn {
                from { opacity: 0; transform: translateY(20px); }
                to { opacity: 1; transform: translateY(0); }
            }
        </style>
    </head>
    <body>
        <div class="container">
            <!-- Header -->
            <div class="header fade-in">
                <h1>🤖 AI TRADING PRO</h1>
                <div class="live-indicator">
                    <div class="live-dot"></div>
                    LIVE - Binance Real-Time Data
                </div>
                
                <div class="header-stats">
                    <div class="stat-box">
                        <div class="stat-label">💰 Balance</div>
                        <div class="stat-value" id="balance">$10,000.00</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-label">📊 Equity</div>
                        <div class="stat-value" id="equity">$10,000.00</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-label">📈 Total PnL</div>
                        <div class="stat-value" id="total-pnl">$0.00</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-label">🎯 Win Rate</div>
                        <div class="stat-value" id="win-rate">0%</div>
                    </div>
                </div>
            </div>
            
            <!-- Main Grid -->
            <div class="grid-2">
                <!-- Open Positions -->
                <div class="card fade-in">
                    <div class="card-title">
                        <span class="icon">🔥</span>
                        Active Positions
                    </div>
                    <div style="overflow-x: auto;">
                        <table class="table">
                            <thead>
                                <tr>
                                    <th>Symbol</th>
                                    <th>Side</th>
                                    <th>Entry</th>
                                    <th>Current</th>
                                    <th>PnL</th>
                                    <th>AI Confidence</th>
                                </tr>
                            </thead>
                            <tbody id="open-positions">
                                <tr>
                                    <td colspan="6" style="text-align: center; color: rgba(255,255,255,0.5);">
                                        No active positions
                                    </td>
                                </tr>
                            </tbody>
                        </table>
                    </div>
                </div>
                
                <!-- Live Prices -->
                <div class="card fade-in">
                    <div class="card-title">
                        <span class="icon">💹</span>
                        Live Market Prices
                    </div>
                    <div style="overflow-x: auto; max-height: 400px; overflow-y: auto;">
                        <table class="table">
                            <thead>
                                <tr>
                                    <th>Symbol</th>
                                    <th>Price</th>
                                    <th>24h Change</th>
                                    <th>24h High</th>
                                    <th>24h Low</th>
                                </tr>
                            </thead>
                            <tbody id="live-prices">
                                <tr>
                                    <td colspan="5" style="text-align: center; color: rgba(255,255,255,0.5);">
                                        Loading prices...
                                    </td>
                                </tr>
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
            
            <!-- Trade History -->
            <div class="card fade-in">
                <div class="card-title">
                    <span class="icon">📝</span>
                    Trade History (Recent 20)
                </div>
                <div style="overflow-x: auto;">
                    <table class="table">
                        <thead>
                            <tr>
                                <th>Time</th>
                                <th>Symbol</th>
                                <th>Side</th>
                                <th>Entry</th>
                                <th>Exit</th>
                                <th>PnL</th>
                                <th>PnL %</th>
                                <th>Status</th>
                                <th>Notes</th>
                            </tr>
                        </thead>
                        <tbody id="trade-history">
                            <tr>
                                <td colspan="9" style="text-align: center; color: rgba(255,255,255,0.5);">
                                    No trades yet
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
        
        <script>
            async function updateDashboard() {
                try {
                    const response = await fetch('/api/dashboard');
                    const data = await response.json();
                    
                    // Account stats
                    document.getElementById('balance').textContent = '$' + data.account.balance.toFixed(2);
                    document.getElementById('equity').textContent = '$' + data.account.equity.toFixed(2);
                    
                    // Open positions
                    const openPosTable = document.getElementById('open-positions');
                    if (data.open_positions.length > 0) {
                        openPosTable.innerHTML = data.open_positions.map(pos => `
                            <tr>
                                <td><strong>${pos.symbol}</strong></td>
                                <td><span class="badge badge-${pos.side.toLowerCase()}">${pos.side}</span></td>
                                <td>$${pos.entry_price.toFixed(2)}</td>
                                <td>$${pos.current_price.toFixed(2)}</td>
                                <td class="${pos.unrealized_pnl >= 0 ? 'price-up' : 'price-down'}">
                                    ${pos.unrealized_pnl >= 0 ? '+' : ''}$${pos.unrealized_pnl.toFixed(2)}
                                </td>
                                <td>${(pos.ai_confidence * 100).toFixed(0)}%</td>
                            </tr>
                        `).join('');
                    } else {
                        openPosTable.innerHTML = '<tr><td colspan="6" style="text-align: center; color: rgba(255,255,255,0.5);">No active positions</td></tr>';
                    }
                    
                    // Live prices
                    const livePricesTable = document.getElementById('live-prices');
                    if (data.live_prices.length > 0) {
                        livePricesTable.innerHTML = data.live_prices.map(price => `
                            <tr>
                                <td><strong>${price.symbol}</strong></td>
                                <td>$${price.price.toFixed(2)}</td>
                                <td class="${price.price_change_24h >= 0 ? 'price-up' : 'price-down'}">
                                    ${price.price_change_24h >= 0 ? '+' : ''}${price.price_change_24h.toFixed(2)}%
                                </td>
                                <td>$${price.high_24h.toFixed(2)}</td>
                                <td>$${price.low_24h.toFixed(2)}</td>
                            </tr>
                        `).join('');
                    }
                    
                    // Trade history
                    const tradeHistoryTable = document.getElementById('trade-history');
                    if (data.closed_trades.length > 0) {
                        tradeHistoryTable.innerHTML = data.closed_trades.map(trade => `
                            <tr>
                                <td>${new Date(trade.closed_at).toLocaleTimeString('tr-TR')}</td>
                                <td><strong>${trade.symbol}</strong></td>
                                <td><span class="badge badge-${trade.side.toLowerCase()}">${trade.side}</span></td>
                                <td>$${trade.entry_price.toFixed(2)}</td>
                                <td>$${trade.exit_price.toFixed(2)}</td>
                                <td class="${trade.pnl >= 0 ? 'price-up' : 'price-down'}">
                                    ${trade.pnl >= 0 ? '+' : ''}$${trade.pnl.toFixed(2)}
                                </td>
                                <td class="${trade.pnl_percent >= 0 ? 'price-up' : 'price-down'}">
                                    ${trade.pnl_percent >= 0 ? '+' : ''}${trade.pnl_percent.toFixed(2)}%
                                </td>
                                <td><span class="badge badge-closed">${trade.status}</span></td>
                                <td style="font-size: 0.85em; color: rgba(255,255,255,0.6);">${trade.notes || '-'}</td>
                            </tr>
                        `).join('');
                    } else {
                        tradeHistoryTable.innerHTML = '<tr><td colspan="9" style="text-align: center; color: rgba(255,255,255,0.5);">No trades yet</td></tr>';
                    }
                    
                } catch (error) {
                    console.error('Dashboard update error:', error);
                }
            }
            
            // Update every 3 seconds
            setInterval(updateDashboard, 3000);
            updateDashboard();
        </script>
    </body>
    </html>
    """
    
    return html

@app.get("/api/dashboard")
async def api_dashboard():
    """Dashboard API"""
    return get_dashboard_data()

if __name__ == "__main__":
    print("=" * 70)
    print("🤖 PROFESYONEL AI TRADING DASHBOARD")
    print("=" * 70)
    print()
    print("📊 Dashboard: http://localhost:8000")
    print("🔥 Modern, agresif tasarım")
    print("💹 Gerçek Binance verileri")
    print("🤖 AI otomatik trading")
    print()
    print("=" * 70)
    
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
