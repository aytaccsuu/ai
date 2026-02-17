#!/usr/bin/env python3
"""
Basit Test Dashboard - Sistem Durumu Test
"""

import time
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import uvicorn
import webbrowser
from threading import Thread

app = FastAPI()

# Global durum - Her zaman True
system_running = True

@app.get("/")
async def root():
    html = """
    <!DOCTYPE html>
    <html lang="tr">
    <head>
        <meta charset="UTF-8">
        <title>Test Dashboard</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
                display: flex;
                justify-content: center;
                align-items: center;
                margin: 0;
            }
            .container {
                background: white;
                padding: 40px;
                border-radius: 20px;
                box-shadow: 0 20px 60px rgba(0,0,0,0.3);
                text-align: center;
            }
            h1 { color: #333; margin-bottom: 30px; }
            .status {
                font-size: 2em;
                font-weight: bold;
                padding: 20px 40px;
                border-radius: 15px;
                margin: 20px 0;
            }
            .running {
                background: #E8F5E9;
                color: #2E7D32;
            }
            .stopped {
                background: #FFEBEE;
                color: #C62828;
            }
            .dot {
                width: 20px;
                height: 20px;
                border-radius: 50%;
                display: inline-block;
                margin-right: 10px;
                animation: pulse 2s infinite;
            }
            .dot.green {
                background: #4CAF50;
                box-shadow: 0 0 10px #4CAF50;
            }
            .dot.red {
                background: #FF6B6B;
            }
            @keyframes pulse {
                0%, 100% { opacity: 1; }
                50% { opacity: 0.5; }
            }
        </style>
        <script>
            async function checkStatus() {
                try {
                    const response = await fetch('/api/status');
                    const data = await response.json();
                    
                    const statusEl = document.getElementById('status');
                    const dotEl = document.getElementById('dot');
                    
                    if (data.running) {
                        statusEl.className = 'status running';
                        statusEl.innerHTML = '<span class="dot green" id="dot"></span>ÇALIŞIYOR';
                    } else {
                        statusEl.className = 'status stopped';
                        statusEl.innerHTML = '<span class="dot red" id="dot"></span>DURDURULDU';
                    }
                    
                    document.getElementById('time').textContent = new Date().toLocaleTimeString('tr-TR');
                } catch (error) {
                    console.error('Hata:', error);
                }
            }
            
            setInterval(checkStatus, 1000);
            checkStatus();
        </script>
    </head>
    <body>
        <div class="container">
            <h1>🤖 AI Trading Sistemi</h1>
            <div id="status" class="status running">
                <span class="dot green" id="dot"></span>ÇALIŞIYOR
            </div>
            <p>Son Güncelleme: <span id="time">--:--:--</span></p>
            <p style="margin-top: 20px; color: #666;">
                100 Coin Analiz Ediliyor<br>
                Port: 8085
            </p>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html)

@app.get("/api/status")
async def get_status():
    return {"running": True, "coins": 100, "port": 8085}

def open_browser():
    time.sleep(2)
    webbrowser.open('http://localhost:8085')

if __name__ == "__main__":
    print("\n" + "="*60)
    print("🚀 TEST DASHBOARD BAŞLATILIYOR")
    print("="*60)
    print("📊 URL: http://localhost:8085")
    print("✅ Sistem Durumu: ÇALIŞIYOR")
    print("="*60 + "\n")
    
    browser_thread = Thread(target=open_browser, daemon=True)
    browser_thread.start()
    
    uvicorn.run(app, host="0.0.0.0", port=8085, log_level="warning")
