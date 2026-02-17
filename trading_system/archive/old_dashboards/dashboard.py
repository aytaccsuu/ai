"""
Real-Time Monitoring Dashboard with Analysis Steps
FastAPI + HTML dashboard for system monitoring
"""

from fastapi import FastAPI, WebSocket
from fastapi.responses import HTMLResponse
import json
import asyncio
from datetime import datetime
from typing import Dict, List
import logging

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
    'analysis_steps': []
}

# Active WebSocket connections
active_connections: List[WebSocket] = []

# Dashboard HTML
dashboard_html = """
<!DOCTYPE html>
<html>
<head>
    <title>AI Trading System Dashboard</title>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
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
            max-width: 1400px;
            margin: 0 auto;
        }

        header {
            background: white;
            padding: 20px;
            border-radius: 10px;
            margin-bottom: 20px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        }

        h1 {
            color: #667eea;
            font-size: 28px;
            margin-bottom: 5px;
        }

        .status {
            display: inline-block;
            padding: 5px 15px;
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
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 20px;
        }

        .card {
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        }

        .card-title {
            font-size: 14px;
            color: #6b7280;
            margin-bottom: 10px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        .card-value {
            font-size: 32px;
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
            font-size: 14px;
            color: #9ca3af;
            margin-top: 5px;
        }

        .process-section {
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
            margin-bottom: 20px;
        }

        .process-section h2 {
            color: #1f2937;
            margin-bottom: 20px;
            font-size: 18px;
        }

        .step {
            display: flex;
            padding: 15px;
            margin-bottom: 12px;
            background: #f3f4f6;
            border-radius: 8px;
            border-left: 4px solid #667eea;
        }

        .step.completed {
            background: #d1fae5;
            border-left-color: #10b981;
        }

        .step.failed {
            background: #fee2e2;
            border-left-color: #ef4444;
        }

        .step.warning {
            background: #fef3c7;
            border-left-color: #f59e0b;
        }

        .step-number {
            background: #667eea;
            color: white;
            width: 40px;
            height: 40px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: bold;
            margin-right: 15px;
            flex-shrink: 0;
            font-size: 16px;
        }

        .step.completed .step-number {
            background: #10b981;
        }

        .step.failed .step-number {
            background: #ef4444;
        }

        .step.warning .step-number {
            background: #f59e0b;
        }

        .step-content {
            flex: 1;
        }

        .step-title {
            font-weight: 600;
            color: #1f2937;
            margin-bottom: 5px;
            font-size: 15px;
        }

        .step-details {
            font-size: 13px;
            color: #6b7280;
            margin-bottom: 10px;
        }

        .metrics-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
            gap: 8px;
            margin-top: 8px;
        }

        .metric {
            background: white;
            padding: 8px 10px;
            border-radius: 6px;
            font-size: 12px;
        }

        .metric-label {
            color: #6b7280;
            font-weight: 600;
            font-size: 11px;
            text-transform: uppercase;
        }

        .metric-value {
            color: #1f2937;
            font-weight: bold;
            margin-top: 3px;
            font-size: 13px;
        }

        .alert {
            background: #fef3c7;
            border-left: 4px solid #f59e0b;
            padding: 15px;
            margin-bottom: 20px;
            border-radius: 5px;
        }

        .alert.danger {
            background: #fee2e2;
            border-left-color: #ef4444;
        }

        .timestamp {
            text-align: right;
            color: #9ca3af;
            font-size: 12px;
            margin-top: 20px;
        }

        .trades-table {
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        }

        table {
            width: 100%;
            border-collapse: collapse;
        }

        th {
            text-align: left;
            padding: 12px;
            background: #f3f4f6;
            font-weight: 600;
            color: #374151;
            font-size: 14px;
        }

        td {
            padding: 12px;
            border-bottom: 1px solid #e5e7eb;
            font-size: 14px;
        }

        tr:hover {
            background: #f9fafb;
        }

        .badge {
            display: inline-block;
            padding: 4px 12px;
            border-radius: 12px;
            font-size: 12px;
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
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>🚀 AI Trading System Dashboard</h1>
            <span class="status running" id="status">RUNNING</span>
            <span style="float: right; color: #6b7280;">Real-time monitoring</span>
        </header>

        <div id="emergency-alert" style="display: none;" class="alert danger">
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
                <div class="card-title">📋 Last Signal</div>
                <div class="card-value" id="last-signal">HOLD</div>
                <div class="card-subtitle" id="last-price">$0</div>
            </div>

            <div class="card">
                <div class="card-title">⚡ Risk Score</div>
                <div class="card-value" id="risk-score">0.00</div>
                <div class="card-subtitle">0=safe, 1=risk</div>
            </div>
        </div>

        <div class="process-section">
            <h2>⚙️ Trading Cycle Analysis (Step by Step)</h2>
            <div id="analysis-steps">
                <div class="step">
                    <div class="step-number">1</div>
                    <div class="step-content">
                        <div class="step-title">Waiting for analysis...</div>
                        <div class="step-details">Next trading cycle starting soon</div>
                    </div>
                </div>
            </div>
        </div>

        <div class="timestamp" id="last-update">
            Last update: --
        </div>
    </div>

    <script>
        let ws = null;

        function connectWebSocket() {
            try {
                ws = new WebSocket('ws://localhost:8080/ws');

                ws.onmessage = function(event) {
                    const data = JSON.parse(event.data);
                    updateDashboard(data);
                };

                ws.onerror = function(error) {
                    console.error('WebSocket error:', error);
                };

                ws.onclose = function() {
                    document.getElementById('status').textContent = 'RECONNECTING...';
                    document.getElementById('status').className = 'status stopped';
                    setTimeout(connectWebSocket, 5000);
                };
            } catch (e) {
                console.error('WebSocket connection failed:', e);
            }
        }

        connectWebSocket();

        function updateDashboard(data) {
            // Update status
            const statusEl = document.getElementById('status');
            statusEl.textContent = data.status.toUpperCase();
            statusEl.className = 'status ' + data.status;

            // Emergency alert
            const alertEl = document.getElementById('emergency-alert');
            if (data.emergency_shutdown) {
                alertEl.style.display = 'block';
            } else {
                alertEl.style.display = 'none';
            }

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
            document.getElementById('last-signal').textContent = data.last_signal;
            document.getElementById('last-price').textContent = '$' + data.last_price.toLocaleString('en-US', {minimumFractionDigits: 2});
            document.getElementById('risk-score').textContent = data.risk_score.toFixed(2);

            // Update analysis steps
            if (data.analysis_steps && data.analysis_steps.length > 0) {
                updateAnalysisSteps(data.analysis_steps);
            }

            // Update timestamp
            const updateTime = new Date(data.last_update);
            document.getElementById('last-update').textContent = 'Last update: ' + updateTime.toLocaleTimeString();
        }

        function updateAnalysisSteps(steps) {
            const container = document.getElementById('analysis-steps');
            container.innerHTML = '';

            steps.forEach((step) => {
                const stepEl = document.createElement('div');
                let statusClass = 'step';
                
                if (step.status === 'failed') statusClass += ' failed';
                else if (step.status === 'completed') statusClass += ' completed';
                else if (step.status === 'warning') statusClass += ' warning';
                
                stepEl.className = statusClass;

                let metricsHtml = '';
                if (step.metrics) {
                    metricsHtml = '<div class="metrics-grid">';
                    for (const [key, value] of Object.entries(step.metrics)) {
                        const displayKey = key.replace(/_/g, ' ').replace(/\\b\\w/g, l => l.toUpperCase());
                        metricsHtml += `<div class="metric"><div class="metric-label">${displayKey}</div><div class="metric-value">${value}</div></div>`;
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

        // Refresh data every 3 seconds (fallback)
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
    """Update system status (called by trading system)"""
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
        # Send initial state
        await websocket.send_json(system_state)

        # Keep connection alive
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


def run_dashboard(host: str = "0.0.0.0", port: int = 8000):
    """Run the dashboard server"""
    import uvicorn
    logger.info(f"Starting dashboard on http://{host}:{port}")
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    run_dashboard()
