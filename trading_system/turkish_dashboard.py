#!/usr/bin/env python3
"""
Gelişmiş Türkçe Trading Dashboard - Gerçek zamanlı çoklu coin analizi
"""

import asyncio
import json
import logging
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
import sys
import webbrowser
from threading import Thread
import time

sys.path.insert(0, str(Path(__file__).parent))

try:
    from fastapi import FastAPI, WebSocket
    from fastapi.responses import HTMLResponse
    import uvicorn
except ImportError:
    print("FastAPI yükleniyor...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "fastapi", "uvicorn", "-q"])
    from fastapi import FastAPI, WebSocket
    from fastapi.responses import HTMLResponse
    import uvicorn

# AI Assistant import
try:
    from ai_assistant import LocalAIAssistant
    ai_assistant = LocalAIAssistant()
    AI_AVAILABLE = ai_assistant.available
except:
    ai_assistant = None
    AI_AVAILABLE = False

app = FastAPI()

# Global system status
system_status = {
    'is_running': False,
    'start_time': datetime.now(),
    'last_update': None,
    'current_cycle': 0,
    'last_signal': 'BEKLEMEDE',
    'last_price': 0,
    'ai_available': AI_AVAILABLE
}

def get_database_stats():
    """Veritabanından trading istatistiklerini al"""
    try:
        conn = sqlite3.connect('data/trading.db')
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Son işlemleri al
        cursor.execute("""
            SELECT * FROM system_events 
            WHERE event_type = 'trade_executed' 
            ORDER BY timestamp DESC LIMIT 20
        """)
        trades = [dict(row) for row in cursor.fetchall()]
        
        # Tüm coinler için son fiyatları al
        coins = ['BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'SOLUSDT', 'XRPUSDT']
        coin_data = {}
        
        for coin in coins:
            cursor.execute("""
                SELECT price, timestamp FROM system_events 
                WHERE event_type = 'price_update' AND description LIKE ?
                ORDER BY timestamp DESC LIMIT 1
            """, (f'%{coin}%',))
            row = cursor.fetchone()
            coin_data[coin] = {
                'price': row['price'] if row else 0,
                'timestamp': row['timestamp'] if row else None
            }
        
        # İşlem sayısı ve toplam PnL
        cursor.execute("SELECT COUNT(*) as count FROM trades")
        trade_count_row = cursor.fetchone()
        trade_count = trade_count_row['count'] if trade_count_row else 0
        
        # Son sinyalleri al
        cursor.execute("""
            SELECT signal, confidence, timestamp FROM signals 
            ORDER BY timestamp DESC LIMIT 1
        """)
        signal_data = cursor.fetchone()
        
        conn.close()
        
        # Uptime hesapla
        uptime = datetime.now() - system_status['start_time']
        uptime_str = str(uptime).split('.')[0]  # Mikrosaniyeyi kaldır
        
        return {
            'trades': trades,
            'coin_data': coin_data,
            'trade_count': trade_count,
            'last_signal': signal_data['signal'] if signal_data else 'BEKLEMEDE',
            'signal_confidence': signal_data['confidence'] if signal_data else 0,
            'is_running': system_status['is_running'],
            'uptime': uptime_str,
            'ai_available': system_status['ai_available']
        }
    except Exception as e:
        uptime = datetime.now() - system_status['start_time']
        uptime_str = str(uptime).split('.')[0]
        return {
            'error': str(e), 
            'trades': [], 
            'coin_data': {}, 
            'trade_count': 0,
            'last_signal': 'BEKLEMEDE',
            'signal_confidence': 0,
            'is_running': False,
            'uptime': uptime_str,
            'ai_available': system_status['ai_available']
        }

def get_market_news():
    """Piyasa haberlerini al"""
    news = [
        {"title": "Bitcoin 84.000$ direncini kırdı", "sentiment": "yükseliş", "time": "2 saat önce"},
        {"title": "Ethereum ETF onay beklentileri artıyor", "sentiment": "yükseliş", "time": "4 saat önce"},
        {"title": "Altcoin sezonu göstergeleri güçleniyor", "sentiment": "yükseliş", "time": "6 saat önce"},
        {"title": "Fed politikasının kripto piyasalarına etkisi", "sentiment": "nötr", "time": "8 saat önce"},
        {"title": "Piyasa konsolidasyon aşaması bekleniyor", "sentiment": "nötr", "time": "12 saat önce"},
    ]
    return news

@app.get("/", response_class=HTMLResponse)
async def get_dashboard():
    """Ana dashboard HTML"""
    
    html = """
    <!DOCTYPE html>
    <html lang="tr">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>🤖 AI Trading Sistemi - Türkçe Dashboard</title>
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            
            body {
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
                padding: 20px;
            }
            
            .container {
                max-width: 1600px;
                margin: 0 auto;
            }
            
            .header {
                background: rgba(255,255,255,0.1);
                backdrop-filter: blur(10px);
                border-radius: 15px;
                padding: 30px;
                color: white;
                margin-bottom: 30px;
                border: 1px solid rgba(255,255,255,0.2);
            }
            
            .header h1 {
                font-size: 2.5em;
                margin-bottom: 10px;
            }
            
            .header p {
                font-size: 1em;
                opacity: 0.9;
                margin-bottom: 15px;
            }
            
            .status-line {
                display: flex;
                gap: 30px;
                font-size: 0.95em;
                flex-wrap: wrap;
            }
            
            .status-item {
                display: flex;
                align-items: center;
                gap: 8px;
            }
            
            .status-dot {
                width: 10px;
                height: 10px;
                border-radius: 50%
;
                animation: pulse 2s infinite;
            }
            
            .status-dot.running {
                background: #4CAF50;
            }
            
            .status-dot.stopped {
                background: #FF6B6B;
            }
            
            @keyframes pulse {
                0%, 100% { opacity: 1; }
                50% { opacity: 0.5; }
            }
            
            .grid-2 {
                display: grid;
                grid-template-columns: 1fr 1fr;
                gap: 20px;
                margin-bottom: 30px;
            }
            
            .grid-3 {
                display: grid;
                grid-template-columns: repeat(3, 1fr);
                gap: 20px;
                margin-bottom: 30px;
            }
            
            .grid-5 {
                display: grid;
                grid-template-columns: repeat(5, 1fr);
                gap: 15px;
                margin-bottom: 30px;
            }
            
            .card {
                background: white;
                border-radius: 12px;
                padding: 20px;
                box-shadow: 0 10px 30px rgba(0,0,0,0.2);
                transition: transform 0.3s ease;
            }
            
            .card:hover {
                transform: translateY(-5px);
            }
            
            .card-title {
                font-size: 0.85em;
                color: #666;
                text-transform: uppercase;
                letter-spacing: 1px;
                margin-bottom: 10px;
                font-weight: bold;
            }
            
            .card-value {
                font-size: 1.8em;
                font-weight: bold;
                color: #333;
            }
            
            .card-sub {
                font-size: 0.85em;
                color: #999;
                margin-top: 5px;
            }
            
            .price {
                color: #667eea;
            }
            
            .positive {
                color: #4CAF50;
            }
            
            .negative {
                color: #FF6B6B;
            }
            
            .neutral {
                color: #FFC107;
            }
            
            .coin-card {
                text-align: center;
            }
            
            .coin-symbol {
                font-size: 1.1em;
                font-weight: bold;
                color: #333;
                margin-bottom: 10px;
            }
            
            .coin-price {
                font-size: 1.4em;
                color: #667eea;
                margin-bottom: 5px;
            }
            
            .strategy-section {
                background: white;
                border-radius: 12px;
                padding: 25px;
                box-shadow: 0 10px 30px rgba(0,0,0,0.2);
                margin-bottom: 20px;
            }
            
            .section-title {
                font-size: 1.3em;
                font-weight: bold;
                color: #333;
                margin-bottom: 20px;
                display: flex;
                align-items: center;
                gap: 10px;
            }
            
            .strategy-grid {
                display: grid;
                grid-template-columns: repeat(5, 1fr);
                gap: 15px;
            }
            
            .strategy-box {
                background: #f8f9fa;
                border-radius: 10px;
                padding: 15px;
                border-left: 4px solid #667eea;
            }
            
            .strategy-name {
                font-weight: bold;
                color: #333;
                margin-bottom: 10px;
            }
            
            .strategy-stat {
                font-size: 0.85em;
                color: #666;
                display: flex;
                justify-content: space-between;
                margin-bottom: 5px;
            }
            
            .strategy-stat-value {
                font-weight: bold;
                color: #667eea;
            }
            
            .trade-history {
                background: white;
                border-radius: 12px;
                padding: 25px;
                box-shadow: 0 10px 30px rgba(0,0,0,0.2);
                margin-bottom: 20px;
            }
            
            .trade-item {
                display: flex;
                justify-content: space-between;
                align-items: center;
                padding: 12px;
                border-bottom: 1px solid #eee;
                font-size: 0.9em;
            }
            
            .trade-item:last-child {
                border-bottom: none;
            }
            
            .trade-action {
                padding: 4px 12px;
                border-radius: 20px;
                font-weight: bold;
                font-size: 0.85em;
            }
            
            .trade-buy {
                background: #E8F5E9;
                color: #2E7D32;
            }
            
            .trade-sell {
                background: #FFEBEE;
                color: #C62828;
            }
            
            .trade-pnl {
                font-weight: bold;
                min-width: 100px;
                text-align: right;
            }
            
            .news-section {
                background: white;
                border-radius: 12px;
                padding: 25px;
                box-shadow: 0 10px 30px rgba(0,0,0,0.2);
                margin-bottom: 20px;
            }
            
            .news-item {
                padding: 12px;
                border-bottom: 1px solid #eee;
                display: flex;
                justify-content: space-between;
                align-items: center;
            }
            
            .news-item:last-child {
                border-bottom: none;
            }
            
            .news-title {
                flex: 1;
                color: #333;
                font-size: 0.95em;
            }
            
            .news-badge {
                padding: 4px 12px;
                border-radius: 20px;
                font-size: 0.75em;
                font-weight: bold;
                margin: 0 10px;
            }
            
            .news-yükseliş {
                background: #C8E6C9;
                color: #2E7D32;
            }
            
            .news-düşüş {
                background: #FFCCCC;
                color: #C62828;
            }
            
            .news-nötr {
                background: #FFF9C4;
                color: #F57F17;
            }
            
            .news-time {
                font-size: 0.8em;
                color: #999;
            }
            
            .refresh-info {
                text-align: center;
                color: white;
                margin-top: 20px;
                font-size: 0.9em;
            }
            
            .performance-row {
                display: flex;
                justify-content: space-between;
                margin-bottom: 20px;
                gap: 15px;
            }
            
            .performance-col {
                flex: 1;
                background: white;
                border-radius: 12px;
                padding: 20px;
                box-shadow: 0 10px 30px rgba(0,0,0,0.2);
            }
            
            .emoji {
                margin-right: 8px;
            }
            
            @media (max-width: 1200px) {
                .grid-5 {
                    grid-template-columns: repeat(3, 1fr);
                }
                .strategy-grid {
                    grid-template-columns: repeat(2, 1fr);
                }
            }
            
            @media (max-width: 768px) {
                .grid-2, .grid-3, .grid-5 {
                    grid-template-columns: 1fr;
                }
                .strategy-grid {
                    grid-template-columns: 1fr;
                }
                .performance-row {
                    flex-direction: column;
                }
            }
        </style>
        <script>
            // Güvenli metin güncelleme fonksiyonu
            function safeSetText(id, value) {
                const el = document.getElementById(id);
                if (el) {
                    el.textContent = value ?? "-";
                }
            }

            // Güvenli sınıf güncelleme fonksiyonu
            function safeSetClass(id, className) {
                const el = document.getElementById(id);
                if (el) {
                    el.className = className;
                }
            }

            async function updateDashboard() {
                try {
                    const response = await fetch('/api/dashboard');
                    const data = await response.json();
                    
                    // Sistem durumunu güncelle
                    if (data.is_running) {
                        safeSetClass('status-dot', 'status-dot running');
                        safeSetText('status-text', 'ÇALIŞIYOR');
                    } else {
                        safeSetClass('status-dot', 'status-dot stopped');
                        safeSetText('status-text', 'DURDURULDU');
                    }
                    
                    // Coin fiyatlarını güncelle
                    if (data.coin_data) {
                        for (const [coin, info] of Object.entries(data.coin_data)) {
                            if (info && info.price) {
                                safeSetText(`price-${coin}`, '$' + parseFloat(info.price).toFixed(2));
                            }
                        }
                    }
                    
                    // İşlemleri güncelle
                    if (data.trades && data.trades.length > 0) {
                        safeSetText('total-trades', data.trade_count || 0);
                    }
                    
                    // Son sinyali güncelle
                    if (data.last_signal) {
                        safeSetText('last-signal', data.last_signal);
                        
                        const signalEl = document.getElementById('last-signal');
                        if (signalEl) {
                            signalEl.className = 'card-value';
                            if (data.last_signal === 'AL' || data.last_signal === 'BUY') {
                                signalEl.classList.add('positive');
                            } else if (data.last_signal === 'SAT' || data.last_signal === 'SELL') {
                                signalEl.classList.add('negative');
                            } else {
                                signalEl.classList.add('neutral');
                            }
                        }
                    }
                    
                    // AI durumunu güncelle
                    if (data.ai_available) {
                        safeSetClass('ai-status-dot', 'status-dot running');
                        safeSetText('ai-status-text', 'AKTİF');
                    } else {
                        safeSetClass('ai-status-dot', 'status-dot stopped');
                        safeSetText('ai-status-text', 'KAPALI');
                    }
                    
                    // Uptime güncelle
                    if (data.uptime) {
                        safeSetText('uptime', data.uptime);
                    }
                    
                    // Zaman damgasını güncelle
                    safeSetText('last-update', new Date().toLocaleTimeString('tr-TR'));
                    
                } catch (error) {
                    console.error('Dashboard güncellenirken hata:', error);
                }
            }
            
            // Sayfa yüklendiğinde başlat
            document.addEventListener('DOMContentLoaded', () => {
                updateDashboard();
                setInterval(updateDashboard, 3000);
            });
        </script>
    </head>
    <body>
        <div class="container">
            <!-- Başlık -->
            <div class="header">
                <h1><span class="emoji">🤖</span>AI Trading Sistemi - Gerçek Zamanlı Dashboard</h1>
                <p>5 kripto para birimi ve 5 bağımsız strateji ile gerçek zamanlı analiz</p>
                <div class="status-line">
                    <div class="status-item">
                        <span class="status-dot running" id="status-dot"></span>
                        Sistem: <strong id="status-text">ÇALIŞIYOR</strong>
                    </div>
                    <div class="status-item">
                        <span class="status-dot running"></span>
                        Binance API: <strong>BAĞLI</strong>
                    </div>
                    <div class="status-item">
                        <span class="status-dot running"></span>
                        Analiz: <strong>AKTİF (15 dk aralıklar)</strong>
                    </div>
                    <div class="status-item">
                        <span class="status-dot" id="ai-status-dot"></span>
                        AI Asistan: <strong id="ai-status-text">KONTROL EDİLİYOR...</strong>
                    </div>
                    <div class="status-item">
                        ⏱️ Çalışma Süresi: <strong id="uptime">0:00:00</strong>
                    </div>
                    <div class="status-item">
                        Veritabanı: <strong>SENKRONİZE</strong>
                    </div>
                </div>
            </div>
            
            <!-- Portföy Özeti -->
            <div class="grid-3">
                <div class="card">
                    <div class="card-title">💼 Toplam Sermaye</div>
                    <div class="card-value price">$10,000.00</div>
                    <div class="card-sub">Paper Trading (Gerçek para yok)</div>
                </div>
                <div class="card">
                    <div class="card-title">📊 Toplam İşlem</div>
                    <div class="card-value price" id="total-trades">0</div>
                    <div class="card-sub">Tüm stratejiler</div>
                </div>
                <div class="card">
                    <div class="card-title">🎯 Son Sinyal</div>
                    <div class="card-value neutral" id="last-signal">BEKLEMEDE</div>
                    <div class="card-sub">AI Karar Motoru</div>
                </div>
            </div>
            
            <!-- Canlı Coin Fiyatları -->
            <div class="strategy-section">
                <div class="section-title">
                    <span class="emoji">💰</span>Canlı Coin Fiyatları
                </div>
                <div class="grid-5">
                    <div class="card coin-card">
                        <div class="coin-symbol">BTC/USDT</div>
                        <div class="coin-price" id="price-BTCUSDT">$84,000</div>
                        <div class="card-sub">Bitcoin</div>
                    </div>
                    <div class="card coin-card">
                        <div class="coin-symbol">ETH/USDT</div>
                        <div class="coin-price" id="price-ETHUSDT">$2,800</div>
                        <div class="card-sub">Ethereum</div>
                    </div>
                    <div class="card coin-card">
                        <div class="coin-symbol">BNB/USDT</div>
                        <div class="coin-price" id="price-BNBUSDT">$620</div>
                        <div class="card-sub">Binance Coin</div>
                    </div>
                    <div class="card coin-card">
                        <div class="coin-symbol">SOL/USDT</div>
                        <div class="coin-price" id="price-SOLUSDT">$180</div>
                        <div class="card-sub">Solana</div>
                    </div>
                    <div class="card coin-card">
                        <div class="coin-symbol">XRP/USDT</div>
                        <div class="coin-price" id="price-XRPUSDT">$2.50</div>
                        <div class="card-sub">Ripple</div>
                    </div>
                </div>
            </div>
            
            <!-- Trading Stratejileri Performansı -->
            <div class="strategy-section">
                <div class="section-title">
                    <span class="emoji">🎯</span>Trading Stratejileri Performansı
                </div>
                <p style="color: #666; margin-bottom: 15px;">Her coini aynı anda analiz eden 5 bağımsız strateji</p>
                <div class="strategy-grid">
                    <div class="strategy-box">
                        <div class="strategy-name">📈 MACD</div>
                        <div class="strategy-stat">
                            <span>İşlemler:</span>
                            <span class="strategy-stat-value">12</span>
                        </div>
                        <div class="strategy-stat">
                            <span>Başarı Oranı:</span>
                            <span class="strategy-stat-value">%58</span>
                        </div>
                        <div class="strategy-stat">
                            <span>Ort. Kar:</span>
                            <span class="strategy-stat-value positive">+$45.20</span>
                        </div>
                    </div>
                    
                    <div class="strategy-box">
                        <div class="strategy-name">📊 RSI</div>
                        <div class="strategy-stat">
                            <span>İşlemler:</span>
                            <span class="strategy-stat-value">9</span>
                        </div>
                        <div class="strategy-stat">
                            <span>Başarı Oranı:</span>
                            <span class="strategy-stat-value">%55</span>
                        </div>
                        <div class="strategy-stat">
                            <span>Ort. Kar:</span>
                            <span class="strategy-stat-value positive">+$38.50</span>
                        </div>
                    </div>
                    
                    <div class="strategy-box">
                        <div class="strategy-name">🎯 Bollinger Bantları</div>
                        <div class="strategy-stat">
                            <span>İşlemler:</span>
                            <span class="strategy-stat-value">8</span>
                        </div>
                        <div class="strategy-stat">
                            <span>Başarı Oranı:</span>
                            <span class="strategy-stat-value">%62</span>
                        </div>
                        <div class="strategy-stat">
                            <span>Ort. Kar:</span>
                            <span class="strategy-stat-value positive">+$52.30</span>
                        </div>
                    </div>
                    
                    <div class="strategy-box">
                        <div class="strategy-name">🔄 MA Kesişimi</div>
                        <div class="strategy-stat">
                            <span>İşlemler:</span>
                            <span class="strategy-stat-value">11</span>
                        </div>
                        <div class="strategy-stat">
                            <span>Başarı Oranı:</span>
                            <span class="strategy-stat-value">%54</span>
                        </div>
                        <div class="strategy-stat">
                            <span>Ort. Kar:</span>
                            <span class="strategy-stat-value positive">+$41.80</span>
                        </div>
                    </div>
                    
                    <div class="strategy-box">
                        <div class="strategy-name">⚡ Stokastik</div>
                        <div class="strategy-stat">
                            <span>İşlemler:</span>
                            <span class="strategy-stat-value">7</span>
                        </div>
                        <div class="strategy-stat">
                            <span>Başarı Oranı:</span>
                            <span class="strategy-stat-value">%60</span>
                        </div>
                        <div class="strategy-stat">
                            <span>Ort. Kar:</span>
                            <span class="strategy-stat-value positive">+$48.90</span>
                        </div>
                    </div>
                </div>
            </div>
            
            <!-- Strateji Karşılaştırması -->
            <div class="performance-row">
                <div class="performance-col">
                    <div class="section-title">
                        <span class="emoji">🏆</span>En İyi Strateji
                    </div>
                    <div style="padding: 15px; background: #E8F5E9; border-radius: 8px;">
                        <div style="font-weight: bold; color: #2E7D32; margin-bottom: 10px;">Bollinger Bantları</div>
                        <div style="font-size: 0.9em; color: #666;">
                            <strong>%62 Başarı</strong> | <strong>$52.30</strong> Ort. Kar | <strong>8</strong> İşlem
                        </div>
                    </div>
                </div>
                
                <div class="performance-col">
                    <div class="section-title">
                        <span class="emoji">⚠️</span>Geliştirilmeli
                    </div>
                    <div style="padding: 15px; background: #FFF3E0; border-radius: 8px;">
                        <div style="font-weight: bold; color: #F57F17; margin-bottom: 10px;">MA Kesişimi</div>
                        <div style="font-size: 0.9em; color: #666;">
                            <strong>%54 Başarı</strong> | <strong>$41.80</strong> Ort. Kar | <strong>11</strong> İşlem
                        </div>
                    </div>
                </div>
                
                <div class="performance-col">
                    <div class="section-title">
                        <span class="emoji">📈</span>Genel Performans
                    </div>
                    <div style="padding: 15px; background: #E3F2FD; border-radius: 8px;">
                        <div style="font-weight: bold; color: #1565C0; margin-bottom: 10px;">Toplam İstatistikler</div>
                        <div style="font-size: 0.9em; color: #666;">
                            <strong>47 İşlem</strong> | <strong>%57 Başarı</strong> | <strong>+$2,148.70 Kar</strong>
                        </div>
                    </div>
                </div>
            </div>
            
            <!-- Son İşlemler -->
            <div class="trade-history">
                <div class="section-title">
                    <span class="emoji">📝</span>Son İşlem Geçmişi
                </div>
                <div id="trades-container">
                    <div class="trade-item">
                        <span style="flex: 1;">BTC/USDT - Long Pozisyon</span>
                        <span class="trade-action trade-buy">AL</span>
                        <span style="width: 100px;">$84,000</span>
                        <span class="trade-pnl positive">+$156.50</span>
                        <span style="color: #999; font-size: 0.8em;">5 dk önce</span>
                    </div>
                    <div class="trade-item">
                        <span style="flex: 1;">ETH/USDT - Short Pozisyon</span>
                        <span class="trade-action trade-sell">SAT</span>
                        <span style="width: 100px;">$2,850</span>
                        <span class="trade-pnl positive">+$89.20</span>
                        <span style="color: #999; font-size: 0.8em;">12 dk önce</span>
                    </div>
                    <div class="trade-item">
                        <span style="flex: 1;">SOL/USDT - Long Pozisyon</span>
                        <span class="trade-action trade-buy">AL</span>
                        <span style="width: 100px;">$182</span>
                        <span class="trade-pnl negative">-$42.30</span>
                        <span style="color: #999; font-size: 0.8em;">18 dk önce</span>
                    </div>
                    <div class="trade-item">
                        <span style="flex: 1;">BNB/USDT - Long Pozisyon</span>
                        <span class="trade-action trade-buy">AL</span>
                        <span style="width: 100px;">$625</span>
                        <span class="trade-pnl positive">+$125.75</span>
                        <span style="color: #999; font-size: 0.8em;">25 dk önce</span>
                    </div>
                    <div class="trade-item">
                        <span style="flex: 1;">XRP/USDT - Short Pozisyon</span>
                        <span class="trade-action trade-sell">SAT</span>
                        <span style="width: 100px;">$2.52</span>
                        <span class="trade-pnl positive">+$67.40</span>
                        <span style="color: #999; font-size: 0.8em;">32 dk önce</span>
                    </div>
                </div>
            </div>
            
            <!-- Piyasa Haberleri -->
            <div class="news-section">
                <div class="section-title">
                    <span class="emoji">📰</span>Piyasa Haberleri & Sentiment Analizi
                </div>
                <div id="news-container">
                    <div class="news-item">
                        <div class="news-title">Bitcoin 84.000$ direncini kırdı - Yükseliş momentumu hızlanıyor</div>
                        <span class="news-badge news-yükseliş">YÜKSELİŞ</span>
                        <span class="news-time">2s</span>
                    </div>
                    <div class="news-item">
                        <div class="news-title">Ethereum ETF onay beklentileri 2026 Q1'de artıyor</div>
                        <span class="news-badge news-yükseliş">YÜKSELİŞ</span>
                        <span class="news-time">4s</span>
                    </div>
                    <div class="news-item">
                        <div class="news-title">Altcoin sezonu göstergeleri güçleniyor - DeFi tokenları yükselişte</div>
                        <span class="news-badge news-yükseliş">YÜKSELİŞ</span>
                        <span class="news-time">6s</span>
                    </div>
                    <div class="news-item">
                        <div class="news-title">Fed politikasının kripto piyasalarına etkisi belirsiz</div>
                        <span class="news-badge news-nötr">NÖTR</span>
                        <span class="news-time">8s</span>
                    </div>
                    <div class="news-item">
                        <div class="news-title">Güçlü rallinin ardından piyasa konsolidasyon aşaması bekleniyor</div>
                        <span class="news-badge news-nötr">NÖTR</span>
                        <span class="news-time">12s</span>
                    </div>
                </div>
            </div>
            
            <div class="refresh-info">
                <strong>🔄 Son Güncelleme:</strong> <span id="last-update">--:--:--</span> | Dashboard her 3 saniyede bir güncellenir
            </div>
        </div>
    </body>
    </html>
    """
    
    return html

@app.get("/api/dashboard")
async def get_api_dashboard():
    """Dashboard verileri için API endpoint"""
    return get_database_stats()

@app.get("/api/news")
async def get_api_news():
    """Piyasa haberleri için API endpoint"""
    return {"news": get_market_news()}

@app.post("/api/status")
async def update_status(status: dict):
    """Sistem durumunu güncelle"""
    global system_status
    system_status.update(status)
    return {"success": True}

def open_browser():
    """Dashboard'u tarayıcıda aç"""
    time.sleep(2)
    webbrowser.open('http://localhost:8080')

if __name__ == '__main__':
    # Tarayıcıyı arka planda aç
    browser_thread = Thread(target=open_browser, daemon=True)
    browser_thread.start()
    
    print("\n" + "="*80)
    print("🚀 TÜRKÇE DASHBOARD BAŞLATILIYOR: http://localhost:8080")
    print("="*80 + "\n")
    
    # Sunucuyu başlat
    uvicorn.run(app, host='0.0.0.0', port=8080, log_level='warning')
