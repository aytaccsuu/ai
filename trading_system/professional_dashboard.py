"""
PROFESYONEL DASHBOARD - OTONOM TRADING SISTEMI
Real-time monitoring with Flask web interface
"""

from flask import Flask, render_template, jsonify
from flask_cors import CORS
import threading
import asyncio
import json
from datetime import datetime
from pathlib import Path
import logging

# AI Assistant import
try:
    from ai_assistant import LocalAIAssistant
    ai_assistant = LocalAIAssistant()
    AI_AVAILABLE = ai_assistant.available
    AI_MODEL = "Llama 3.2 (3B)" if AI_AVAILABLE else "N/A"
except Exception as e:
    ai_assistant = None
    AI_AVAILABLE = False
    AI_MODEL = "N/A"
    logging.warning(f"AI Assistant yüklenemedi: {e}")

# Create Flask app
app = Flask(__name__)
CORS(app)

# Global state
system_state = {
    'status': 'running',
    'start_time': datetime.now(),
    'runtime_seconds': 0,
    'balance_usd': 500.0,
    'portfolio_value': 500.0,
    'open_positions': [],
    'recent_trades': [],
    'ai_decisions': [],
    'coins_analyzed': 0,
    'active_ai_engine': 'local' if AI_AVAILABLE else 'none',
    'ai_available': AI_AVAILABLE,
    'ai_model': AI_MODEL,
    'last_update': datetime.now().isoformat(),
    'performance': {
        'total_trades': 0,
        'winning_trades': 0,
        'losing_trades': 0,
        'win_rate': 0.0,
        'total_pnl_usd': 0.0,
        'total_pnl_pct': 0.0,
        'best_trade': 0.0,
        'worst_trade': 0.0
    },
    'top_performers': [],
    'market_overview': {
        'total_coins': 0,
        'coins_up': 0,
        'coins_down': 0,
        'avg_change_24h': 0.0
    }
}

# Debug print
print(f"\n🔍 DEBUG: AI_AVAILABLE = {AI_AVAILABLE}")
print(f"🔍 DEBUG: AI_MODEL = {AI_MODEL}")
print(f"🔍 DEBUG: system_state['ai_available'] = {system_state['ai_available']}")
print(f"🔍 DEBUG: system_state['ai_model'] = {system_state['ai_model']}\n")

# HTML Template
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Otonom Trading Sistemi - Dashboard</title>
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
            color: #fff;
            padding: 20px;
        }

        .container {
            max-width: 1400px;
            margin: 0 auto;
        }

        .header {
            text-align: center;
            padding: 30px 0;
            background: rgba(0, 0, 0, 0.3);
            border-radius: 15px;
            margin-bottom: 20px;
        }

        .header h1 {
            font-size: 2.5em;
            margin-bottom: 10px;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.5);
        }

        .status-badge {
            display: inline-block;
            padding: 8px 20px;
            background: #4CAF50;
            border-radius: 20px;
            font-weight: bold;
            animation: pulse 2s infinite;
        }

        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.7; }
        }

        .grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-bottom: 20px;
        }

        .card {
            background: rgba(255, 255, 255, 0.1);
            backdrop-filter: blur(10px);
            border-radius: 15px;
            padding: 25px;
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
            border: 1px solid rgba(255, 255, 255, 0.2);
        }

        .card h3 {
            margin-bottom: 15px;
            font-size: 1.3em;
            color: #ffd700;
            border-bottom: 2px solid rgba(255, 215, 0, 0.3);
            padding-bottom: 10px;
        }

        .metric {
            display: flex;
            justify-content: space-between;
            padding: 10px 0;
            border-bottom: 1px solid rgba(255, 255, 255, 0.1);
        }

        .metric-label {
            color: rgba(255, 255, 255, 0.7);
        }

        .metric-value {
            font-weight: bold;
            font-size: 1.2em;
        }

        .metric-value.positive {
            color: #4CAF50;
        }

        .metric-value.negative {
            color: #f44336;
        }

        .positions-table {
            width: 100%;
            margin-top: 10px;
        }

        .positions-table th {
            background: rgba(255, 255, 255, 0.1);
            padding: 10px;
            text-align: left;
        }

        .positions-table td {
            padding: 10px;
            border-bottom: 1px solid rgba(255, 255, 255, 0.1);
        }

        .trade-item {
            background: rgba(0, 0, 0, 0.2);
            padding: 12px;
            margin: 8px 0;
            border-radius: 8px;
            border-left: 4px solid #4CAF50;
        }

        .trade-item.sell {
            border-left-color: #f44336;
        }

        .ai-decision {
            background: rgba(255, 215, 0, 0.1);
            padding: 10px;
            margin: 8px 0;
            border-radius: 8px;
            border-left: 4px solid #ffd700;
            font-size: 0.9em;
        }

        .refresh-timer {
            text-align: center;
            padding: 10px;
            background: rgba(0, 0, 0, 0.2);
            border-radius: 8px;
            margin-top: 20px;
        }

        .chart-placeholder {
            height: 200px;
            background: rgba(0, 0, 0, 0.2);
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
            margin-top: 10px;
        }

        @media (max-width: 768px) {
            .grid {
                grid-template-columns: 1fr;
            }
        }
    </style>
    <script>
        let refreshInterval;

        function updateDashboard() {
            fetch('/api/status')
                .then(response => response.json())
                .then(data => {
                    // Update runtime
                    document.getElementById('runtime').textContent = formatTime(data.runtime_seconds);

                    // Update balance
                    document.getElementById('balance').textContent = '$' + data.balance_usd.toLocaleString('en-US', {minimumFractionDigits: 2});

                    // Update portfolio value
                    const pnl = data.portfolio_value - 500;
                    const pnlPct = (pnl / 500) * 100;
                    document.getElementById('portfolio').textContent = '$' + data.portfolio_value.toLocaleString('en-US', {minimumFractionDigits: 2});

                    // Update PnL
                    const pnlElement = document.getElementById('pnl');
                    pnlElement.textContent = '$' + pnl.toLocaleString('en-US', {minimumFractionDigits: 2}) + ' (' + pnlPct.toFixed(2) + '%)';
                    pnlElement.className = 'metric-value ' + (pnl >= 0 ? 'positive' : 'negative');

                    // Update stats
                    document.getElementById('total-trades').textContent = data.performance.total_trades;
                    document.getElementById('win-rate').textContent = data.performance.win_rate.toFixed(1) + '%';
                    document.getElementById('coins-analyzed').textContent = data.coins_analyzed;
                    document.getElementById('ai-engine').textContent = data.active_ai_engine.toUpperCase();
                    
                    // Update AI status
                    const aiStatusEl = document.getElementById('ai-status');
                    const aiModelEl = document.getElementById('ai-model');
                    if (data.ai_available) {
                        aiStatusEl.textContent = '✅ AKTİF';
                        aiStatusEl.className = 'metric-value positive';
                        aiModelEl.textContent = data.ai_model || 'Llama 3.2';
                    } else {
                        aiStatusEl.textContent = '❌ KAPALI';
                        aiStatusEl.className = 'metric-value negative';
                        aiModelEl.textContent = 'N/A';
                    }

                    // Update positions
                    const positionsHtml = data.open_positions.map(pos => `
                        <tr>
                            <td>${pos.symbol}</td>
                            <td>$${pos.entry_price.toFixed(4)}</td>
                            <td class="${pos.pnl_pct >= 0 ? 'positive' : 'negative'}">${pos.pnl_pct >= 0 ? '+' : ''}${pos.pnl_pct.toFixed(2)}%</td>
                            <td>${pos.hold_time}</td>
                        </tr>
                    `).join('');
                    document.getElementById('positions-body').innerHTML = positionsHtml || '<tr><td colspan="4" style="text-align:center;">Açık pozisyon yok</td></tr>';

                    // Update recent trades
                    const tradesHtml = data.recent_trades.slice(0, 5).map(trade => `
                        <div class="trade-item ${trade.action.toLowerCase()}">
                            <strong>${trade.symbol}</strong> - ${trade.action}<br>
                            <small>Kar: ${trade.profit_pct >= 0 ? '+' : ''}${trade.profit_pct.toFixed(2)}% | ${trade.timestamp}</small>
                        </div>
                    `).join('');
                    document.getElementById('recent-trades').innerHTML = tradesHtml || '<p>Henüz işlem yok</p>';

                    // Update AI decisions
                    const decisionsHtml = data.ai_decisions.slice(0, 5).map(decision => `
                        <div class="ai-decision">
                            <strong>${decision.symbol}</strong> - ${decision.action}<br>
                            <small>Güven: ${(decision.confidence * 100).toFixed(0)}% | ${decision.reasoning}</small>
                        </div>
                    `).join('');
                    document.getElementById('ai-decisions').innerHTML = decisionsHtml || '<p>Henüz AI kararı yok</p>';

                    // Update last update time
                    document.getElementById('last-update').textContent = new Date().toLocaleTimeString('tr-TR');
                })
                .catch(error => console.error('Error:', error));
        }

        function formatTime(seconds) {
            const hours = Math.floor(seconds / 3600);
            const minutes = Math.floor((seconds % 3600) / 60);
            const secs = seconds % 60;
            return `${hours}s ${minutes}d ${secs}sn`;
        }

        // Update every 3 seconds
        window.onload = function() {
            updateDashboard();
            refreshInterval = setInterval(updateDashboard, 3000);
        };
    </script>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🤖 OTONOM TRADING SİSTEMİ</h1>
            <div class="status-badge">ÇALIŞIYOR</div>
            <p style="margin-top: 10px;">Hibrit AI ile Tam Otomatik Paper Trading</p>
        </div>

        <div class="grid">
            <div class="card">
                <h3>💰 Portföy</h3>
                <div class="metric">
                    <span class="metric-label">Nakit</span>
                    <span class="metric-value" id="balance">$10,000.00</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Toplam Değer</span>
                    <span class="metric-value" id="portfolio">$10,000.00</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Kar/Zarar</span>
                    <span class="metric-value" id="pnl">$0.00 (0.00%)</span>
                </div>
            </div>

            <div class="card">
                <h3>📊 Performans</h3>
                <div class="metric">
                    <span class="metric-label">Toplam İşlem</span>
                    <span class="metric-value" id="total-trades">0</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Kazanma Oranı</span>
                    <span class="metric-value positive" id="win-rate">0.0%</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Analiz Edilen Coin</span>
                    <span class="metric-value" id="coins-analyzed">0</span>
                </div>
            </div>

            <div class="card">
                <h3>🤖 AI Durum</h3>
                <div class="metric">
                    <span class="metric-label">Aktif Engine</span>
                    <span class="metric-value" id="ai-engine">LOCAL</span>
                </div>
                <div class="metric">
                    <span class="metric-label">AI Model</span>
                    <span class="metric-value" id="ai-model" style="font-size: 0.9em;">Llama 3.2</span>
                </div>
                <div class="metric">
                    <span class="metric-label">AI Durumu</span>
                    <span class="metric-value" id="ai-status">KONTROL EDİLİYOR...</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Çalışma Süresi</span>
                    <span class="metric-value" id="runtime">0s 0d 0sn</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Son Güncelleme</span>
                    <span class="metric-value" id="last-update">--:--:--</span>
                </div>
            </div>
        </div>

        <div class="grid">
            <div class="card">
                <h3>📈 Açık Pozisyonlar</h3>
                <table class="positions-table">
                    <thead>
                        <tr>
                            <th>Coin</th>
                            <th>Giriş</th>
                            <th>P&L</th>
                            <th>Süre</th>
                        </tr>
                    </thead>
                    <tbody id="positions-body">
                        <tr><td colspan="4" style="text-align:center;">Yükleniyor...</td></tr>
                    </tbody>
                </table>
            </div>

            <div class="card">
                <h3>🔄 Son İşlemler</h3>
                <div id="recent-trades">
                    <p>Yükleniyor...</p>
                </div>
            </div>

            <div class="card">
                <h3>🧠 AI Kararları</h3>
                <div id="ai-decisions">
                    <p>Yükleniyor...</p>
                </div>
            </div>
        </div>

        <div class="refresh-timer">
            Otomatik güncelleme: Her 3 saniye | Son: <span id="last-update-footer">--:--:--</span>
        </div>
    </div>
</body>
</html>
"""

@app.route('/')
def index():
    return HTML_TEMPLATE

@app.route('/api/status')
def get_status():
    """Get current system status"""
    # Calculate runtime
    runtime = datetime.now() - system_state['start_time']
    system_state['runtime_seconds'] = int(runtime.total_seconds())
    
    # Read from stats file if exists
    stats_file = Path('logs/autonomous_stats.json')
    if stats_file.exists():
        try:
            with open(stats_file, 'r') as f:
                data = json.load(f)

                # Update global state from file
                if 'runtime_hours' in data:
                    system_state['runtime_seconds'] = int(data.get('runtime_hours', 0) * 3600)
                system_state['balance_usd'] = data.get('balance_usd', 500.0)
                system_state['portfolio_value'] = data.get('portfolio_value', 500.0)
                system_state['performance'] = data.get('stats', system_state['performance'])
                system_state['recent_trades'] = data.get('recent_trades', [])
                system_state['last_update'] = data.get('timestamp', datetime.now().isoformat())
        except:
            pass

    return jsonify(system_state)

@app.route('/api/update', methods=['POST'])
def update_state():
    """Update system state (called by trading system)"""
    from flask import request
    data = request.get_json()
    system_state.update(data)
    return jsonify({'status': 'ok'})

def run_dashboard(port=5000):
    """Run dashboard server"""
    app.run(host='0.0.0.0', port=port, debug=False, use_reloader=False)

if __name__ == '__main__':
    print("="*80)
    print(" DASHBOARD BAŞLATILIYOR ".center(80, "="))
    print("="*80)
    print()
    print(f"  Dashboard URL: http://localhost:5000")
    print(f"  Tarayıcınızda yukarıdaki adresi açın")
    print()
    print("  Durdurmak için: Ctrl + C")
    print()
    print("="*80)

    run_dashboard()
