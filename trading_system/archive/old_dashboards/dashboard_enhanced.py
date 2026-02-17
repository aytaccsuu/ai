"""
Enhanced Real-Time Monitoring Dashboard
FastAPI + Advanced HTML/Charts for system monitoring with database integration
"""

from fastapi import FastAPI, WebSocket, HTTPException
from fastapi.responses import HTMLResponse
import json
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List
import logging
import sqlite3

logger = logging.getLogger(__name__)

app = FastAPI(title="AI Trading System Dashboard")

# Global state
system_state = {
    'status': 'running',
    'capital': 10000,
    'total_pnl': 0,
    'daily_pnl': 0,
    'open_positions': 0,
    'total_trades': 0,
    'win_rate': 0,
    'last_signal': 'HOLD',
    'last_price': 0,
    'risk_score': 0,
    'emergency_shutdown': False,
    'last_update': datetime.now().isoformat(),
    'analysis_steps': [],
    'trade_history': [],
    'performance_chart': [],
}

active_connections: List[WebSocket] = []

# Enhanced Dashboard HTML
dashboard_html = """
<!DOCTYPE html>
<html>
<head>
    <title>AI Trading System Dashboard</title>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <script src="https://cdn.jsdelivr.net/npm/chart.js@3.9.1/dist/chart.min.js"></script>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: #333;
            padding: 20px;
        }

        .container {
            max-width: 1600px;
            margin: 0 auto;
        }

        header {
            background: white;
            padding: 20px;
            border-radius: 10px;
            margin-bottom: 20px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        h1 {
            color: #667eea;
            font-size: 28px;
            margin: 0;
        }

        .status {
            display: inline-block;
            padding: 8px 16px;
            border-radius: 20px;
            font-size: 14px;
            font-weight: bold;
        }

        .status.running {
            background: #10b981;
            color: white;
        }

        .status.stopped {
            background: #ef4444;
            color: white;
        }

        .grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-bottom: 20px;
        }

        .card {
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        }

        .card-title {
            font-size: 12px;
            color: #6b7280;
            margin-bottom: 10px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        .card-value {
            font-size: 28px;
            font-weight: bold;
            color: #1f2937;
        }

        .card-value.positive {
            color: #10b981;
        }

        .card-value.negative {
            color: #ef4444;
        }

        .card-subtitle {
            font-size: 12px;
            color: #9ca3af;
            margin-top: 5px;
        }

        .section {
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
            margin-bottom: 20px;
        }

        .section h2 {
            color: #1f2937;
            margin-bottom: 15px;
            font-size: 18px;
            border-bottom: 2px solid #667eea;
            padding-bottom: 10px;
        }

        .tabs {
            display: flex;
            gap: 10px;
            margin-bottom: 15px;
            border-bottom: 2px solid #e5e7eb;
        }

        .tab {
            padding: 10px 15px;
            cursor: pointer;
            border: none;
            background: none;
            font-size: 14px;
            font-weight: 600;
            color: #6b7280;
            border-bottom: 3px solid transparent;
            transition: all 0.3s;
        }

        .tab.active {
            color: #667eea;
            border-bottom-color: #667eea;
        }

        .tab-content {
            display: none;
        }

        .tab-content.active {
            display: block;
        }

        table {
            width: 100%;
            border-collapse: collapse;
            font-size: 13px;
        }

        thead {
            background: #f3f4f6;
        }

        th {
            text-align: left;
            padding: 12px;
            font-weight: 600;
            color: #374151;
        }

        td {
            padding: 10px 12px;
            border-bottom: 1px solid #e5e7eb;
        }

        tr:hover {
            background: #f9fafb;
        }

        .badge {
            display: inline-block;
            padding: 4px 10px;
            border-radius: 12px;
            font-size: 11px;
            font-weight: 600;
        }

        .badge.buy {
            background: #d1fae5;
            color: #065f46;
        }

        .badge.sell {
            background: #fee2e2;
            color: #991b1b;
        }

        .badge.hold {
            background: #e5e7eb;
            color: #374151;
        }

        .badge.open {
            background: #dbeafe;
            color: #0c4a6e;
        }

        .badge.closed {
            background: #f0fdf4;
            color: #166534;
        }

        .chart-container {
            position: relative;
            height: 400px;
            margin-bottom: 20px;
        }

        .metric-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 10px;
        }

        .metric-box {
            background: #f9fafb;
            padding: 12px;
            border-radius: 6px;
            border-left: 4px solid #667eea;
        }

        .metric-label {
            font-size: 11px;
            color: #6b7280;
            font-weight: 600;
            text-transform: uppercase;
        }

        .metric-value {
            font-size: 18px;
            font-weight: bold;
            color: #1f2937;
            margin-top: 5px;
        }

        .timestamp {
            color: #9ca3af;
            font-size: 12px;
            margin-top: 20px;
            text-align: right;
        }

        .alert-box {
            background: #fef3c7;
            border-left: 4px solid #f59e0b;
            padding: 15px;
            margin-bottom: 15px;
            border-radius: 5px;
        }

        .alert-box.danger {
            background: #fee2e2;
            border-left-color: #ef4444;
        }

        .step {
            display: flex;
            padding: 12px;
            margin-bottom: 10px;
            background: #f3f4f6;
            border-radius: 8px;
            border-left: 4px solid #667eea;
        }

        .step.completed {
            background: #d1fae5;
            border-left-color: #10b981;
        }

        .step-number {
            background: #667eea;
            color: white;
            width: 32px;
            height: 32px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: bold;
            margin-right: 12px;
            flex-shrink: 0;
        }

        .step.completed .step-number {
            background: #10b981;
        }

        .step-content {
            flex: 1;
        }

        .step-title {
            font-weight: 600;
            color: #1f2937;
            margin-bottom: 4px;
        }

        .step-details {
            font-size: 12px;
            color: #6b7280;
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>🚀 AI Trading System</h1>
            <span class="status running" id="status">RUNNING</span>
        </header>

        <div id="emergency-alert" style="display: none;" class="alert-box danger">
            ⚠️ EMERGENCY SHUTDOWN ACTIVE - System stopped trading
        </div>

        <div class="grid">
            <div class="card">
                <div class="card-title">💰 Capital</div>
                <div class="card-value" id="capital">$10,000</div>
                <div class="card-subtitle">Available balance</div>
            </div>

            <div class="card">
                <div class="card-title">📊 Total PnL</div>
                <div class="card-value" id="total-pnl">$0.00</div>
                <div class="card-subtitle" id="pnl-pct">0.00%</div>
            </div>

            <div class="card">
                <div class="card-title">📈 Daily PnL</div>
                <div class="card-value" id="daily-pnl">$0.00</div>
                <div class="card-subtitle">Since midnight</div>
            </div>

            <div class="card">
                <div class="card-title">📍 Open Positions</div>
                <div class="card-value" id="positions">0</div>
                <div class="card-subtitle">Active trades</div>
            </div>

            <div class="card">
                <div class="card-title">🎯 Total Trades</div>
                <div class="card-value" id="total-trades">0</div>
                <div class="card-subtitle" id="win-rate">Win rate: 0%</div>
            </div>

            <div class="card">
                <div class="card-title">⚡ Risk Score</div>
                <div class="card-value" id="risk-score">0.00</div>
                <div class="card-subtitle">0=safe, 1=risk</div>
            </div>
        </div>

        <div class="section">
            <h2>📊 Performance Analysis</h2>
            <div class="tabs">
                <button class="tab active" data-tab="performance">Performance Chart</button>
                <button class="tab" data-tab="trades">Trade History</button>
                <button class="tab" data-tab="analysis">Live Analysis</button>
            </div>

            <div id="performance" class="tab-content active">
                <div class="chart-container">
                    <canvas id="performanceChart"></canvas>
                </div>
                <div class="metric-grid">
                    <div class="metric-box">
                        <div class="metric-label">Profit Factor</div>
                        <div class="metric-value" id="profit-factor">0.00</div>
                    </div>
                    <div class="metric-box">
                        <div class="metric-label">Avg Win</div>
                        <div class="metric-value" id="avg-win">$0.00</div>
                    </div>
                    <div class="metric-box">
                        <div class="metric-label">Avg Loss</div>
                        <div class="metric-value" id="avg-loss">$0.00</div>
                    </div>
                    <div class="metric-box">
                        <div class="metric-label">Max Drawdown</div>
                        <div class="metric-value" id="max-drawdown">0.00%</div>
                    </div>
                </div>
            </div>

            <div id="trades" class="tab-content">
                <table>
                    <thead>
                        <tr>
                            <th>Symbol</th>
                            <th>Side</th>
                            <th>Qty</th>
                            <th>Entry</th>
                            <th>Exit</th>
                            <th>PnL</th>
                            <th>Status</th>
                            <th>Date</th>
                        </tr>
                    </thead>
                    <tbody id="trades-body">
                        <tr>
                            <td colspan="8" style="text-align: center; color: #9ca3af;">
                                No trades yet
                            </td>
                        </tr>
                    </tbody>
                </table>
            </div>

            <div id="analysis" class="tab-content">
                <div id="analysis-steps">
                    <p style="color: #9ca3af; text-align: center;">Waiting for next trading cycle...</p>
                </div>
            </div>
        </div>

        <div class="timestamp" id="last-update">
            Last update: --
        </div>
    </div>

    <script>
        let performanceChart = null;

        function connectWebSocket() {
            const ws = new WebSocket('ws://localhost:8080/ws');

            ws.onmessage = function(event) {
                const data = JSON.parse(event.data);
                updateDashboard(data);
            };

            ws.onerror = function(error) {
                console.error('WebSocket error:', error);
            };

            ws.onclose = function() {
                setTimeout(connectWebSocket, 5000);
            };
        }

        connectWebSocket();

        function updateDashboard(data) {
            // Update status
            const statusEl = document.getElementById('status');
            statusEl.textContent = data.status.toUpperCase();

            // Update cards
            document.getElementById('capital').textContent = '$' + data.capital.toLocaleString('en-US', {minimumFractionDigits: 2});
            
            const totalPnl = document.getElementById('total-pnl');
            totalPnl.textContent = '$' + data.total_pnl.toLocaleString('en-US', {minimumFractionDigits: 2});
            totalPnl.className = 'card-value ' + (data.total_pnl >= 0 ? 'positive' : 'negative');

            const pnlPct = (data.capital > 0 ? (data.total_pnl / 10000 * 100).toFixed(2) : 0);
            document.getElementById('pnl-pct').textContent = pnlPct + '%';

            const dailyPnl = document.getElementById('daily-pnl');
            dailyPnl.textContent = '$' + data.daily_pnl.toLocaleString('en-US', {minimumFractionDigits: 2});
            dailyPnl.className = 'card-value ' + (data.daily_pnl >= 0 ? 'positive' : 'negative');

            document.getElementById('positions').textContent = data.open_positions;
            document.getElementById('total-trades').textContent = data.total_trades;
            document.getElementById('win-rate').textContent = 'Win rate: ' + data.win_rate.toFixed(1) + '%';
            document.getElementById('risk-score').textContent = data.risk_score.toFixed(2);

            // Update analysis steps
            if (data.analysis_steps && data.analysis_steps.length > 0) {
                updateAnalysisSteps(data.analysis_steps);
            }

            // Update trade history
            if (data.trade_history && data.trade_history.length > 0) {
                updateTradeHistory(data.trade_history);
            }

            // Update performance chart
            if (data.performance_chart) {
                updatePerformanceChart(data.performance_chart);
            }

            // Update timestamp
            const updateTime = new Date(data.last_update);
            document.getElementById('last-update').textContent = 'Last update: ' + updateTime.toLocaleTimeString();
        }

        function updateAnalysisSteps(steps) {
            const container = document.getElementById('analysis-steps');
            if (steps.length === 0) return;

            container.innerHTML = '';
            steps.forEach((step) => {
                const stepEl = document.createElement('div');
                stepEl.className = 'step' + (step.status === 'completed' ? ' completed' : '');

                let metricsHtml = '';
                if (step.metrics) {
                    metricsHtml = '<div style="margin-top: 8px; font-size: 12px;">';
                    for (const [key, value] of Object.entries(step.metrics)) {
                        metricsHtml += `<div>• ${key}: <strong>${value}</strong></div>`;
                    }
                    metricsHtml += '</div>';
                }

                stepEl.innerHTML = `
                    <div class="step-number">${step.step}</div>
                    <div class="step-content">
                        <div class="step-title">${step.title}</div>
                        <div class="step-details">${step.details}</div>
                        ${metricsHtml}
                    </div>
                `;

                container.appendChild(stepEl);
            });
        }

        function updateTradeHistory(trades) {
            const tbody = document.getElementById('trades-body');
            if (trades.length === 0) {
                tbody.innerHTML = '<tr><td colspan="8" style="text-align: center;">No trades yet</td></tr>';
                return;
            }

            tbody.innerHTML = trades.map(trade => `
                <tr>
                    <td>${trade.symbol}</td>
                    <td><span class="badge ${trade.side.toLowerCase()}">${trade.side}</span></td>
                    <td>${trade.quantity.toFixed(4)}</td>
                    <td>$${trade.entry_price.toLocaleString('en-US', {minimumFractionDigits: 2})}</td>
                    <td>${trade.exit_price ? '$' + trade.exit_price.toLocaleString('en-US', {minimumFractionDigits: 2}) : '-'}</td>
                    <td style="color: ${trade.pnl >= 0 ? '#10b981' : '#ef4444'}">${trade.pnl ? trade.pnl.toLocaleString('en-US', {minimumFractionDigits: 2}) : '-'}</td>
                    <td><span class="badge ${trade.status.toLowerCase()}">${trade.status}</span></td>
                    <td>${new Date(trade.created_at).toLocaleDateString()}</td>
                </tr>
            `).join('');
        }

        function updatePerformanceChart(data) {
            const ctx = document.getElementById('performanceChart');
            if (!ctx) return;

            if (performanceChart) {
                performanceChart.destroy();
            }

            performanceChart = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: data.map(d => d.date),
                    datasets: [{
                        label: 'Capital',
                        data: data.map(d => d.balance),
                        borderColor: '#667eea',
                        backgroundColor: 'rgba(102, 126, 234, 0.1)',
                        tension: 0.4,
                        fill: true
                    }, {
                        label: 'PnL',
                        data: data.map(d => d.pnl),
                        borderColor: '#10b981',
                        backgroundColor: 'rgba(16, 185, 129, 0.1)',
                        tension: 0.4
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            position: 'top'
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true
                        }
                    }
                }
            });
        }

        // Tab switching
        document.querySelectorAll('.tab').forEach(tab => {
            tab.addEventListener('click', () => {
                const tabName = tab.dataset.tab;
                document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
                document.querySelectorAll('.tab-content').forEach(tc => tc.classList.remove('active'));
                
                tab.classList.add('active');
                document.getElementById(tabName).classList.add('active');
            });
        });

        // Refresh every 3 seconds
        setInterval(async () => {
            try {
                const response = await fetch('/api/status');
                const data = await response.json();
                updateDashboard(data);
            } catch (error) {
                console.error('Failed to fetch status:', error);
            }
        }, 3000);
    </script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
async def get_dashboard():
    """Serve the dashboard"""
    return dashboard_html


@app.get("/api/status")
async def get_status():
    """Get current system status"""
    return system_state


@app.post("/api/update")
async def update_status(data: Dict):
    """Update system status"""
    global system_state
    system_state.update(data)
    system_state['last_update'] = datetime.now().isoformat()

    # Broadcast to all connected clients
    await broadcast_update(system_state)
    return {"status": "ok"}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates"""
    await websocket.accept()
    active_connections.append(websocket)

    try:
        await websocket.send_json(system_state)
        while True:
            await asyncio.sleep(1)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        if websocket in active_connections:
            active_connections.remove(websocket)


async def broadcast_update(data: Dict):
    """Broadcast update to all connected clients"""
    for connection in active_connections:
        try:
            await connection.send_json(data)
        except:
            pass
