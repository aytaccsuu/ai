"""
PROFESYONEL DASHBOARD V2 - OTONOM TRADING SISTEMI
Modern tema, 100 coin tracking, news feed, real-time data
"""

from flask import Flask, render_template, jsonify, request
from flask_cors import CORS
import ccxt
import requests
import os
import sqlite3
from db_utils import get_db_connection
from datetime import datetime, timedelta
import time
import threading
import json
from pathlib import Path
import logging
import traceback
from dotenv import load_dotenv

load_dotenv('config/.env')

# Create Flask app
app = Flask(__name__)
CORS(app)

# Logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database Logger
try:
    from dashboard_db_logger import db_logger
    DB_LOGGER_ENABLED = True
    logger.info("✅ Dashboard DB Logger enabled")
except Exception as e:
    logger.warning(f"⚠️ Dashboard DB Logger disabled: {e}")
    DB_LOGGER_ENABLED = False
    db_logger = None

# Position Persistence
try:
    from position_persistence import persist_open_positions, load_open_positions_from_db
    POSITION_PERSISTENCE_ENABLED = True
    logger.info("✅ Position Persistence enabled")
except Exception as e:
    logger.warning(f"⚠️ Position Persistence disabled: {e}")
    POSITION_PERSISTENCE_ENABLED = False

# AI Assistant
try:
    from ai_assistant import AIAssistant
    ai_assistant = AIAssistant()
    AI_AVAILABLE = True
    AI_MODEL = ai_assistant.groq_model if 'groq' in ai_assistant.available_providers else "Local / Fallback"
except Exception as e:
    logging.error(f"AI init error: {e}")
    ai_assistant = None
    AI_AVAILABLE = False
    AI_MODEL = "N/A"

import xml.etree.ElementTree as ET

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
    'macro_data': {},
    'economic_calendar': [],
    'safe_mode': {'is_safe': True},
    'coins_analyzed': 0,
    'active_ai_engine': 'Groq',
    'ai_available': AI_AVAILABLE,
    'ai_model': "Groq (llama-3.3-70b)",
    'last_update': datetime.now().isoformat(),
    'performance': {
        'total_trades': 0,
        'winning_trades': 0,
        'losing_trades': 0,
        'win_rate': 0.0,
        'total_pnl_usd': 0.0,
        'best_trade': 0.0,
        'worst_trade': 0.0
    },
    'market_overview': {
        'total_coins': 100,
        'coins_up': 0,
        'coins_down': 0,
        'avg_change_24h': 0.0
    },
    'top_performers': [],
    'top_100_coins': [],
    'news': []
}

# Dashboard persistent state file - survives restarts
DASHBOARD_STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'dashboard_state.json')

# Keys to persist across restarts (exclude volatile/time-based keys)
PERSISTENT_STATE_KEYS = [
    'balance_usd', 'portfolio_value', 'open_positions', 'recent_trades',
    'ai_decisions', 'performance', 'macro_data', 'economic_calendar',
    'safe_mode', 'coins_analyzed', 'news', 'market_overview',
    'top_performers', 'initial_capital', 'ai_lessons',
    'market_sentiment', 'whale_activity'
]

def _load_dashboard_state():
    """Load persisted state from disk on startup."""
    global system_state
    try:
        if os.path.exists(DASHBOARD_STATE_FILE):
            with open(DASHBOARD_STATE_FILE, 'r', encoding='utf-8') as f:
                saved = json.load(f)
            loaded = 0
            for key in PERSISTENT_STATE_KEYS:
                if key in saved and saved[key]:  # Don't overwrite with empty
                    system_state[key] = saved[key]
                    loaded += 1
            saved_ts = saved.get('_saved_at', 'unknown')
            logger.info(f"[STATE] Loaded {loaded} keys from dashboard_state.json (saved: {saved_ts})")
            # Log what we restored
            pos = system_state.get('open_positions', [])
            trades = system_state.get('recent_trades', [])
            ai_dec = system_state.get('ai_decisions', [])
            logger.info(f"[STATE] Restored: {len(pos)} positions, {len(trades)} trades, {len(ai_dec)} AI decisions")
    except Exception as e:
        logger.warning(f"[STATE] Could not load dashboard state: {e}")

def _save_dashboard_state():
    """Persist current state to disk."""
    try:
        os.makedirs(os.path.dirname(DASHBOARD_STATE_FILE), exist_ok=True)
        save_data = {'_saved_at': datetime.now().isoformat()}
        for key in PERSISTENT_STATE_KEYS:
            val = system_state.get(key)
            if val is not None:
                save_data[key] = val
        # Convert datetime objects
        json_str = json.dumps(save_data, indent=2, default=str)
        tmp = DASHBOARD_STATE_FILE + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            f.write(json_str)
        os.replace(tmp, DASHBOARD_STATE_FILE)
    except Exception as e:
        logger.warning(f"[STATE] Could not save dashboard state: {e}")

# Global price cache
latest_prices = {}

# API Response Cache (to reduce load)
api_cache = {
    'status': {'data': None, 'timestamp': None, 'ttl': 1},  # 1 second cache
    'top100': {'data': None, 'timestamp': None, 'ttl': 3},  # 3 seconds cache
}

# JSON file modification time cache
json_file_mtime = {'autonomous_stats': 0, 'monitoring_state': 0}

def get_cached_or_fetch(cache_key, fetch_func):
    """Helper to get cached data or fetch fresh if expired"""
    import time
    cache = api_cache.get(cache_key)
    if not cache:
        return fetch_func()

    now = time.time()
    if cache['timestamp'] and cache['data'] and (now - cache['timestamp']) < cache['ttl']:
        return cache['data']

    # Fetch fresh data
    fresh_data = fetch_func()
    cache['data'] = fresh_data
    cache['timestamp'] = now
    return fresh_data


def fetch_top_100_coins():
    """Fetch top 100 coins with real-time data from Binance with fallback endpoints"""
    # Alternative Binance base URLs for better reliability
    base_urls = [
        'https://api.binance.com',
        'https://api1.binance.com',
        'https://api2.binance.com',
        'https://api3.binance.com'
    ]
    
    for base_url in base_urls:
        try:
            # Using simple requests first to bypass ccxt complex init if it's failing
            ticker_url = f"{base_url}/api/v3/ticker/24hr"
            response = requests.get(ticker_url, timeout=10)
            
            if response.status_code == 200:
                tickers = response.json()
                
                # Filter USDT pairs
                coins = []
                for t in tickers:
                    symbol = t['symbol']
                    if symbol.endswith('USDT') and not any(x in symbol for x in ['UP', 'DOWN', 'BULL', 'BEAR']):
                        coins.append({
                            'symbol': symbol.replace('USDT', ''),
                            'price': float(t['lastPrice']),
                            'change_24h': float(t['priceChangePercent']),
                            'volume_24h': float(t['quoteVolume']),
                            'high_24h': float(t['highPrice']),
                            'low_24h': float(t['lowPrice'])
                        })
                
                # Sort by volume
                coins.sort(key=lambda x: x['volume_24h'], reverse=True)
                return coins
            else:
                logger.warning(f"Endpoint {base_url} returned status {response.status_code}")
                
        except Exception as e:
            logger.warning(f"Failed to fetch from {base_url}: {e}")
            continue
            
    logger.error("All Binance endpoints failed.")
    return []


# News cache to avoid repeated fetches
_news_cache = {'items': [], 'last_fetch': 0}

def fetch_crypto_news():
    """Fetch latest crypto news - RSS feeds with 5-minute cache"""
    import time as _t
    global _news_cache
    
    # Return cache if fresh (< 5 minutes)
    if _news_cache["items"] and (_t.time() - _news_cache["last_fetch"]) < 300:
        return _news_cache["items"]
    
    news = []
    
    # 1. Try RSS feeds (fast, reliable)
    rss_sources = [
        ("CoinDesk", "https://www.coindesk.com/arc/outboundfeeds/rss/", "CRYPTO"),
        ("Cointelegraph", "https://cointelegraph.com/rss", "CRYPTO"),
        ("CryptoNews", "https://cryptonews.com/news/feed/", "CRYPTO"),
        ("Decrypt", "https://decrypt.co/feed", "CRYPTO"),
        ("Bloomberg HT", "https://www.bloomberght.com/rss", "ECONOMY"),
    ]
    
    try:
        import feedparser
        for source_name, url, category in rss_sources:
            try:
                feed = feedparser.parse(url)
                count = 0
                for entry in feed.entries:
                    if count >= 4:
                        break
                    title = entry.get("title", "")
                    link = entry.get("link", entry.get("url", ""))
                    pub = entry.get("published", entry.get("updated", ""))
                    if title and len(title) > 10:
                        # Convert published to ISO format
                        pub_iso = ""
                        try:
                            import email.utils
                            parsed_time = email.utils.parsedate_to_datetime(pub)
                            pub_iso = parsed_time.isoformat()
                        except Exception:
                            pub_iso = pub
                        news.append({
                            "title": title,
                            "source": source_name,
                            "url": link,
                            "published_at": pub_iso,
                            "category": category
                        })
                        count += 1
            except Exception as rss_e:
                logger.debug(f"RSS fetch error ({source_name}): {rss_e}")
    except ImportError:
        logger.warning("feedparser not installed, skipping RSS")
    
    # 2. Try DB fallback if RSS gives too few
    if len(news) < 5:
        try:
            import sqlite3
            _script_dir = os.path.dirname(os.path.abspath(__file__))
            db_path = os.path.join(_script_dir, "data", "trading_autonomous.db")
            if not os.path.exists(db_path):
                db_path = "data/trading_autonomous.db"
            conn = sqlite3.connect(db_path, timeout=5)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT title, source, url, created_at as published_at FROM news_data ORDER BY created_at DESC LIMIT 10")
            rows = cursor.fetchall()
            for r in rows:
                d = dict(r)
                if d not in news:
                    news.append(d)
            conn.close()
        except Exception as db_e:
            logger.debug(f"DB news fetch error: {db_e}")
    
    if news:
        _news_cache["items"] = news[:20]
        _news_cache["last_fetch"] = _t.time()
        return news[:20]
    
    return []




def fetch_fear_greed_index():
    """Fetch Fear & Greed Index with historical data"""
    try:
        from market_sentiment import MarketSentiment
        sentiment = MarketSentiment()
        return sentiment.get_fear_greed_index()
    except Exception as e:
        logger.error(f"Error fetching Fear & Greed Index: {e}")
    return None


def fetch_btc_dominance():
    """Fetch BTC Dominance with enriched data"""
    try:
        from market_sentiment import MarketSentiment
        sentiment = MarketSentiment()
        return sentiment.get_btc_dominance()
    except Exception as e:
        logger.error(f"Error fetching BTC Dominance: {e}")
    return None


# HTML Template with modern dark theme and Turkish Localization
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI Trading Terminal - Türkçe</title>
    <link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@300;400;500;600;700&family=IBM+Plex+Mono:wght@400;500;600&display=swap" rel="stylesheet">
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        :root {
            /* TradingView + Binance Color Scheme */
            --bg-primary: #0B0E11; --bg-secondary: #131722; --bg-elevated: #1E222D; --bg-hover: #2A2E39;
            --border-primary: #2B2F3A; --border-secondary: #1A1D28;
            --text-primary: #D1D4DC; --text-secondary: #787B86; --text-tertiary: #4C5266;
            --accent-yellow: #F0B90B; --accent-green: #0ECB81; --accent-red: #F6465D; --accent-blue: #2962FF;
            --success: #0ECB81; --danger: #F6465D;
        }
        body {
            font-family: 'IBM Plex Sans', -apple-system, BlinkMacSystemFont, sans-serif;
            background: var(--bg-primary); color: var(--text-primary);
            font-size: 13px; line-height: 1.5; overflow: hidden; height: 100vh;
        }
        .container { max-width: 100%; height: 100vh; display: flex; flex-direction: column; }
        
        /* Header */
        .header {
            background: var(--bg-secondary); border-bottom: 1px solid var(--border-primary);
            padding: 0 16px; height: 50px; display: flex; align-items: center; justify-content: space-between;
        }
        .logo { font-family: monospace, monospace; font-size: 16px; font-weight: 600; display: flex; align-items: center; gap: 8px; }
        .logo-icon { width: 24px; height: 24px; background: linear-gradient(135deg, var(--accent-yellow), var(--accent-blue)); border-radius: 4px; }
        .header-nav { display: flex; gap: 24px; align-items: center; }
        .nav-item { color: var(--text-secondary); cursor: pointer; transition: color 0.2s; }
        .nav-item:hover { color: var(--text-primary); }
        .status-indicator { display: flex; align-items: center; gap: 6px; font-size: 12px; color: var(--text-secondary); }
        .status-dot { width: 6px; height: 6px; background: var(--success); border-radius: 50%; animation: pulse 2s infinite; }
        @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.5; } }
        @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }

        /* Grid Layout */
        .main-grid {
            flex: 1; display: grid;
            grid-template-columns: 280px 1fr;
            grid-template-rows: 200px 1fr;
            gap: 1px; background: var(--border-secondary); overflow: hidden;
        }
        .panel { background: var(--bg-secondary); overflow: hidden; display: flex; flex-direction: column; }
        .panel-header { padding: 8px 16px; border-bottom: 1px solid var(--border-primary); display: flex; justify-content: space-between; align-items: center; min-height: 40px; }
        .panel-title { font-size: 12px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px; }
        .panel-content { flex: 1; overflow-y: auto; padding: 12px; }
        
        /* Scrollbar */
        ::-webkit-scrollbar { width: 6px; height: 6px; }
        ::-webkit-scrollbar-track { background: var(--bg-secondary); }
        ::-webkit-scrollbar-thumb { background: var(--bg-hover); border-radius: 3px; }

        /* Specific Panels */
        .portfolio-panel { grid-column: 1; grid-row: 1; }
        .watchlist-panel { grid-column: 1; grid-row: 2; }
        .content-panel { grid-column: 2; grid-row: 1 / span 2; }


        /* Portfolio */
        .portfolio-panel .panel-header { min-height: 32px; padding: 4px 12px; }
        .portfolio-panel .panel-title { font-size: 11px; }
        .portfolio-panel .panel-content { padding: 8px 12px; overflow-y: hidden; } 
        
        .portfolio-main { background: var(--bg-elevated); border-radius: 6px; padding: 8px; margin-bottom: 6px; }
        .portfolio-label { font-size: 9px; color: var(--text-secondary); text-transform: uppercase; margin-bottom: 0; }
        .portfolio-value { font-family: monospace, monospace; font-size: 20px; line-height: 1.2; font-weight: 600; margin: 1px 0; }
        .portfolio-change { font-size: 10px; font-weight: 500; }
        
        .portfolio-stats { display: grid; grid-template-columns: 1fr 1fr; gap: 4px; }
        .stat-item { background: var(--bg-elevated); border-radius: 4px; padding: 4px 8px; }
        .stat-label { font-size: 8px; color: var(--text-secondary); margin-bottom: 0; }
        .stat-value { font-family: monospace, monospace; font-size: 11px; font-weight: 600; }

        /* Market Cards */
        .market-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; }
        .market-card { background: var(--bg-elevated); border-radius: 6px; padding: 12px; cursor: pointer; transition: background 0.2s; }
        .market-card:hover { background: var(--bg-hover); }
        .market-symbol { font-size: 10px; color: var(--text-secondary); margin-bottom: 4px; }
        .market-name { font-weight: 600; font-size: 12px; margin-bottom: 8px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
        .market-price { font-family: monospace, monospace; font-size: 15px; font-weight: 600; }
        .market-change { font-size: 11px; font-weight: 500; }

        /* Fear & BTC Dom */
        .fear-container { text-align: center; padding: 5px; display: flex; flex-direction: column; height: 100%; justify-content: center;}
        .fear-gauge-container { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
        .fear-circle-small { width: 60px; height: 60px; border-radius: 50%; border: 4px solid var(--bg-elevated); display: flex; align-items: center; justify-content: center; margin: 0 auto; }
        .fear-val-small { font-family: monospace; font-size: 18px; font-weight: 700; }
        .btc-dom-box { background: var(--bg-elevated); padding: 8px; border-radius: 4px; margin-top: 8px; }
        .btc-dom-label { font-size: 10px; color: var(--text-secondary); margin-bottom: 2px; }
        .btc-dom-value { font-family: monospace; font-weight: 600; font-size: 16px; color: var(--accent-yellow); }

        /* Watchlist */
        .watchlist-row { display: flex; justify-content: space-between; padding: 8px 0; border-bottom: 1px solid var(--border-primary); cursor: pointer; }
        .watchlist-row:hover { background: var(--bg-hover); }
        .watchlist-symbol { font-weight: 600; font-size: 12px; }
        .watchlist-price { font-family: monospace, monospace; font-size: 12px; text-align: right; }

        /* Content/Signals */
        .content-tabs { display: flex; border-bottom: 1px solid var(--border-primary); padding: 0 12px; }
        .tab { padding: 10px 16px; font-size: 12px; font-weight: 500; color: var(--text-secondary); cursor: pointer; border-bottom: 2px solid transparent; }
        .tab.active { color: var(--text-primary); border-bottom-color: var(--accent-yellow); }
        .signal-card { background: var(--bg-elevated); border-radius: 6px; padding: 12px; margin-bottom: 8px; border-left: 3px solid var(--text-tertiary); }
        .signal-card.buy { border-left-color: var(--success); }
        .signal-card.sell { border-left-color: var(--danger); }
        .signal-header { display: flex; justify-content: space-between; margin-bottom: 8px; }
        .signal-type { padding: 2px 6px; border-radius: 3px; font-size: 10px; font-weight: 600; text-transform: uppercase; }
        .buy .signal-type { background: rgba(14, 203, 129, 0.15); color: var(--success); }
        .sell .signal-type { background: rgba(246, 70, 93, 0.15); color: var(--danger); }
        .signal-reason { font-size: 11px; color: var(--text-secondary); line-height: 1.4; }

        /* Utils */
        .positive { color: var(--success); }
        .negative { color: var(--danger); }
        
        /* AI Smart Monitoring Pulse */
        @keyframes pulse-blue {
            0% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(41, 98, 255, 0.7); }
            70% { transform: scale(1); box-shadow: 0 0 0 6px rgba(41, 98, 255, 0); }
            100% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(41, 98, 255, 0); }
        }
        .pulse-blue {
            display: inline-block;
            width: 8px;
            height: 8px;
            background: var(--accent-blue);
            border-radius: 50%;
            animation: pulse-blue 2s infinite;
            margin-right: 4px;
        }
        
        /* Whale & News */
        .whale-section { background: var(--bg-elevated); border-radius: 6px; padding: 12px; margin-bottom: 10px; }
        .whale-sentiment-label { font-family: monospace, monospace; font-size: 18px; font-weight: 700; text-align: center; margin-bottom: 4px; }
        .news-item { padding: 10px 0; border-bottom: 1px solid var(--border-primary); }
        .news-title { font-size: 11px; margin-bottom: 4px; }
        .news-meta { font-size: 9px; color: var(--text-secondary); }

        /* AI Status Badge */
        .ai-status-badge { 
            background: rgba(41, 98, 255, 0.1); border: 1px solid rgba(41, 98, 255, 0.3); 
            color: var(--accent-blue); padding: 4px 8px; border-radius: 4px; font-size: 11px; font-weight: 600;
            display: flex; align-items: center; gap: 6px;
        }
    </style>
</head>
<body>
    <div class="container">
        <!-- Header -->
        <div class="header">
            <div class="logo">
                <div class="logo-icon"></div>
                AI TRADING TERMINAL
            </div>
            <div class="header-nav">
                <div class="ai-status-badge">
                    <span style="font-size: 14px;">🤖</span>
                    <span id="ai-engine-display">AI Yükleniyor...</span>
                </div>
                <!-- <div class="nav-item">Dashboard</div> -->
                <!-- <div class="nav-item">Portföy</div> -->
                <div class="status-indicator">
                    <div class="status-dot"></div>
                    <span id="system-status">AKTİF</span>
                </div>
            </div>
        </div>

        <!-- Main Grid -->
        <div class="main-grid">
            <!-- Portfolio Panel -->
            <div class="panel portfolio-panel">
                <div class="panel-header">
                    <div class="panel-title">PORTFÖY ÖZETİ</div>
                </div>
                <div class="panel-content">
                    <div class="portfolio-main">
                        <div class="portfolio-label">Toplam Değer (Tahmini)</div>
                        <div class="portfolio-value" id="portfolio-total">$0.00</div>
                        <div class="portfolio-change" id="portfolio-pnl">...</div>
                    </div>
                    <div class="portfolio-stats">
                        <div class="stat-item">
                            <div class="stat-label">Nakit (USDT)</div>
                            <div class="stat-value" id="balance-cash">$0.00</div>
                        </div>
                        <div class="stat-item">
                            <div class="stat-label">İşlem Sayısı</div>
                            <div class="stat-value" id="total-trades">0</div>
                        </div>
                        <div class="stat-item">
                            <div class="stat-label">Başarı Oranı</div>
                            <div class="stat-value" id="win-rate">0%</div>
                        </div>
                        <div class="stat-item">
                            <div class="stat-label">En İyi İşlem</div>
                            <div class="stat-value" id="best-trade">0%</div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Watchlist Panel -->
            <div class="panel watchlist-panel">
                <div class="panel-header">
                    <div class="panel-title">COIN LİSTESİ (TOP 100)</div>
                </div>
                <div class="panel-content">
                    <div id="watchlist-container">
                        <!-- Filled via JS -->
                    </div>
                </div>
            </div>

            <!-- Content Panel - AI Signals -->
            <div class="panel content-panel">
                <div class="content-tabs">
                    <div class="tab" onclick="showTab('signals')">AI SİNYALLERİ</div>
                    <div class="tab active" onclick="showTab('positions')">AÇIK POZİSYONLAR</div>
                    <div class="tab" onclick="showTab('macro')">🌍 MAKRO</div>
                    <div class="tab" onclick="showTab('history')">İŞLEM GEÇMİŞİ</div>
                    <div class="tab" onclick="showTab('watchlist')">GÖZLEM (WATCH)</div>
                    <div class="tab" onclick="showTab('report')">📊 RAPOR</div>
                </div>
                <div class="panel-content" id="signals-container" style="display:none;">
                    <!-- Filled via JS -->
                </div>
                <div class="panel-content" id="positions-container" style="display:block;">
                    <div id="orders-container">
                        <!-- Orders via JS -->
                        <div style="text-align: center; color: var(--text-secondary); padding: 20px;">
                            <div style="display: inline-block; width: 20px; height: 20px; border: 3px solid var(--border-primary); border-top-color: var(--accent-blue); border-radius: 50%; animation: spin 1s linear infinite;"></div>
                            <div style="margin-top: 10px;">Pozisyonlar yükleniyor...</div>
                        </div>
                    </div>
                </div>
                <div class="panel-content" id="macro-container" style="display:none;">
                     <div style="text-align: center; color: var(--text-secondary); padding: 20px;">Makro veriler yükleniyor...</div>
                </div>
                <div class="panel-content" id="history-container" style="display:none;">
                    <!-- Filled via JS -->
                </div>
                <div class="panel-content" id="watchlist-ai-container" style="display:none;">
                    <!-- Filled via JS -->
                </div>
                <div class="panel-content" id="report-container" style="display:none;">
                    <div style="text-align: center; color: var(--text-secondary); padding: 20px;">Rapor yükleniyor...</div>
                </div>
            </div>

        </div>
    </div>

    <!-- Chart Modal - TradingView -->
    <div id="chart-modal" style="display:none; position:fixed; top:0; left:0; width:100%; height:100%; background:rgba(0,0,0,0.85); z-index:999; justify-content:center; align-items:center;">
        <div style="width:95%; height:90%; background:#131722; border-radius:12px; padding:0; position:relative; overflow:hidden; border: 1px solid rgba(255,255,255,0.1);">
            <div style="display:flex; justify-content:space-between; align-items:center; padding:12px 16px; background:rgba(255,255,255,0.03); border-bottom:1px solid rgba(255,255,255,0.06);">
                <div style="display:flex; align-items:center; gap:12px;">
                    <span id="chart-symbol-title" style="font-weight:700; font-size:16px; color:#d1d4dc; font-family:monospace;"></span>
                    <div id="chart-timeframes" style="display:flex; gap:4px;">
                        <button class="tf-btn" onclick="changeTimeframe('1')" style="padding:4px 10px; border:none; border-radius:4px; font-size:11px; cursor:pointer; background:rgba(255,255,255,0.06); color:#787b86; font-weight:600;">1d</button>
                        <button class="tf-btn" onclick="changeTimeframe('5')" style="padding:4px 10px; border:none; border-radius:4px; font-size:11px; cursor:pointer; background:rgba(255,255,255,0.06); color:#787b86; font-weight:600;">5d</button>
                        <button class="tf-btn" onclick="changeTimeframe('15')" style="padding:4px 10px; border:none; border-radius:4px; font-size:11px; cursor:pointer; background:rgba(255,255,255,0.06); color:#787b86; font-weight:600;">15d</button>
                        <button class="tf-btn active" onclick="changeTimeframe('60')" style="padding:4px 10px; border:none; border-radius:4px; font-size:11px; cursor:pointer; background:rgba(41,98,255,0.3); color:#2962ff; font-weight:600;">1s</button>
                        <button class="tf-btn" onclick="changeTimeframe('240')" style="padding:4px 10px; border:none; border-radius:4px; font-size:11px; cursor:pointer; background:rgba(255,255,255,0.06); color:#787b86; font-weight:600;">4s</button>
                        <button class="tf-btn" onclick="changeTimeframe('D')" style="padding:4px 10px; border:none; border-radius:4px; font-size:11px; cursor:pointer; background:rgba(255,255,255,0.06); color:#787b86; font-weight:600;">1G</button>
                        <button class="tf-btn" onclick="changeTimeframe('W')" style="padding:4px 10px; border:none; border-radius:4px; font-size:11px; cursor:pointer; background:rgba(255,255,255,0.06); color:#787b86; font-weight:600;">1H</button>
                    </div>
                </div>
                <button onclick="document.getElementById('chart-modal').style.display='none'" style="background:none; border:none; color:#787b86; cursor:pointer; font-size:22px; padding:4px 8px; border-radius:4px; transition:all 0.2s;" onmouseover="this.style.color='#d1d4dc';this.style.background='rgba(255,255,255,0.06)'" onmouseout="this.style.color='#787b86';this.style.background='none'">✕</button>
            </div>
            <div id="chart-content" style="width:100%; height:calc(100% - 50px);"></div>
        </div>
    </div>

    <script>
        // Formatting Utilities
        const fmtMoney = (val) => new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(val);
        const fmtPct = (val) => (typeof val === 'number' ? (val >= 0 ? '+' : '') + val.toFixed(2) + '%' : '0.00%');
        const getColor = (val) => val >= 0 ? 'positive' : 'negative';

        // Safe DOM Helpers
        function safeSetText(id, value) {
            const el = document.getElementById(id);
            if (el) el.textContent = value;
        }
        function safeSetClass(id, className) {
            const el = document.getElementById(id);
            if (el) el.className = className;
        }

        // Translation Helper (Simple Map)
        const trMap = {
            'Net Long': 'Net Uzun (Alış)', 'Net Short': 'Net Kısa (Satış)', 'Neutral': 'Nötr',
            'Strong Buy': 'Güçlü Al', 'Buy': 'Al', 'Sell': 'Sat', 'Strong Sell': 'Güçlü Sat', 'Hold': 'Tut',
            'Greed': 'Açgözlülük', 'Extreme Greed': 'Aşırı Açgözlülük', 'Fear': 'Korku', 'Extreme Fear': 'Aşırı Korku'
        };
        const t = (text) => trMap[text] || text;

        // 1. Update Dashboard (Status, Portfolio, Stats, Trades, Signals)
        function updateDashboard() {
            fetch('/api/status')
                .then(r => r.json())
                .then(data => {
                    // Update AI Badge
                    if(data.active_ai_engine) {
                        document.getElementById('ai-engine-display').textContent = data.active_ai_engine.toUpperCase();
                    }

                    // Portfolio - LIVE PnL Calculation
                    // Calculate unrealized PnL from open positions with current prices
                    let totalUnrealizedPnl = 0;
                    if (data.open_positions && data.open_positions.length > 0) {
                        data.open_positions.forEach(pos => {
                            totalUnrealizedPnl += (pos.pnl_usd || 0);
                        });
                    }
                    
                    const initCap = data.initial_capital || 500;
                    
                    // Use Backend Calculated Portfolio (includes Margin + PnL + Balance)
                    const livePortfolioValue = data.portfolio_value || (data.balance_usd + totalUnrealizedPnl);
                    
                    const pnlVal = livePortfolioValue - initCap;
                    const pnlPct = (pnlVal / initCap) * 100;
                    
                    safeSetText('portfolio-total', fmtMoney(livePortfolioValue));
                    const pnlEl = document.getElementById('portfolio-pnl');
                    if (pnlEl) {
                        pnlEl.textContent = `${fmtMoney(pnlVal)} (${fmtPct(pnlPct)})`;
                        pnlEl.className = 'portfolio-change ' + getColor(pnlVal);
                    }

                    // MACRO & CALENDAR POPULATION
                    const macroContainer = document.getElementById('macro-container');
                    if (macroContainer && data.macro_data) {
                        // RE-ORGANIZED LAYOUT
                        let html = '<div style="display:grid; grid-template-columns: repeat(2, 1fr); gap: 15px;">';

                        // 1. MACRO (1st Column)
                        html += '<div><h4 style="margin-bottom:10px; color:var(--text-primary); font-size:12px;">📈 MAKRO EKONOMİK GÖRÜNÜM</h4>';
                        html += '<div style="background:var(--bg-elevated); padding:15px; border-radius:8px; height: 180px; overflow-y:auto;">';
                        if (data.macro_data && Object.keys(data.macro_data).length > 0) {
                            Object.entries(data.macro_data).forEach(function(entry) {
                                var key = entry[0], val = entry[1];
                                if (key === 'timestamp') return;
                                var displayValue = '--';
                                var changeValue = '';
                                var color = 'var(--text-secondary)';
                                if (typeof val === 'object' && val !== null) {
                                    displayValue = val.value || '--';
                                    var change = val.change_pct || 0;
                                    if (change !== 0) {
                                        changeValue = ' (' + (change > 0 ? '+' : '') + change.toFixed(2) + '%)';
                                        color = change > 0 ? 'var(--success)' : 'var(--danger)';
                                    }
                                } else if (typeof val === 'number') { displayValue = val.toFixed(2);
                                } else if (typeof val === 'string') { displayValue = val; }
                                html += '<div style="display:flex; justify-content:space-between; margin-bottom:8px; border-bottom:1px solid var(--border-primary); padding-bottom:4px;">' +
                                    '<span style="color:var(--text-secondary); font-size:10px;">' + String(key).toUpperCase() + '</span>' +
                                    '<span style="font-family:monospace; font-weight:600; font-size:11px; color:' + color + ';">' + displayValue + changeValue + '</span>' +
                                '</div>';
                            });
                        } else { html += '<div style="text-align:center; color:var(--text-secondary); font-size:11px;">Yükleniyor...</div>'; }
                        html += '</div></div>';

                        // 2. SENTIMENT (2nd Column)
                        html += '<div><h4 style="margin-bottom:10px; color:var(--text-primary); font-size:12px;">🎭 MARKET SENTIMENT</h4>';
                        html += '<div style="background:var(--bg-elevated); padding:15px; border-radius:8px; height: 180px;">';
                        if (data.market_sentiment && data.market_sentiment.fear_greed) {
                            const fg = data.market_sentiment.fear_greed;
                            const fgValue = fg.value || 0;
                            const fgClass = fg.turkish_class || fg.classification || 'Bilinmiyor';
                            const color = fgValue < 25 ? 'var(--danger)' : (fgValue > 75 ? 'var(--success)' : 'var(--accent-yellow)');
                            html += `<div style="text-align:center; margin-bottom:10px;">
                                        <div style="font-size:24px; font-weight:700; color:${color}; margin-bottom:4px;">${fgValue}</div>
                                        <div style="font-size:11px; color:var(--text-secondary);">${fgClass}</div>
                                     </div>`;
                            let btcDom = 0;
                            if (data.market_sentiment.btc_dom_data && data.market_sentiment.btc_dom_data.btc) btcDom = data.market_sentiment.btc_dom_data.btc;
                            else if (data.market_sentiment.btc_dominance) btcDom = typeof data.market_sentiment.btc_dominance === 'object' ? (data.market_sentiment.btc_dominance.btc || 0) : data.market_sentiment.btc_dominance;
                            if (btcDom > 0) {
                                html += `<div style="border-top:1px solid var(--border-secondary); padding-top:8px; display:flex; justify-content:space-between; align-items:center;">
                                            <div style="font-size:10px; color:var(--text-secondary);">BTC Dominance</div>
                                            <div style="font-family:monospace; font-weight:600; font-size:12px;">${Number(btcDom).toFixed(1)}%</div>
                                         </div>`;
                            }
                        } else { html += '<div style="text-align:center; color:var(--text-secondary); font-size:11px;">Yükleniyor...</div>'; }
                        html += '</div></div>';

                        // 3. WHALE (3rd Column)
                        html += '<div><h4 style="margin-bottom:10px; color:var(--text-primary); font-size:12px;">🐋 BALİNA HAREKETLERİ</h4>';
                        html += '<div style="background:var(--bg-elevated); padding:15px; border-radius:8px; height: 180px;">';
                        if (data.whale_activity && Object.keys(data.whale_activity).length > 0) {
                           const w = data.whale_activity;
                           const sentiment = w.sentiment || w.whale_sentiment || 'NEUTRAL';
                           let sColor = 'var(--text-secondary)';
                           if(sentiment.includes('BUY')) sColor = 'var(--success)';
                           if(sentiment.includes('SELL')) sColor = 'var(--danger)';
                           html += `<div style="text-align:center; margin-bottom:10px;">
                                    <div style="font-size:16px; font-weight:700; color:${sColor}; margin-bottom:5px;">${sentiment}</div>
                                    <div style="font-size:11px;">Skor: <strong>${w.sentiment_score || 0}</strong></div>
                                    </div>`;
                           const buyVol = w.buy_volume_formatted || (w.buy_pressure_usd ? `$${Number(w.buy_pressure_usd).toLocaleString()}` : '$0');
                           const sellVol = w.sell_volume_formatted || (w.sell_pressure_usd ? `$${Number(w.sell_pressure_usd).toLocaleString()}` : '$0');
                           html += `<div style="display:grid; grid-template-columns: 1fr 1fr; gap:5px; margin-top:10px;">
                                    <div style="text-align:center; background:rgba(14,203,129,0.1); padding:5px; border-radius:4px;"><div style="font-size:9px; color:var(--success);">ALIM</div><div style="font-size:10px; font-weight:600;">${buyVol}</div></div>
                                    <div style="text-align:center; background:rgba(246,70,93,0.1); padding:5px; border-radius:4px;"><div style="font-size:9px; color:var(--danger);">SATIM</div><div style="font-size:10px; font-weight:600;">${sellVol}</div></div>
                                    </div>`;
                        } else { html += '<div style="text-align:center; color:var(--text-secondary); font-size:11px; padding:20px;">Yükleniyor...</div>'; }
                        html += '</div></div>';

                        // 4. ECONOMIC CALENDAR (Full Width)
                        html += '<div style="grid-column: span 3; margin-top: 10px;">';
                        html += '<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">';
                        html += '<h4 style="color:var(--text-primary); font-size:12px; margin:0;">EKONOMIK TAKVIM</h4>';
                        html += '<a href="https://tr.investing.com/economic-calendar/" target="_blank" style="font-size:10px; color:var(--accent-blue); text-decoration:none;">tr.investing.com</a>';
                        html += '</div>';
                        html += '<div style="background:var(--bg-elevated); border-radius:8px; overflow:hidden;">';

                        // Safe mode banner
                        if (data.safe_mode && !data.safe_mode.is_safe) {
                            var smReason = String(data.safe_mode.reason || '').replace(/[<>]/g, '');
                            html += '<div style="background:rgba(246,70,93,0.2); color:#F6465D; padding:8px 12px; font-weight:600; font-size:11px;">SAFE MODE AKTIF: ' + smReason + '</div>';
                        } else {
                            html += '<div style="background:rgba(14,203,129,0.1); color:#0ECB81; padding:6px 12px; font-size:10px; font-weight:600;">SAFE MODE PASIF</div>';
                        }

                        // ForexFactory data table
                        if (data.economic_calendar && data.economic_calendar.length > 0) {
                            html += '<table style="width:100%; border-collapse:collapse; font-size:11px;">';
                            html += '<thead><tr style="border-bottom:1px solid var(--border-primary); color:var(--text-tertiary); font-size:10px;">' +
                                '<th style="padding:6px 8px; text-align:left; font-weight:500;">SAAT (TR)</th>' +
                                '<th style="padding:6px 8px; text-align:left; font-weight:500;">KUR</th>' +
                                '<th style="padding:6px 8px; text-align:left; font-weight:500;">ETKİ</th>' +
                                '<th style="padding:6px 8px; text-align:left; font-weight:500;">OLAY</th>' +
                                '<th style="padding:6px 8px; text-align:right; font-weight:500;">BEKLENTI</th>' +
                                '<th style="padding:6px 8px; text-align:right; font-weight:500;">ÖNCEKİ</th>' +
                                '<th style="padding:6px 8px; text-align:right; font-weight:500;">GERÇEK</th>' +
                                '</tr></thead><tbody>';

                            data.economic_calendar.forEach(function(ev) {
                                var impColor = ev.impact === 'High' ? 'var(--danger)' : ev.impact === 'Medium' ? 'var(--accent-yellow)' : 'var(--text-tertiary)';
                                var impLabel = ev.impact === 'High' ? 'YÜK' : ev.impact === 'Medium' ? 'ORT' : 'DUS';
                                var dateParts = String(ev.date || '').split('T');
                                var timeStr = dateParts.length > 1 ? dateParts[1].substring(0,5) : dateParts[0].substring(5);
                                var dateStr = dateParts[0] || '';
                                var rowBg = ev.impact === 'High' ? 'background:rgba(246,70,93,0.04);' : '';
                                var actualTxt = ev.actual || '';
                                var actualColor = '';
                                if (actualTxt && ev.forecast) {
                                    var a = parseFloat(actualTxt), f = parseFloat(ev.forecast);
                                    if (!isNaN(a) && !isNaN(f)) actualColor = a >= f ? 'color:var(--success);' : 'color:var(--danger);';
                                }
                                html += '<tr style="border-bottom:1px solid var(--border-secondary);' + rowBg + '">' +
                                    '<td style="padding:5px 8px; color:var(--text-secondary); white-space:nowrap;">' + timeStr + '<br><span style="font-size:9px;opacity:0.6;">' + dateStr + '</span></td>' +
                                    '<td style="padding:5px 8px; font-weight:700; font-size:11px;">' + (ev.currency || '') + '</td>' +
                                    '<td style="padding:5px 8px;"><span style="color:' + impColor + '; font-weight:600; font-size:10px;">' + impLabel + '</span></td>' +
                                    '<td style="padding:5px 8px; color:var(--text-primary);">' + String(ev.title || '') + '</td>' +
                                    '<td style="padding:5px 8px; text-align:right; color:var(--text-secondary);">' + (ev.forecast || '—') + '</td>' +
                                    '<td style="padding:5px 8px; text-align:right; color:var(--text-secondary);">' + (ev.previous || '—') + '</td>' +
                                    '<td style="padding:5px 8px; text-align:right; font-weight:600;' + actualColor + '">' + (actualTxt || '—') + '</td>' +
                                    '</tr>';
                            });
                            html += '</tbody></table>';
                        } else {
                            // Fallback: Investing.com iframe
                            html += '<iframe src="https://sslecal2.investing.com?columns=exc_flags,exc_currency,exc_importance,exc_actual,exc_forecast,exc_previous&importance=2,3&features=datepicker,timezone&countries=5,72,4,25&calType=week&timeZone=55&lang=10" width="100%" height="500" frameborder="0" allowtransparency="true" marginwidth="0" marginheight="0" style="display:block;"></iframe>';
                        }
                        html += '</div></div>';

                        // 5. NEWS (Full Width)
                        html += '<div style="grid-column: span 3; margin-top: 20px;"><h4 style="margin-bottom:10px; color:var(--text-primary); font-size:12px;">📰 GÜNCEL HABERLER (KRİPTO & EKONOMİ)</h4>';
                        html += '<div style="background:var(--bg-elevated); padding:15px; border-radius:8px; min-height: 250px;">';
                        html += '<div id="news-grid-container" style="display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 15px;">';
                        const newsList = data.news || []; 
                        if (newsList.length > 0) {
                            newsList.forEach(n => {
                                let timeStr = '';
                                try {
                                    if(n.published_at) timeStr = new Date(n.published_at).toLocaleTimeString('tr-TR', {hour:'2-digit', minute:'2-digit'});
                                    else if(n.published) timeStr = new Date(n.published).toLocaleTimeString('tr-TR', {hour:'2-digit', minute:'2-digit'});
                                } catch(e) {}
                                html += `<div style="background: rgba(255,255,255,0.03); border-radius: 6px; padding: 12px; border: 1px solid var(--border-primary); display: flex; flex-direction: column; justify-content: space-between;">
                                    <div style="font-size:12px; font-weight:600; line-height:1.4; margin-bottom:8px;">
                                        <a href="${n.url}" target="_blank" style="color:var(--text-primary); text-decoration:none;">${n.title}</a>
                                    </div>
                                    <div style="display:flex; justify-content:space-between; font-size:10px; color:var(--text-secondary); align-items: center;">
                                        <span style="background: var(--bg-hover); padding: 2px 6px; border-radius: 4px; font-weight:600;">${n.source || n.category || 'HABER'}</span>
                                        <span>${timeStr}</span>
                                    </div>
                                </div>`;
                            });
                        } else { html += '<div style="grid-column: span 2; text-align:center; color:var(--text-secondary); padding:40px;">Haber verisi yüklenemiyor. Lütfen bekleyin...</div>'; }
                        html += '</div></div></div>';

                        html += '</div>'; // End Grid
                        macroContainer.innerHTML = html;
                    } 

                    // Stats
                    document.getElementById('balance-cash').textContent = fmtMoney(data.balance_usd);
                    
                    if(data.performance) {
                        safeSetText('total-trades', data.performance.total_trades || 0);
                        safeSetText('win-rate', (data.performance.win_rate || 0).toFixed(1) + '%');
                        
                        const bestTradeEl = document.getElementById('best-trade');
                        if (bestTradeEl) {
                            bestTradeEl.textContent = fmtPct(data.performance.best_trade || 0);
                            bestTradeEl.className = 'stat-value ' + getColor(data.performance.best_trade || 0);
                        }
                    }

                    // Open Orders
                    const ordersContainer = document.getElementById('orders-container');
                    if (data.open_positions && data.open_positions.length > 0) {
                        ordersContainer.innerHTML = data.open_positions.map(function(pos) {
                            const pDec = (pos.entry_price || 0) < 1 ? 6 : 2;
                            const sideColor = pos.side === 'BUY' ? 'rgba(14,203,129,0.15)' : 'rgba(246,70,93,0.15)';
                            const sideTextColor = pos.side === 'BUY' ? 'var(--success)' : 'var(--danger)';
                            const trailingHtml = pos.trailing_active && pos.trailing_stop_pnl != null
                                ? '<div style="font-size: 9px; color: #ff9800; margin-top: 4px; font-weight:600;">Kar Koruma: +$' + (pos.trailing_stop_pnl || 0).toFixed(2) + '</div>'
                                : '';
                            const monitorHtml = pos.smart_monitoring
                                ? '<div style="font-size: 9px; color: var(--accent-blue); margin-top: 4px;">AI Izlemede (' + (pos.last_check || '') + ')</div>'
                                : '';
                            const pnlSign = (pos.pnl_usd || 0) >= 0 ? '+' : '';
                            return '<div class="order-card" style="background: var(--bg-elevated); border-radius: 6px; padding: 12px; margin-bottom: 8px; border: 1px solid var(--border-primary); display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 12px; align-items: center;">' +
                                '<div>' +
                                    '<div style="font-family:monospace; font-weight: 600; font-size: 14px;">' + (pos.symbol || '') + ' <span style="font-size: 10px; color: var(--text-secondary);">' + (pos.leverage || '') + 'x</span></div>' +
                                    '<div style="font-size: 10px; padding: 2px 6px; border-radius: 3px; background: ' + sideColor + '; color: ' + sideTextColor + '; font-weight: 600; display: inline-block; margin-top: 4px;">' + (pos.side || '') + '</div>' +
                                    trailingHtml + monitorHtml +
                                '</div>' +
                                '<div style="display: grid; grid-template-columns: 1fr 1fr; gap: 4px; font-size: 11px;">' +
                                    '<div style="color: var(--text-secondary);">Giris</div>' +
                                    '<div style="text-align: right; font-family:monospace;">$' + (pos.entry_price || 0).toFixed(pDec) + '</div>' +
                                    '<div style="color: var(--text-secondary);">Guncel</div>' +
                                    '<div style="text-align: right; font-family:monospace; font-weight: 600;">$' + (pos.current_price || 0).toFixed(pDec) + '</div>' +
                                    '<div style="color: var(--text-secondary);">Buyukluk</div>' +
                                    '<div style="text-align: right; font-family:monospace;">$' + (pos.position_size_usd || pos.size_usd || 0).toFixed(0) + '</div>' +
                                    '<div style="color: var(--success); opacity: 0.8;">TP</div>' +
                                    '<div style="text-align: right; font-family:monospace; color: var(--success);">$' + (pos.take_profit || 0).toFixed(pDec) + '</div>' +
                                    '<div style="color: var(--danger); opacity: 0.8;">SL</div>' +
                                    '<div style="text-align: right; font-family:monospace; color: var(--danger);">$' + (pos.stop_loss || 0).toFixed(pDec) + '</div>' +
                                    '<div style="color: #ff9800; opacity: 0.9;">LIQ</div>' +
                                    '<div style="text-align: right; font-family:monospace; color: #ff9800; font-weight: 600;">$' + (pos.liquidation_price || 0).toFixed(pDec) + '</div>' +
                                '</div>' +
                                '<div style="text-align: right;">' +
                                    '<div style="font-size: 10px; color: var(--text-secondary);">Kar/Zarar</div>' +
                                    '<div style="font-family:monospace; font-size: 14px; font-weight: 700;" class="' + getColor(pos.pnl_pct || 0) + '">' + fmtPct(pos.pnl_pct || 0) + '</div>' +
                                    '<div style="font-family:monospace; font-size: 11px; font-weight: 600;" class="' + getColor(pos.pnl_usd || 0) + '">' + pnlSign + (pos.pnl_usd || 0).toFixed(2) + '</div>' +
                                    '<div style="font-size: 10px; color: var(--text-secondary); margin-top: 4px;">' + (pos.hold_time || '') + '</div>' +
                                '</div>' +
                            '</div>';
                        }).join('');
                    } else {
                        ordersContainer.innerHTML = '<div style="text-align: center; color: var(--text-secondary); padding: 20px;">Acik islem yok</div>';
                    }

                    // AI Signals - BUY/SELL first (by confidence), then HOLD (by timestamp)
                    const signalsContainer = document.getElementById('signals-container');
                    if (data.ai_decisions && data.ai_decisions.length > 0) {
                        const actionPriority = (sig) => { const act=(sig.action||'').toUpperCase(); return act==='BUY'?0:act==='SELL'?1:2; };
                        const sortedSignals = [...data.ai_decisions].sort((a, b) => {
                            const pa=actionPriority(a), pb=actionPriority(b);
                            if (pa !== pb) return pa - pb;
                            if (pa<2) return (b.confidence||0)-(a.confidence||0);
                            const ta=a.timestamp?new Date(a.timestamp).getTime():0;
                            const tb=b.timestamp?new Date(b.timestamp).getTime():0;
                            return tb-ta;
                        });
                        signalsContainer.innerHTML = sortedSignals.map(sig => {
                            const type = sig.action.toUpperCase(); // BUY/SELL/HOLD
                            const typeTr = t(sig.action);
                            const typeClass = type === 'BUY' ? 'buy' : (type === 'SELL' ? 'sell' : 'hold');
                            const livePrice = sig.current_price ? `$${sig.current_price.toLocaleString(undefined, {minimumFractionDigits: sig.current_price < 1 ? 4 : 2})}` : '';
                            const conf = ((sig.confidence || 0) * 100).toFixed(0);
                            const confColor = sig.confidence >= 0.88 ? 'var(--success)' : sig.confidence >= 0.82 ? 'var(--accent-yellow)' : 'var(--text-secondary)';

                            // ── Indicators breakdown ───────────────────────────────
                            const ind = sig.indicators_used || {};
                            const rsi = ind.rsi != null ? ind.rsi.toFixed(0) : '—';
                            const rsiColor = ind.rsi > 70 ? 'var(--danger)' : ind.rsi < 30 ? 'var(--success)' : 'var(--text-primary)';
                            const macd = ind.macd_hist != null ? (ind.macd_hist >= 0 ? '+' : '') + ind.macd_hist.toFixed(4) : '—';
                            const macdColor = ind.macd_hist > 0 ? 'var(--success)' : ind.macd_hist < 0 ? 'var(--danger)' : 'var(--text-secondary)';
                            const stoch = ind.stoch_k != null ? ind.stoch_k.toFixed(0) : '—';
                            const atr = ind.atr_pct != null ? ind.atr_pct.toFixed(2) + '%' : '—';
                            const vol = ind.volume_spike != null ? ind.volume_spike.toFixed(2) + 'x' : '—';
                            const volColor = ind.volume_spike > 1.5 ? 'var(--accent-yellow)' : 'var(--text-primary)';
                            const bbPos = ind.bb_pos != null ? ind.bb_pos.toFixed(0) + '%' : '—';
                            const fg = ind.fear_greed != null ? ind.fear_greed : '—';
                            const vwap = ind.vwap_dist != null ? (ind.vwap_dist >= 0 ? '+' : '') + ind.vwap_dist.toFixed(2) + '%' : '—';
                            const p24h = ind.price_change_24h != null ? (ind.price_change_24h >= 0 ? '+' : '') + ind.price_change_24h.toFixed(2) + '%' : '—';
                            const p24hColor = ind.price_change_24h > 0 ? 'var(--success)' : ind.price_change_24h < 0 ? 'var(--danger)' : 'var(--text-primary)';
                            const bbSqueeze = sig.bb_squeeze ? '<span style="color:var(--accent-yellow);font-size:9px;"> BB-SQ</span>' : '';
                            const trendTxt = ind.trend || '—';

                            // ── MTF badges ─────────────────────────────────────────
                            const mtf = sig.mtf || {};
                            const mtfBadge = (tf, val) => {
                                const c = val === 'BULL' ? 'var(--success)' : val === 'BEAR' ? 'var(--danger)' : 'var(--text-secondary)';
                                return `<span style="font-size:9px;padding:1px 4px;border-radius:3px;background:${c}20;color:${c};border:1px solid ${c}40;">${tf}:${val||'?'}</span>`;
                            };

                            // ── Signal lists ────────────────────────────────────────
                            const bullSigs = sig.bull_signals || [];
                            const bearSigs = sig.bear_signals || [];
                            const sc = sig.signal_counts || {};
                            const nBull = sc.bull || 0;
                            const nBear = sc.bear || 0;

                            const makeSigList = (sigs, color) => sigs.length
                                ? sigs.map(s => `<div style="color:${color};font-size:9px;padding:1px 0;">• ${s}</div>`).join('')
                                : '';

                            const sigSection = (bullSigs.length || bearSigs.length) ? `
                                <div style="display:grid;grid-template-columns:1fr 1fr;gap:4px;margin:6px 0;padding:6px;background:var(--bg-base);border-radius:4px;">
                                    <div>
                                        <div style="font-size:9px;color:var(--success);font-weight:600;margin-bottom:2px;">↑ BULL (${nBull})</div>
                                        ${makeSigList(bullSigs, 'var(--success)')}
                                    </div>
                                    <div>
                                        <div style="font-size:9px;color:var(--danger);font-weight:600;margin-bottom:2px;">↓ BEAR (${nBear})</div>
                                        ${makeSigList(bearSigs, 'var(--danger)')}
                                    </div>
                                </div>` : '';

                            // ── Lesson badge ────────────────────────────────────────
                            const lesson = sig.last_lesson;
                            const winRate = sig.win_rate_str || '';
                            const lessonBadge = lesson ? `
                                <div style="margin-top:5px;padding:5px 6px;background:rgba(255,200,50,0.07);border-left:2px solid var(--accent-yellow);border-radius:0 3px 3px 0;font-size:9px;color:var(--text-secondary);">
                                    <span style="color:var(--accent-yellow);font-weight:600;">DERS: </span>${lesson.substring(0,120)}${lesson.length>120?'…':''}
                                </div>` : '';

                            const winBadge = winRate ? `<span style="font-size:9px;color:var(--text-secondary);margin-left:6px;">${winRate}</span>` : '';

                            // ── Leverage / sizing ───────────────────────────────────
                            const lev = sig.leverage ? `${sig.leverage}x` : '';
                            const sl = sig.stop_loss_pct ? `-${sig.stop_loss_pct.toFixed(1)}%` : '';
                            const tp = sig.take_profit_pct ? `+${sig.take_profit_pct.toFixed(1)}%` : '';
                            const posSize = sig.position_size_pct ? `${sig.position_size_pct.toFixed(0)}%` : '';

                            return `
                                <div class="signal-card ${typeClass}" style="margin-bottom:6px;padding:8px;">
                                    <!-- Row 1: Header -->
                                    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;">
                                        <div style="display:flex;align-items:center;gap:6px;">
                                            <span style="font-family:monospace;font-weight:700;font-size:12px;">${sig.symbol}</span>
                                            ${bbSqueeze}
                                            ${winBadge}
                                        </div>
                                        <div style="display:flex;align-items:center;gap:6px;">
                                            ${livePrice ? `<span style="font-size:10px;color:var(--text-secondary);">${livePrice}</span>` : ''}
                                            <span class="signal-type">${typeTr}</span>
                                            <span style="font-size:11px;font-weight:700;color:${confColor};">${conf}%</span>
                                        </div>
                                    </div>

                                    <!-- Row 2: Confidence bar (thin) -->
                                    <div style="height:3px;background:var(--bg-base);border-radius:2px;margin-bottom:5px;">
                                        <div style="width:${conf}%;height:100%;background:${confColor};border-radius:2px;"></div>
                                    </div>

                                    <!-- Row 3: MTF + SL/TP + TREND inline -->
                                    <div style="display:flex;flex-wrap:wrap;gap:3px;margin-bottom:5px;align-items:center;">
                                        ${mtfBadge('4h', mtf['4h'])}
                                        ${mtfBadge('1h', mtf['1h'])}
                                        ${mtfBadge('15m', mtf['15m'])}
                                        ${lev ? `<span style="font-size:9px;padding:1px 4px;border-radius:3px;background:rgba(255,255,255,0.05);color:var(--text-secondary);border:1px solid var(--border-secondary);">LEV ${lev}</span>` : ''}
                                        ${posSize ? `<span style="font-size:9px;padding:1px 4px;border-radius:3px;background:rgba(255,255,255,0.05);color:var(--text-secondary);border:1px solid var(--border-secondary);">SIZE ${posSize}</span>` : ''}
                                        ${sl ? `<span style="font-size:9px;padding:1px 4px;border-radius:3px;background:rgba(255,70,70,0.1);color:var(--danger);">SL ${sl}</span>` : ''}
                                        ${tp ? `<span style="font-size:9px;padding:1px 4px;border-radius:3px;background:rgba(70,255,120,0.1);color:var(--success);">TP ${tp}</span>` : ''}
                                        <span style="font-size:9px;color:var(--text-tertiary);">TREND:${trendTxt}</span>
                                    </div>

                                    <!-- Row 4: Two-column layout: indicators LEFT, signals RIGHT -->
                                    <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;margin-bottom:4px;">
                                        <!-- Indicators 4x2 -->
                                        <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:2px;font-size:9px;">
                                            <div style="background:var(--bg-base);padding:2px 3px;border-radius:3px;">
                                                <div style="color:var(--text-tertiary);">RSI</div>
                                                <div style="color:${rsiColor};font-weight:600;">${rsi}</div>
                                            </div>
                                            <div style="background:var(--bg-base);padding:2px 3px;border-radius:3px;">
                                                <div style="color:var(--text-tertiary);">MACD</div>
                                                <div style="color:${macdColor};font-weight:600;font-size:8px;">${macd}</div>
                                            </div>
                                            <div style="background:var(--bg-base);padding:2px 3px;border-radius:3px;">
                                                <div style="color:var(--text-tertiary);">Stoch</div>
                                                <div style="color:var(--text-primary);font-weight:600;">${stoch}</div>
                                            </div>
                                            <div style="background:var(--bg-base);padding:2px 3px;border-radius:3px;">
                                                <div style="color:var(--text-tertiary);">ATR</div>
                                                <div style="color:var(--text-primary);font-weight:600;">${atr}</div>
                                            </div>
                                            <div style="background:var(--bg-base);padding:2px 3px;border-radius:3px;">
                                                <div style="color:var(--text-tertiary);">Vol</div>
                                                <div style="color:${volColor};font-weight:600;">${vol}</div>
                                            </div>
                                            <div style="background:var(--bg-base);padding:2px 3px;border-radius:3px;">
                                                <div style="color:var(--text-tertiary);">BB%</div>
                                                <div style="color:var(--text-primary);font-weight:600;">${bbPos}</div>
                                            </div>
                                            <div style="background:var(--bg-base);padding:2px 3px;border-radius:3px;">
                                                <div style="color:var(--text-tertiary);">F&G</div>
                                                <div style="color:var(--accent-yellow);font-weight:600;">${fg}</div>
                                            </div>
                                            <div style="background:var(--bg-base);padding:2px 3px;border-radius:3px;">
                                                <div style="color:var(--text-tertiary);">24h</div>
                                                <div style="color:${p24hColor};font-weight:600;">${p24h}</div>
                                            </div>
                                        </div>
                                        <!-- Bull/Bear signals RIGHT -->
                                        <div style="display:grid;grid-template-columns:1fr 1fr;gap:4px;font-size:9px;">
                                            <div>
                                                <div style="color:var(--success);font-weight:600;margin-bottom:2px;">↑ BULL (${nBull})</div>
                                                ${makeSigList(bullSigs, 'var(--success)')}
                                            </div>
                                            <div>
                                                <div style="color:var(--danger);font-weight:600;margin-bottom:2px;">↓ BEAR (${nBear})</div>
                                                ${makeSigList(bearSigs, 'var(--danger)')}
                                            </div>
                                        </div>
                                    </div>

                                    <!-- Row 5: Reasoning (compact) -->
                                    <div style="font-size:10px;color:var(--text-secondary);line-height:1.3;border-top:1px solid var(--border-secondary);padding-top:4px;">${sig.reasoning}</div>

                                    <!-- Lesson + footer -->
                                    ${lessonBadge}
                                    <div style="display:flex;justify-content:space-between;margin-top:3px;font-size:9px;color:var(--text-tertiary);">
                                        <span>VWAP ${vwap}</span>
                                        <span>${sig.timestamp && sig.timestamp.includes('T') ? new Date(sig.timestamp).toLocaleTimeString() : (sig.timestamp || '')}</span>
                                    </div>
                                </div>
                            `;
                        }).join('');
                    } else {
                        signalsContainer.innerHTML = '<div style="text-align: center; color: var(--text-secondary); padding: 20px;">AI sinyali bekleniyor...</div>';
                    }

                     // History
                    const histContainer = document.getElementById('history-container');
                     if (data.recent_trades && data.recent_trades.length > 0) {
                        histContainer.innerHTML = data.recent_trades.map(t => {
                            const livePrice = t.current_price ? `$${t.current_price.toLocaleString(undefined, {minimumFractionDigits: t.current_price < 1 ? 4 : 2})}` : '';
                            return `
                            <div class="signal-card ${t.profit_pct >= 0 ? 'buy' : 'sell'}" style="border-left-color: ${t.profit_pct >= 0 ? 'var(--success)' : 'var(--danger)'}">
                                <div class="signal-header">
                                    <div style="font-family: monospace; font-weight: 600;">${t.symbol} <span style="font-size: 10px; color: var(--text-secondary); opacity: 0.8;">${t.leverage || '1'}x</span></div>
                                    <div style="text-align:right;">
                                        <div style="font-size: 11px; font-weight: 600;" class="${getColor(t.profit_pct)}">${fmtPct(t.profit_pct)}</div>
                                        ${livePrice ? `<div style="font-size: 10px; color: var(--text-secondary); margin-top: 2px;">Güncel: ${livePrice}</div>` : ''}
                                    </div>
                                </div>
                                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 4px; font-size: 10px; margin-bottom: 4px; color: var(--text-secondary);">
                                    <div>Giriş: <span style="font-family: monospace; color: var(--text-primary);">$${(t.entry_price || 0).toFixed(t.entry_price < 1 ? 6 : 2)}</span></div>
                                    <div style="text-align: right;">Çıkış: <span style="font-family: monospace; color: var(--text-primary);">$${(t.exit_price || 0).toFixed(t.exit_price < 1 ? 6 : 2)}</span></div>
                                </div>
                                <div style="display: flex; justify-content: space-between; font-size: 11px; padding-top: 4px; border-top: 1px solid var(--border-secondary);">
                                    <span style="color: var(--text-secondary);">Kar/Zarar</span>
                                    <div style="font-family: monospace; font-weight: 600; color: ${t.profit_usd >= 0 ? 'var(--success)' : 'var(--danger)'};">
                                        ${t.profit_usd >= 0 ? '+' : ''}${(t.profit_usd || 0).toFixed(2)}
                                    </div>
                                </div>
                                ${t.loss_analysis ? `<div style="margin-top:6px;padding:8px;background:rgba(255,50,50,0.15);border-radius:6px;font-size:11px;color:var(--danger);font-weight:700;border:1px solid var(--danger);box-shadow: 0 2px 4px rgba(0,0,0,0.2);">
                                    <div style="display:flex;align-items:center;gap:6px;margin-bottom:4px;border-bottom:1px solid rgba(255,50,50,0.3);padding-bottom:4px;">
                                        <span style="font-size:14px;">🛑</span> AI KAYIP ANALİZİ
                                    </div>
                                    <div style="opacity:0.9;font-style:italic;">"${t.loss_analysis}"</div>
                                </div>` : ''}
                            </div>
                        `}).join('');
                     } else {
                          histContainer.innerHTML = '<div style="text-align: center; color: var(--text-secondary); padding: 20px;">Geçmiş işlem yok</div>';
                     }

                    // Watchlist - AI Monitoring
                    const watchlistContainer = document.getElementById('watchlist-ai-container');
                    if (data.monitoring_list && data.monitoring_list.length > 0) {
                        // Güvene göre sırala
                        const sorted = [...data.monitoring_list].sort((a,b) => (b.confidence||0) - (a.confidence||0));
                        watchlistContainer.innerHTML = sorted.map(w => {
                            const timeAgo   = w.timestamp ? Math.floor((new Date() - new Date(w.timestamp)) / 60000) + ' dk önce' : '';
                            const dominant  = w.dominant || 'MIXED';
                            const domColor  = dominant === 'BULL' ? 'var(--accent-green)' : dominant === 'BEAR' ? 'var(--accent-red)' : 'var(--accent-yellow)';
                            const sc        = w.signal_counts || {};
                            const mtf       = w.mtf || {};
                            const conf      = ((w.confidence || 0) * 100).toFixed(0);
                            const isPending = (w.reasoning || '').includes('PENDING CONFIRMATION');
                            const labelText = isPending ? 'ONAY BEKLİYOR' : 'WATCH';
                            const labelColor= isPending ? 'var(--accent-yellow)' : 'var(--accent-blue)';
                            const labelBg   = isPending ? 'rgba(255,179,0,0.12)' : 'rgba(41,98,255,0.1)';
                            const priceStr  = w.current_price && w.current_price > 0
                                ? `$${Number(w.current_price).toLocaleString(undefined, {minimumFractionDigits: w.current_price < 1 ? 4 : 2})}`
                                : '';
                            return `
                                <div class="signal-card" style="border-left: 3px solid ${domColor};">
                                    <div class="signal-header">
                                        <div>
                                            <div style="font-family:monospace; font-weight:600; font-size:13px;">${w.symbol}</div>
                                            <div style="font-size:10px; color:${domColor}; font-weight:600; margin-top:2px;">
                                                ${dominant} | ${sc.bull||0}↑ ${sc.bear||0}↓
                                            </div>
                                        </div>
                                        <div style="text-align:right;">
                                            <div style="font-size:10px; font-weight:600; color:${labelColor}; background:${labelBg}; padding:2px 6px; border-radius:3px;">${labelText}</div>
                                            ${priceStr ? `<div style="font-size:11px; font-family:monospace; margin-top:3px;">${priceStr}</div>` : ''}
                                        </div>
                                    </div>
                                    <div style="display:flex; gap:12px; margin:5px 0; font-size:10px; color:var(--text-secondary);">
                                        <span>Güven: <b style="color:var(--accent-blue)">${conf}%</b></span>
                                        ${mtf['4h'] ? '<span>4h:<b style="color:' + (mtf['4h']==='BULL'?'var(--accent-green)':mtf['4h']==='BEAR'?'var(--accent-red)':'var(--text-secondary)') + '">' + mtf['4h'] + '</b></span>' : ''}
                                        ${mtf['1h'] ? `<span>1h:<b>${mtf['1h']}</b></span>` : ''}
                                        ${mtf['15m'] ? `<span>15m:<b>${mtf['15m']}</b></span>` : ''}
                                    </div>
                                    <div class="signal-reason" style="color:var(--text-primary); opacity:0.85; font-size:10px;">${(w.reasoning||'').substring(0,120)}</div>
                                    <div style="text-align:right; font-size:9px; color:var(--text-secondary); margin-top:4px;">${timeAgo}</div>
                                </div>
                            `;
                        }).join('');
                    } else {
                        watchlistContainer.innerHTML = `
                            <div style="text-align:center; color:var(--text-secondary); padding:30px 20px;">
                                <div style="font-size:28px; margin-bottom:8px;">👀</div>
                                <div style="font-weight:600; margin-bottom:4px;">Gözlem listesi boş</div>
                                <div style="font-size:11px; opacity:0.7;">Bot tarama yaparken yakın sinyalli<br>coinler buraya eklenir</div>
                            </div>`;
                    }

                });
        }

        // 2. Market Overview & Watchlist
        function updateTop100() {
            fetch('/api/top100')
                .then(r => r.json())
                .then(data => {
                    const coins = data.coins || [];
                    const watchlist = document.getElementById('watchlist-container');
                    
                    if (coins.length === 0) {
                        watchlist.innerHTML = '<div style="padding:10px;text-align:center;color:var(--text-secondary);">Veri yükleniyor veya bulunamadı...</div>';
                        return;
                    }

                    // Separate Active vs Market
                    const activeCoins = coins.filter(c => c.is_open);
                    const marketCoins = coins.filter(c => !c.is_open);

                    const renderCoin = (c, isActive) => {
                        // Safe Data Access
                        const symbol = (c.symbol || '???').replace('/USDT', '').replace('/', '').toUpperCase();
                        const rawSymbol = c.symbol ? c.symbol.replace('/USDT', '').replace('/', '').toLowerCase() : 'generic';
                        const price = parseFloat(c.price || 0);
                        const change = parseFloat(c.change_24h || 0);
                        const volume = parseFloat(c.volume_24h || 0);
                        
                        // Icon
                        const iconUrl = `https://raw.githubusercontent.com/spothq/cryptocurrency-icons/master/128/color/${rawSymbol}.png`;
                        
                        // Active Style (Removed individual row style, moved to container)
                        const rowStyle = isActive ? 'padding: 8px 4px;' : '';
                        
                        return `
                            <div class="watchlist-row" onclick="showChart('${symbol}')" style="align-items: center; gap: 10px; ${rowStyle}">
                                <img src="${iconUrl}" onerror="this.src='https://raw.githubusercontent.com/spothq/cryptocurrency-icons/master/128/color/generic.png';this.onerror=null;" style="width: 24px; height: 24px; flex-shrink: 0; border-radius: 50%;">
                                <div style="flex: 1; overflow: hidden;">
                                    <div class="watchlist-symbol" style="white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">${symbol}</div>
                                    <div style="font-size: 10px; color: var(--text-secondary);">Hacim ${(volume/1000000).toFixed(1)}M</div>
                                </div>
                                <div style="text-align: right; white-space: nowrap;">
                                    <div class="watchlist-price">$${price.toLocaleString(undefined, {minimumFractionDigits: price < 1 ? 4 : 2, maximumFractionDigits: price < 1 ? 6 : 2})}</div>
                                    <div style="font-size: 11px; font-weight: 500;" class="${getColor(change)}">${fmtPct(change)}</div>
                                </div>
                            </div>
                        `;
                    };
                    
                    let html = '';
                    
                    if (activeCoins.length > 0) {
                        html += `
                            <div style="border: 1px solid var(--danger); background: rgba(246,70,93,0.05); border-radius: 6px; padding: 6px; margin: 8px 4px 12px 0;">
                                <div style="font-size:10px; font-weight:700; color:var(--danger); margin-bottom:6px; letter-spacing:0.5px; display:flex; align-items:center; gap:4px;">
                                    <span style="width:6px; height:6px; background:var(--danger); border-radius:50%; display:inline-block;"></span>
                                    AÇIK İŞLEMLER
                                </div>
                                ${activeCoins.map(c => renderCoin(c, true)).join('')}
                            </div>
                        `;
                    }
                    
                    html += `<div style="font-size:10px; font-weight:700; color:var(--text-secondary); margin:4px 0 4px 8px; letter-spacing:0.5px;">PİYASA (TOP 100)</div>`;
                    html += marketCoins.map(c => renderCoin(c, false)).join('');

                    watchlist.innerHTML = html;
                })
                .catch(e => {
                    console.error("Top 100 Error:", e);
                });
        }

        // 3. Fear & Greed & BTC Dominance
        function updateSentiment() {
            fetch('/api/market_sentiment')
                .then(r => r.json())
                .then(data => {
                    if(data.fear_greed) {
                        const fg = data.fear_greed;
                        safeSetText('fear-value', fg.value);
                        safeSetText('fear-status', t(fg.value_classification));
                        const fearStatusEl = document.getElementById('fear-status');
                        if (fearStatusEl) {
                             fearStatusEl.style.color = fg.value < 25 ? 'var(--danger)' : (fg.value > 75 ? 'var(--success)' : 'var(--accent-yellow)');
                        }
                        
                        // Circle Color
                        const color = fg.value < 25 ? 'var(--danger)' : (fg.value > 75 ? 'var(--success)' : 'var(--accent-yellow)');
                        const fearCircleEl = document.getElementById('fear-circle');
                        if (fearCircleEl) {
                            fearCircleEl.style.borderColor = color;
                        }
                    }
                    if(data.btc_dominance) {
                         const domVal = typeof data.btc_dominance === 'object' ? data.btc_dominance.btc : data.btc_dominance;
                         safeSetText('btc-dominance', domVal.toFixed(1) + '%');
                    }
                });
        }

        // Tabs
        function showTab(tabName) {
            document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
            event.target.classList.add('active');
            
            const containers = ['signals-container','positions-container','history-container','watchlist-ai-container','report-container','macro-container'];
            containers.forEach(c => { const el = document.getElementById(c); if(el) el.style.display = 'none'; });
            
            if(tabName === 'signals') document.getElementById('signals-container').style.display = 'block';
            else if(tabName === 'positions') document.getElementById('positions-container').style.display = 'block';
            else if(tabName === 'watchlist') document.getElementById('watchlist-ai-container').style.display = 'block';
            else if(tabName === 'macro') document.getElementById('macro-container').style.display = 'block';
            else if(tabName === 'report') { document.getElementById('report-container').style.display = 'block'; loadDailyReport(); }
            else document.getElementById('history-container').style.display = 'block';
        }

        // Daily PnL Report
        function loadDailyReport() {
            fetch('/api/daily-report')
                .then(r => r.json())
                .then(data => {
                    const container = document.getElementById('report-container');
                    if (!data.days || data.days.length === 0) {
                        container.innerHTML = '<div style="text-align:center;color:var(--text-secondary);padding:20px;">Henüz işlem geçmişi yok</div>';
                        return;
                    }
                    
                    // Portfolio Summary (New!)
                    let html = '';
                    if (data.portfolio) {
                        const pf = data.portfolio;
                        const pfColor = pf.total_pnl >= 0 ? 'var(--success)' : 'var(--danger)';
                        html += `
                        <div style="display:grid;grid-template-columns:1fr 1fr 1fr 1fr;gap:8px;margin-bottom:8px;">
                            <div style="background:var(--bg-secondary);padding:10px;border-radius:6px;border:1px solid var(--border-primary);">
                                <div style="font-size:10px;color:var(--text-secondary);">BAŞLANGIÇ BAKİYESİ</div>
                                <div style="font-family:monospace;font-weight:700;font-size:13px;color:var(--text-primary);">$${pf.initial_balance.toFixed(2)}</div>
                            </div>
                            <div style="background:var(--bg-secondary);padding:10px;border-radius:6px;border:1px solid var(--border-primary);">
                                <div style="font-size:10px;color:var(--text-secondary);">GÜNCEL BAKİYE</div>
                                <div style="font-family:monospace;font-weight:700;font-size:13px;color:var(--accent-primary);">$${pf.current_balance.toFixed(2)}</div>
                            </div>
                            <div style="background:var(--bg-secondary);padding:10px;border-radius:6px;border:1px solid ${pfColor};">
                                <div style="font-size:10px;color:var(--text-secondary);">NET KAR/ZARAR</div>
                                <div style="font-family:monospace;font-weight:700;font-size:13px;color:${pfColor};">${pf.total_pnl >= 0 ? '+' : ''}$${pf.total_pnl.toFixed(2)} (${pf.total_pnl_pct >= 0 ? '+' : ''}${pf.total_pnl_pct.toFixed(1)}%)</div>
                            </div>
                            <div style="background:var(--bg-secondary);padding:10px;border-radius:6px;border:1px solid var(--border-primary);">
                                <div style="font-size:10px;color:var(--text-secondary);">AYLIK HACİM</div>
                                <div style="font-family:monospace;font-weight:700;font-size:13px;color:var(--text-primary);">$${(data.month_volume || 0).toLocaleString()}</div>
                            </div>
                        </div>`;
                    }

                    // Monthly Summaries Row (Existing)
                    const wrColor = data.month_win_rate >= 50 ? 'var(--success)' : 'var(--danger)';
                    html += `
                    <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px;margin-bottom:12px;">
                        <div style="background:var(--bg-tertiary);padding:8px;border-radius:6px;text-align:center;">
                            <div style="font-size:10px;color:var(--text-secondary);">AYLIK PNL</div>
                            <div style="font-family:monospace;font-weight:700;font-size:14px;color:${data.month_pnl >= 0 ? 'var(--success)' : 'var(--danger)'};">
                                ${data.month_pnl >= 0 ? '+' : ''}$${data.month_pnl.toFixed(2)}
                            </div>
                        </div>
                        <div style="background:var(--bg-tertiary);padding:8px;border-radius:6px;text-align:center;">
                            <div style="font-size:10px;color:var(--text-secondary);">WIN RATE</div>
                            <div style="font-weight:700;font-size:14px;color:${wrColor};">
                                ${data.month_win_rate.toFixed(1)}%
                            </div>
                        </div>
                        <div style="background:var(--bg-tertiary);padding:8px;border-radius:6px;text-align:center;">
                            <div style="font-size:10px;color:var(--text-secondary);">TOPLAM İŞLEM</div>
                            <div style="font-weight:700;font-size:14px;">${data.month_trades}</div>
                            <div style="font-size:9px;color:var(--text-secondary);">${data.month_wins}W / ${data.month_losses}L</div>
                        </div>
                    </div>
                    
                    <div style="font-size:11px;color:var(--text-secondary);margin-bottom:8px;padding-left:4px;">${data.month_label} Detayları</div>`;
                    
                    // Daily rows
                    data.days.forEach((day, idx) => {
                        const isProfit = day.total_pnl >= 0;
                        const pnlColor = isProfit ? 'var(--success)' : 'var(--danger)';
                        const dayId = 'day-detail-' + idx;
                        const winRateColor = day.win_rate >= 50 ? 'var(--success)' : 'var(--danger)';
                        
                        html += `<div style="margin-bottom:6px;">
                            <div onclick="document.getElementById('${dayId}').style.display = document.getElementById('${dayId}').style.display === 'none' ? 'block' : 'none'" 
                                 style="cursor:pointer;padding:10px 12px;background:var(--bg-secondary);border-radius:6px;display:flex;justify-content:space-between;align-items:center;border-left:3px solid ${pnlColor};transition:all 0.2s;" 
                                 onmouseover="this.style.background='var(--bg-tertiary)'" onmouseout="this.style.background='var(--bg-secondary)'">
                                <div style="display:flex;align-items:center;gap:12px;">
                                    <span style="font-weight:600;font-size:13px;">${day.date_label}</span>
                                    <span style="font-size:10px;background:rgba(255,255,255,0.05);padding:2px 6px;border-radius:4px;">${day.trade_count} işlem</span>
                                    <span style="font-size:10px;color:${winRateColor};font-weight:600;">WR: ${day.win_rate.toFixed(0)}%</span>
                                </div>
                                <div style="font-family:monospace;font-weight:700;font-size:14px;color:${pnlColor};">
                                    ${isProfit ? '+' : ''}$${day.total_pnl.toFixed(2)}
                                </div>
                            </div>
                            <div id="${dayId}" style="display:none;padding:8px;background:rgba(0,0,0,0.2);margin-top:2px;border-radius:0 0 6px 6px;">
                                <!-- Day Stats -->
                                <div style="display:flex;gap:15px;margin-bottom:8px;padding-bottom:8px;border-bottom:1px solid var(--border-secondary);font-size:10px;">
                                    <div style="flex:1;">
                                        <div style="color:var(--text-secondary);">Long Başarısı</div>
                                        <div><b style="color:${day.long_stats.pnl >= 0 ? 'var(--success)' : 'var(--danger)'};">${day.long_stats.pnl >= 0 ? '+' : ''}$${day.long_stats.pnl.toFixed(2)}</b> <span style="opacity:0.7;">(${day.long_stats.count} işlem)</span></div>
                                    </div>
                                    <div style="flex:1;">
                                        <div style="color:var(--text-secondary);">Short Başarısı</div>
                                        <div><b style="color:${day.short_stats.pnl >= 0 ? 'var(--success)' : 'var(--danger)'};">${day.short_stats.pnl >= 0 ? '+' : ''}$${day.short_stats.pnl.toFixed(2)}</b> <span style="opacity:0.7;">(${day.short_stats.count} işlem)</span></div>
                                    </div>
                                    <div style="flex:1;">
                                        <div style="color:var(--text-secondary);">Hacim</div>
                                        <div style="font-family:monospace;">$${(day.total_volume || 0).toLocaleString()}</div>
                                    </div>
                                </div>
                                
                                <!-- Best/Worst Highlight -->
                                ${day.best_trade ? `
                                <div style="font-size:10px;margin-bottom:8px;display:flex;gap:10px;">
                                    <span style="color:var(--success);">🏆 En İyi: <b>${day.best_trade.symbol}</b> (+$${day.best_trade.profit_usd.toFixed(2)})</span>
                                    ${day.worst_trade && day.worst_trade.profit_usd < 0 ? `<span style="color:var(--danger);">💀 En Kötü: <b>${day.worst_trade.symbol}</b> ($${day.worst_trade.profit_usd.toFixed(2)})</span>` : ''}
                                </div>` : ''}

                                <!-- Trades List -->
                                ${day.trades.map(t => {
                                    const tProfit = t.profit_usd >= 0;
                                    const tColor = tProfit ? 'var(--success)' : 'var(--danger)';
                                    const side = t.action === 'BUY' ? '🟢 LONG' : '🔴 SHORT';
                                    return `<div style="padding:8px 10px;margin:4px 0;background:var(--bg-primary);border-radius:4px;border-left:2px solid ${tColor};font-size:11px;">
                                        <div style="display:flex;justify-content:space-between;margin-bottom:4px;">
                                            <div><b>${t.symbol}</b> <span style="color:var(--text-secondary);">${side} ${t.leverage || 1}x</span></div>
                                            <div style="font-family:monospace;font-weight:700;color:${tColor};">${tProfit ? '+' : ''}$${t.profit_usd.toFixed(2)} (${tProfit ? '+' : ''}${t.profit_pct.toFixed(1)}%)</div>
                                        </div>
                                        <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:4px;color:var(--text-secondary);font-size:10px;">
                                            <div>Giriş: <span style="color:var(--text-primary);font-family:monospace;">$${t.entry_price}</span></div>
                                            <div>Çıkış: <span style="color:var(--text-primary);font-family:monospace;">$${t.exit_price}</span></div>
                                            <div>Süre: <span style="color:var(--text-primary);">${t.hold_hours ? t.hold_hours.toFixed(1) + 'h' : 'N/A'}</span></div>
                                        </div>
                                        <div style="margin-top:4px;font-size:10px;color:var(--text-secondary);">
                                            <span style="opacity:0.7;">Çıkış Nedeni:</span> ${t.exit_reason || 'N/A'}
                                            ${t.confidence ? `• Güven: <span style="color:#f0b90b;">%${(t.confidence * 100).toFixed(0)}</span>` : ''}
                                        </div>
                                        ${t.reasoning ? `<div style="margin-top:4px;padding-top:4px;border-top:1px dashed var(--border-secondary);font-size:10px;color:var(--accent-blue);opacity:0.9;font-style:italic;">💡 AI: "${t.reasoning.substring(0,120)}..."</div>` : ''}
                                        ${t.loss_analysis ? `<div style="margin-top:6px;padding:8px;background:rgba(255,50,50,0.15);border-radius:6px;font-size:11px;color:var(--danger);font-weight:700;border:1px solid var(--danger);box-shadow: 0 2px 4px rgba(0,0,0,0.2);">
                                            <div style="display:flex;align-items:center;gap:6px;margin-bottom:4px;border-bottom:1px solid rgba(255,50,50,0.3);padding-bottom:4px;">
                                                <span style="font-size:14px;">🛑</span> AI KAYIP ANALİZİ
                                            </div>
                                            <div style="opacity:0.9;font-style:italic;">"${t.loss_analysis}"</div>
                                        </div>` : ''}
                                    </div>`;
                                }).join('')}
                            </div>
                        </div>`;
                    });
                    
                    container.innerHTML = html;
                });
        }

        // Charts - TradingView Widget
        let currentChartSymbol = 'BTCUSDT';
        let currentTimeframe = '60';
        
        function showChart(symbol) {
            const modal = document.getElementById('chart-modal');
            modal.style.display = 'flex';
            
            // Normalize symbol for TradingView
            const cleanSymbol = symbol.replace('/', '').replace('_', '').toUpperCase();
            currentChartSymbol = cleanSymbol.endsWith('USDT') ? cleanSymbol : cleanSymbol + 'USDT';
            
            document.getElementById('chart-symbol-title').textContent = currentChartSymbol.replace('USDT', '/USDT');
            loadTradingViewChart(currentChartSymbol, currentTimeframe);
        }
        
        function changeTimeframe(tf) {
            currentTimeframe = tf;
            // Update active button
            document.querySelectorAll('.tf-btn').forEach(btn => {
                btn.style.background = 'rgba(255,255,255,0.06)';
                btn.style.color = '#787b86';
            });
            event.target.style.background = 'rgba(41,98,255,0.3)';
            event.target.style.color = '#2962ff';
            loadTradingViewChart(currentChartSymbol, tf);
        }
        
        function loadTradingViewChart(symbol, interval) {
            const content = document.getElementById('chart-content');
            const tvSymbol = 'BINANCE:' + symbol;
            content.innerHTML = '';
            
            // Create TradingView Advanced Chart widget
            const script = document.createElement('script');
            script.src = 'https://s3.tradingview.com/tv.js';
            script.onload = function() {
                new TradingView.widget({
                    "autosize": true,
                    "symbol": tvSymbol,
                    "interval": interval,
                    "timezone": "Europe/Istanbul",
                    "theme": "dark",
                    "style": "1",
                    "locale": "tr",
                    "toolbar_bg": "#131722",
                    "enable_publishing": false,
                    "hide_top_toolbar": true,
                    "hide_legend": false,
                    "save_image": false,
                    "container_id": "chart-content",
                    "hide_volume": false,
                    "studies": ["RSI@tv-basicstudies", "MASimple@tv-basicstudies"],
                    "show_popup_button": false,
                    "popup_width": "1000",
                    "popup_height": "650",
                    "allow_symbol_change": true,
                    "withdateranges": true
                });
            };
            
            // Check if script already loaded
            if (window.TradingView) {
                new TradingView.widget({
                    "autosize": true,
                    "symbol": tvSymbol,
                    "interval": interval,
                    "timezone": "Europe/Istanbul",
                    "theme": "dark",
                    "style": "1",
                    "locale": "tr",
                    "toolbar_bg": "#131722",
                    "enable_publishing": false,
                    "hide_top_toolbar": true,
                    "hide_legend": false,
                    "save_image": false,
                    "container_id": "chart-content",
                    "hide_volume": false,
                    "studies": ["RSI@tv-basicstudies", "MASimple@tv-basicstudies"],
                    "show_popup_button": false,
                    "allow_symbol_change": true,
                    "withdateranges": true
                });
            } else {
                content.appendChild(script);
            }
        }

        // Init
        updateDashboard();
        updateTop100();
        updateSentiment();

        // Optimized update intervals for better performance
        setInterval(updateDashboard, 3000);  // 3 seconds (reduced load)
        setInterval(updateTop100, 8000);  // 8 seconds (less aggressive)
        setInterval(updateSentiment, 30000);  // 30 seconds (unchanged)

        // Dedicated news refresh every 3 minutes
        function updateNewsSection() {
            fetch('/api/news')
                .then(r => r.json())
                .then(data => {
                    const newsContainer = document.getElementById('news-grid-container');
                    if (!newsContainer) return;
                    const newsList = data.news || [];
                    if (newsList.length === 0) return;
                    let html = '';
                    newsList.forEach(function(n) {
                        let timeStr = '';
                        try {
                            const pubDate = n.published_at || n.published || '';
                            if (pubDate) {
                                const d = new Date(pubDate);
                                if (!isNaN(d.getTime())) {
                                    timeStr = d.toLocaleString('tr-TR', {month:'2-digit', day:'2-digit', hour:'2-digit', minute:'2-digit'});
                                }
                            }
                        } catch(e2) {}
                        const catColor = (n.category === 'CRYPTO') ? 'var(--accent-yellow)' : (n.category === 'ECONOMY') ? 'var(--accent-blue)' : 'var(--text-secondary)';
                        const titleHtml = n.url ? '<a href="' + n.url + '" target="_blank" style="color:var(--text-primary);text-decoration:none;">' + (n.title || '') + '</a>' : (n.title || '');
                        html += '<div style="background:rgba(255,255,255,0.03);border-radius:6px;padding:10px;border:1px solid var(--border-primary);">'
                             + '<div style="font-size:12px;font-weight:500;line-height:1.4;margin-bottom:6px;">' + titleHtml + '</div>'
                             + '<div style="display:flex;justify-content:space-between;font-size:10px;color:var(--text-secondary);align-items:center;">'
                             + '<span style="background:var(--bg-hover);padding:2px 6px;border-radius:4px;font-weight:600;color:' + catColor + ';">' + (n.source || n.category || 'HABER') + '</span>'
                             + '<span>' + timeStr + '</span></div></div>';
                    });
                    newsContainer.innerHTML = html;
                })
                .catch(function() {});
        }
        updateNewsSection();
        setInterval(updateNewsSection, 180000);  // Every 3 minutes

    </script>
</body>
</html>
"""



@app.route('/')
def index():
    """Main dashboard page"""
    return HTML_TEMPLATE



def fetch_specific_price(symbol):
    """Fetch specific price for a symbol if not in cache"""
    try:
        # Try different variants of the symbol (with USDT)
        target_symbol = symbol if symbol.endswith('USDT') else f"{symbol}USDT"
        
        base_urls = [
            'https://api.binance.com',
            'https://api1.binance.com', 
            'https://api2.binance.com'
        ]
        
        for base_url in base_urls:
            try:
                url = f"{base_url}/api/v3/ticker/price?symbol={target_symbol}"
                response = requests.get(url, timeout=3)
                if response.status_code == 200:
                    return float(response.json()['price'])
            except:
                continue
                
        return 0.0
    except:
        return 0.0

def sanitize_for_json(obj):
    """
    Recursively sanitize a dictionary/list to replace NaN/Infinity with None
    so it can be serialized to JSON without crashing the frontend.
    """
    if isinstance(obj, float):
        import math
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj
    elif isinstance(obj, dict):
        return {k: sanitize_for_json(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [sanitize_for_json(v) for v in obj]
    return obj

@app.route('/api/status')
def get_status():
    """Get current system status with real-time data from database"""
    global system_state, latest_prices

    start_time_ms = time.time() * 1000  # Track API response time

    try:
        # Calculate runtime
        diff = datetime.now() - system_state['start_time']
        system_state['runtime_seconds'] = int(diff.total_seconds())

        # LIVE SYNC with Main Bot (JSON File)
        # The main bot writes to 'logs/autonomous_stats.json' every cycle.
        # We should prefer this data if available to match Telegram exactly.
        _script_dir = os.path.dirname(os.path.abspath(__file__))
        json_path = os.path.join(_script_dir, 'logs', 'autonomous_stats.json')
        # Fallback paths for different CWD scenarios
        if not os.path.exists(json_path):
            json_path = 'trading_system/logs/autonomous_stats.json'
        if not os.path.exists(json_path):
            json_path = 'logs/autonomous_stats.json'

        # Also check .tmp file as fallback (bot writes TMP first on Windows)
        tmp_path = json_path + '.tmp'
        effective_json_path = json_path
        try:
            if os.path.exists(tmp_path) and os.path.exists(json_path):
                tmp_mtime = os.path.getmtime(tmp_path)
                json_mtime = os.path.getmtime(json_path)
                # If TMP is newer by more than 10 seconds, try to use it
                # BUT: only copy if TMP is NOT currently being written
                # (check if TMP stopped growing: wait 0.5s and compare sizes)
                if tmp_mtime > json_mtime + 10:
                    try:
                        import shutil as _shutil, time as _t
                        _tmp_size1 = os.path.getsize(tmp_path)
                        _t.sleep(0.5)
                        _tmp_size2 = os.path.getsize(tmp_path) if os.path.exists(tmp_path) else 0
                        if _tmp_size1 == _tmp_size2 and _tmp_size2 > 0:
                            # Size stable - verify it's valid JSON before copying
                            try:
                                with open(tmp_path, 'r', encoding='utf-8') as _tf:
                                    _tmp_content = _tf.read()
                                json.loads(_tmp_content)  # Validate
                                _shutil.copy2(tmp_path, json_path)
                                logger.debug("Copied valid TMP -> JSON successfully")
                            except (json.JSONDecodeError, Exception):
                                pass  # TMP is not valid JSON yet, skip
                        # else: TMP is still being written, don't copy
                    except Exception:
                        pass  # Can't copy, will try reading directly below
        except Exception:
            pass

        if os.path.exists(json_path):
            try:
                # Only read if file has been modified
                current_mtime = os.path.getmtime(json_path)
                if current_mtime == json_file_mtime['autonomous_stats']:
                    # File unchanged, skip reading - but check if TMP has newer data
                    if os.path.exists(tmp_path):
                        try:
                            tmp_mtime = os.path.getmtime(tmp_path)
                            if tmp_mtime > current_mtime + 10:
                                # TMP is newer, read it directly
                                # Validate size stability first (not being written)
                                import time as _tmptime
                                _sz1 = os.path.getsize(tmp_path)
                                _tmptime.sleep(0.3)
                                _sz2 = os.path.getsize(tmp_path) if os.path.exists(tmp_path) else 0
                                if _sz1 != _sz2:
                                    raise ValueError("TMP still being written")
                                with open(tmp_path, 'r', encoding='utf-8') as f:
                                    tmp_content = f.read()
                                if tmp_content.strip():
                                    bot_state_tmp = json.loads(tmp_content)
                                    if bot_state_tmp:
                                        json_file_mtime['autonomous_stats'] = tmp_mtime
                                        # Use tmp data directly
                                        system_state.update({k: v for k, v in bot_state_tmp.items() if k not in ('news',)})
                                        if bot_state_tmp.get('ai_decisions'):
                                            system_state['ai_decisions'] = bot_state_tmp['ai_decisions']
                                        if bot_state_tmp.get('open_positions') is not None:
                                            json_positions = bot_state_tmp.get('open_positions', [])
                                            system_state['open_positions'] = json_positions
                                        if bot_state_tmp.get('recent_trades'):
                                            system_state['recent_trades'] = bot_state_tmp['recent_trades']
                        except Exception:
                            pass
                else:
                    json_file_mtime['autonomous_stats'] = current_mtime
                    with open(json_path, 'r') as f:
                        bot_state = json.load(f)

                    # Sync critical state
                    system_state['balance_usd'] = bot_state.get('balance_usd', system_state['balance_usd'])
                    system_state['portfolio_value'] = bot_state.get('portfolio_value', system_state['portfolio_value'])

                    # Performance stats sync
                    if 'stats' in bot_state:
                        stats = bot_state['stats']
                        total_trades = stats.get('total_trades', 0)
                        winning_trades = stats.get('winning_trades', 0)
                        # Calculate win_rate if not provided
                        win_rate = stats.get('win_rate', 0)
                        if win_rate == 0 and total_trades > 0:
                            win_rate = (winning_trades / total_trades) * 100
                        system_state['performance'] = {
                            'total_trades': total_trades,
                            'winning_trades': winning_trades,
                            'losing_trades': stats.get('losing_trades', 0),
                            'win_rate': win_rate,
                            'total_pnl_usd': stats.get('total_pnl_usd', 0),
                            'best_trade': stats.get('best_trade_pct', 0),
                            'worst_trade': stats.get('worst_trade_pct', 0)
                        }

                    # Sync AI Decisions from JSON
                    if 'ai_decisions' in bot_state:
                        system_state['ai_decisions'] = bot_state['ai_decisions']

                    # Sync Recent Trades from JSON
                    if 'recent_trades' in bot_state:
                        system_state['recent_trades'] = bot_state['recent_trades']
                    # Persist state to disk after JSON sync
                    _save_dashboard_state()

                    # Sync Macro Data & Calendar (Critical Fix)
                    if 'macro_data' in bot_state:
                        system_state['macro_data'] = bot_state['macro_data']
                    if 'economic_calendar' in bot_state:
                        system_state['economic_calendar'] = bot_state['economic_calendar']
                    if 'safe_mode' in bot_state:
                        system_state['safe_mode'] = bot_state['safe_mode']

                    # Sync Sentiment, Whale, News (For 5-Section Dashboard)
                    if 'market_sentiment' in bot_state:
                        system_state['market_sentiment'] = bot_state['market_sentiment']
                    if 'whale_activity' in bot_state:
                        system_state['whale_activity'] = bot_state['whale_activity']
                    if bot_state.get('news'):
                        system_state['news'] = bot_state['news']
                    else:
                        # If news is empty in JSON, fetch fresh news from APIs
                        if not system_state.get('news'):
                            system_state['news'] = fetch_crypto_news()

                    # Sync Balance from JSON (override hardcoded $500 fallback)
                    if 'initial_capital' in bot_state:
                        system_state['initial_capital'] = bot_state['initial_capital']
                    elif 'portfolio_value' in bot_state and 'pnl_usd' in bot_state:
                        # Derivatively calculate initial if missing
                        system_state['initial_capital'] = bot_state['portfolio_value'] - bot_state['pnl_usd']

                    # Always sync positions from JSON (no time guard - bot may write infrequently)
                    json_positions = bot_state.get('open_positions', [])
                    if json_positions is not None:
                        synced_positions = []
                        for pos in json_positions:
                            sym = pos['symbol'].replace('/USDT', '').replace('USDT', '')

                            # Use dashboard's real-time price if available, else bot's last seen price
                            current_price = latest_prices.get(sym, pos.get('current_price', pos['entry_price']))

                            # Recalculate PnL using the SAME logic as Telegram
                            entry_price = pos['entry_price']
                            quantity = pos['quantity']
                            side = pos['side']
                            leverage = pos.get('leverage', 1)
                            size_usd = pos['size_usd']

                            entry_val = quantity * entry_price
                            current_val = quantity * current_price

                            raw_pnl = (current_val - entry_val) if side == 'BUY' else (entry_val - current_val)
                            pnl_usd = raw_pnl
                            pnl_pct = (pnl_usd / size_usd) * 100 if size_usd > 0 else 0

                            synced_positions.append({
                                'symbol': pos['symbol'],
                                'side': side,
                                'leverage': leverage,
                                'position_size_usd': size_usd,
                                'entry_price': entry_price,
                                'current_price': current_price,
                                'pnl_pct': pnl_pct,
                                'pnl_usd': pnl_usd,
                                'hold_time': pos.get('hold_time', '0m'),
                                'stop_loss': pos.get('stop_loss', 0),
                                'take_profit': pos.get('take_profit', 0)
                            })

                        system_state['open_positions'] = synced_positions

                        # If we successfully synced from JSON, we can return early or skip DB
                        # But let's verify if we need other data sections

            except Exception as e:
                logger.error(f"Error syncing with autonomous_stats.json: {e}\n{traceback.format_exc()}")

        # Fallback to DB if JSON sync failed or is old
        should_read_db = False

        if not system_state.get('open_positions'):
            should_read_db = True

        if should_read_db:
            try:
                conn = get_db_connection()
                cursor = conn.cursor()


                # Açık pozisyonlar (case-insensitive)
                cursor.execute("""
                    SELECT symbol, side, entry_price, quantity, ai_confidence, ai_reason, created_at
                    FROM trades
                    WHERE UPPER(status) = 'OPEN'
                    ORDER BY created_at DESC
                """)
                positions = cursor.fetchall()

                system_state['open_positions'] = []
                total_unrealized_pnl = 0.0

                for p in positions:
                    symbol = p[0]
                    side = p[1]
                    entry_price = float(p[2] or 0)
                    quantity = float(p[3] or 0)
                    created_at = p[6]

                    # Get real-time price from cache or use entry price
                    price_key = symbol.replace('USDT', '')

                    # Check cache first
                    current_price = latest_prices.get(price_key, 0.0)

                    # If cache miss, strict fallback to entry (don't block)
                    if current_price == 0.0:
                         pass

                    # Fallback to entry price if still failed
                    if current_price == 0.0:
                        current_price = entry_price

                    # Calculate PnL (for DB fallback)
                    if side.upper() == 'BUY':
                        pnl_usd = (current_price - entry_price) * quantity
                        pnl_pct = 0.0
                        if entry_price > 0:
                            pnl_pct = ((current_price - entry_price) / entry_price) * 100 # raw price change
                            # DB doesn't store leverage directly in 'trades' table always, or we missed it in SELECT
                            # But wait, we selected quantity.
                            # Quantity is Leveraged Size / Price.
                            # So pnl_usd is correct.
                            # Pnl_pct needs to be relative to MARGIN.
                            # Since we don't have leverage in this select easily (we didn't select it),
                            # let's approximate or just show price change % for now to be safe, OR fix select.
                            pass # keep simple for fallback
                    else: # SELL / SHORT
                        pnl_usd = (entry_price - current_price) * quantity
                        pnl_pct = 0.0
                        if entry_price > 0:
                            pnl_pct = ((entry_price - current_price) / entry_price) * 100

                    total_unrealized_pnl += pnl_usd

                    # Calculate hold time
                    hold_time = "0m"
                    try:
                        start_time = datetime.fromisoformat(created_at)
                        duration = datetime.now() - start_time
                        minutes = int(duration.total_seconds() / 60)
                        hold_time = f"{minutes}m"
                    except:
                        pass

                    system_state['open_positions'].append({
                        'symbol': symbol,
                        'side': side,
                        'leverage': 1,
                        'position_size_usd': entry_price * quantity,
                        'entry_price': entry_price,
                        'current_price': current_price,
                        'pnl_pct': pnl_pct,
                        'pnl_usd': pnl_usd,
                        'hold_time': hold_time,
                        'stop_loss': 0.0,
                        'stop_loss_pct': 0.0,
                        'take_profit': 0.0,
                        'take_profit_pct': 0.0,
                        'confidence': p[4] or 0,
                        'reason': p[5] or 'No reason',
                        'timestamp': created_at
                    })

                # Son AI kararları - Sadece JSON'dan gelmemişse DB'den al
                if not system_state.get('ai_decisions'):
                    cursor.execute("""
                        SELECT symbol, side, ai_decision, ai_confidence, ai_reason,
                               ai_reasoning, notes, created_at
                        FROM trades
                        ORDER BY created_at DESC
                        LIMIT 20
                    """)
                    decisions = cursor.fetchall()

                    system_state['ai_decisions'] = [
                        {
                            'symbol': d[0],
                            'action': d[2] or d[1] or 'HOLD',  # ai_decision -> side fallback
                            'confidence': d[3] or 0.5,
                            'reasoning': d[4] or d[5] or d[6] or 'No reason',  # ai_reason -> ai_reasoning -> notes
                            'timestamp': d[7]
                        }
                        for d in decisions
                        if d[0]  # Skip null symbols
                    ]

                # Son işlemler ve Realized PnL - Enhanced for detailed history
                cursor.execute("""
                    SELECT symbol, side, entry_price, exit_price, pnl, pnl_percent, leverage, quantity, created_at
                    FROM trades
                    WHERE LOWER(status) = 'closed'
                    ORDER BY created_at DESC
                    LIMIT 20
                """)
                trades = cursor.fetchall()

                recent_trades_data = []
                for t in trades:
                    symbol = t[0]
                    action = t[1]
                    entry = t[2] or 0.0
                    exit_price = t[3] or 0.0
                    pnl = t[4] or 0.0
                    pnl_pct = t[5] or 0.0
                    leverage = t[6] or 1
                    qty = t[7] or 0.0
                    timestamp = t[8]

                    # FALLBACK: If PnL is 0 but we have prices, calculate it
                    if pnl == 0.0 and exit_price > 0:
                        if action == 'BUY':
                            pnl = (exit_price - entry) * qty
                        else: # SELL / SHORT
                            pnl = (entry - exit_price) * qty

                        # Recalculate percent if needed
                        size_usd = entry * qty
                        if size_usd > 0:
                            pnl_pct = (pnl / size_usd) * 100 * leverage # Leverage might be already factored in size, check logic
                            # Actually size_usd usually implies leverage in some systems, but here let's stick to simple change % * leverage
                            price_change_pct = ((exit_price - entry) / entry) * 100 if entry > 0 else 0
                            if action == 'SELL': price_change_pct = -price_change_pct
                            pnl_pct = price_change_pct * leverage

                    recent_trades_data.append({
                        'symbol': symbol,
                        'action': action,
                        'entry_price': entry,
                        'exit_price': exit_price,
                        'profit': pnl,
                        'profit_pct': pnl_pct,
                        'leverage': leverage,
                        'timestamp': timestamp
                    })

                system_state['recent_trades'] = recent_trades_data

                # Calculate Total Balance
                # Since individual PnLs were 0, SUM(pnl) might be 0 too.
                # We should probably re-calculate realized PnL from all trades if needed, but that's expensive.
                # For now, let's trust the recent fix will populate future trades correctly,
                # and visual history is fixed by the loop above.
                cursor.execute("SELECT SUM(pnl) FROM trades WHERE LOWER(status) = 'closed'")
                realized_pnl_row = cursor.fetchone()
                realized_pnl = realized_pnl_row[0] if realized_pnl_row and realized_pnl_row[0] else 0.0

                # Recalculate realized PnL from all history if it's 0 to fix portfolio value
                if realized_pnl == 0:
                    cursor.execute("SELECT side, entry_price, exit_price, quantity FROM trades WHERE LOWER(status) = 'closed'")
                    all_closed = cursor.fetchall()
                    recalc_pnl = 0.0
                    for tr in all_closed:
                        s, en, ex, q = tr
                        en = en or 0; ex = ex or 0; q = q or 0
                        if s == 'BUY': recalc_pnl += (ex - en) * q
                        else: recalc_pnl += (en - ex) * q
                    if recalc_pnl != 0:
                        realized_pnl = recalc_pnl

                # Only recalculate balance from DB if JSON sync hasn't provided a fresh value
                # JSON sync provides real-time balance_usd directly from the bot
                base_balance = system_state.get('initial_capital', 500.0)
                db_calculated_balance = base_balance + realized_pnl
                # Use JSON-synced balance if available and reasonable (> 0), else use DB calculation
                json_balance = system_state.get('balance_usd', 0)
                if json_balance <= 0 or json_balance == 500.0:
                    system_state['balance_usd'] = db_calculated_balance
                system_state['portfolio_value'] = system_state['balance_usd'] + total_unrealized_pnl

                conn.close()

                # Fallback: If still no open positions, check trading.db active_positions
                if not system_state.get('open_positions'):
                    try:
                        conn2 = sqlite3.connect('data/trading.db', timeout=10)
                        conn2.row_factory = sqlite3.Row
                        cur2 = conn2.cursor()
                        cur2.execute("""
                            SELECT symbol, side, entry_price, quantity, current_price,
                                   unrealized_pnl, stop_loss, take_profit, ai_confidence,
                                   ai_reasoning, opened_at
                            FROM active_positions
                            ORDER BY opened_at DESC
                        """)
                        pos_rows = cur2.fetchall()
                        conn2.close()
                        if pos_rows:
                            synced = []
                            for p in pos_rows:
                                sym_key = p['symbol'].replace('USDT', '').replace('/USDT', '')
                                cur_price = latest_prices.get(sym_key, p['current_price'] or p['entry_price'])
                                entry = float(p['entry_price'] or 0)
                                qty = float(p['quantity'] or 0)
                                side = p['side']
                                raw_pnl = (cur_price - entry) * qty if side == 'BUY' else (entry - cur_price) * qty
                                size_usd = entry * qty
                                pnl_pct = (raw_pnl / size_usd * 100) if size_usd > 0 else 0
                                # Hold time
                                hold_time = '0m'
                                try:
                                    from datetime import datetime as _dt
                                    opened = _dt.fromisoformat(str(p['opened_at']))
                                    mins = int((_dt.now() - opened).total_seconds() / 60)
                                    hold_time = f"{mins}m"
                                except:
                                    pass
                                synced.append({
                                    'symbol': p['symbol'],
                                    'side': side,
                                    'leverage': 1,
                                    'position_size_usd': size_usd,
                                    'entry_price': entry,
                                    'current_price': cur_price,
                                    'pnl_pct': pnl_pct,
                                    'pnl_usd': raw_pnl,
                                    'hold_time': hold_time,
                                    'stop_loss': float(p['stop_loss'] or 0),
                                    'take_profit': float(p['take_profit'] or 0),
                                    'confidence': float(p['ai_confidence'] or 0),
                                    'reason': p['ai_reasoning'] or 'No reason',
                                    'timestamp': p['opened_at']
                                })
                            system_state['open_positions'] = synced
                            logger.info(f"✅ Fallback: {len(synced)} pozisyon trading.db'den yüklendi")
                    except Exception as fb_e:
                        logger.warning(f"trading.db fallback error: {fb_e}")

            except Exception as e:
                logger.error(f"Database error in get_status: {e}")

        # --- FINAL LIVE PnL RECALCULATION ---
        # This block runs unconditionally to ensure Portfolio Value matches Telegram EXACTLY
        # independent of whether data came from JSON (stale) or DB

        try:
            total_margin_used = 0.0
            total_live_unrealized_pnl = 0.0
        
            if system_state.get('open_positions'):
                for pos in system_state['open_positions']:
                    sym = pos['symbol'].replace('/USDT', '').replace('USDT', '')
                
                    # 1. Force update price from live cache
                    if sym in latest_prices:
                        pos['current_price'] = latest_prices[sym]
                    elif pos.get('current_price', 0) > 0:
                         # Use existing current_price if live cache fails
                         pass
                    else:
                         # Attempt immediate fetch if price is missing/zero
                         try:
                             forced_price = fetch_specific_price(sym)
                             if forced_price > 0:
                                 latest_prices[sym] = forced_price
                                 pos['current_price'] = forced_price
                         except Exception as price_err:
                             logger.warning(f"Failed to fetch price for {sym}: {price_err}")
                
                    # Use entry price as ultimate fallback if still zero
                    current_price = pos.get('current_price', 0)
                    if current_price == 0: current_price = pos['entry_price']
                
                    # 2. Recalculate PnL
                    entry_price = pos['entry_price']
                    leverage = pos.get('leverage', 1)
                    size_usd = pos.get('size_usd', pos.get('position_size_usd', 0))
                    side = pos.get('side', 'BUY')
                
                    # Update normalized size key
                    pos['size_usd'] = size_usd
                    pos['position_size_usd'] = size_usd
                
                    if current_price > 0 and entry_price > 0:
                        raw_price_change_pct = ((current_price - entry_price) / entry_price) * 100
                        if side == 'SELL':
                            raw_price_change_pct = -raw_price_change_pct
                    
                        pnl_pct = raw_price_change_pct * leverage
                        pnl_usd = size_usd * (pnl_pct / 100)
                    
                        pos['pnl_pct'] = pnl_pct
                        pos['pnl_usd'] = pnl_usd
                    
                        total_live_unrealized_pnl += pnl_usd
                        total_margin_used += size_usd
                    
            # 3. Recalculate Portfolio Value
            # Portfolio Value = Cash + Margin + Unrealized PnL
            # Note: 'balance_usd' in system_state is typically "Free Cash" (Cash - Margin) if subtracted on entry
            # But let's check: in main_full_autonomous.py: self.balance_usd -= position_size_usd
            # So yes, balance_usd is FREE CASH.
            # So Total Equity = Free Cash + Margin + PnL
        
            system_state['portfolio_value'] = system_state['balance_usd'] + total_margin_used + total_live_unrealized_pnl
        
            # 4. Update Total PnL stats
            init_cap = system_state.get('initial_capital', 500)
            total_pnl = system_state['portfolio_value'] - init_cap
        
            if 'performance' not in system_state: system_state['performance'] = {}
            system_state['performance']['total_pnl_usd'] = total_pnl

            # 5. Inject Real-time Prices into AI Decisions and Recent Trades
            # This allows the frontend to show current price without searching
            if 'ai_decisions' in system_state:
                for decision in system_state['ai_decisions']:
                    sym = decision['symbol'].replace('/USDT', '').replace('USDT', '')
                    decision['current_price'] = latest_prices.get(sym, 0.0)
                
            if 'recent_trades' in system_state:
                for trade in system_state['recent_trades']:
                    sym = trade['symbol'].replace('/USDT', '').replace('USDT', '')
                    trade['current_price'] = latest_prices.get(sym, 0.0)
        
        except Exception as e:
            logger.error(f"Final PnL Recalc Error: {e}\n{traceback.format_exc()}")

        # 6. Load Monitoring State (Watchlist) from file
        try:
            monitoring_path = 'logs/monitoring_state.json'
            if os.path.exists(monitoring_path):
                with open(monitoring_path, 'r', encoding='utf-8') as f:
                    monitoring_data = json.load(f)
                    system_state['monitoring_list'] = list(monitoring_data.get('watch', {}).values())
            else:
                system_state['monitoring_list'] = []
        except Exception as e:
            logger.error(f"Monitoring state load error: {e}")
            system_state['monitoring_list'] = []

        # Log API call performance
        
        

        response_time_ms = int((time.time() * 1000) - start_time_ms)
        if DB_LOGGER_ENABLED and db_logger:
            db_logger.log_api_call('/api/status', 'GET', response_time_ms, 200)

            # Periodic state snapshot (every 30 seconds)
            if not hasattr(get_status, '_last_snapshot') or (time.time() - get_status._last_snapshot) > 30:
                db_logger.save_state_snapshot(system_state)
                get_status._last_snapshot = time.time()

        # Sanitize before sending to avoid NaN errors in frontend
        
        # --- PRE-RENDERED DATA SYNC (DB) ---
        if not system_state.get('news') or len(system_state.get('news')) == 0:
            system_state['news'] = fetch_crypto_news()

        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            # Show events from last week and next week
            yesterday = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
            future = (datetime.now() + timedelta(days=7)).strftime('%Y-%m-%d')
            
            cursor.execute("""
                SELECT title, event_date as date, impact, currency, forecast, previous 
                FROM economic_events 
                WHERE event_date >= ? AND event_date <= ?
                ORDER BY event_date ASC
            """, (yesterday, f"{future}Z"))
            db_calendar = [dict(r) for r in cursor.fetchall()]
            if db_calendar:
                system_state['economic_calendar'] = db_calendar
            conn.close()
        except Exception as e:
            logger.error(f"Sync error: {e}")
        # -----------------------------------

        return jsonify(sanitize_for_json(system_state))

    except Exception as e:
        # Log error with full traceback
        error_trace = traceback.format_exc()
        
        

        response_time_ms = int((time.time() * 1000) - start_time_ms)
        if DB_LOGGER_ENABLED and db_logger:
            db_logger.log_api_call('/api/status', 'GET', response_time_ms, 500, str(e))
            db_logger.log_event('api_error', {
                'endpoint': '/api/status',
                'error': str(e),
                'traceback': error_trace
            }, status='error')

        logger.error(f"❌ Error in get_status: {e}\n{error_trace}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/top100')
def get_top_100():
    """Get top 100 coins with real-time data"""
    start_time_ms = time.time() * 1000

    try:
        global latest_prices, system_state
        coins = fetch_top_100_coins()

        # Update price cache
        for coin in coins:
            latest_prices[coin['symbol']] = coin['price']

        # Start with standard Top 100
        display_coins = coins[:100]
    
        # Ensure all open positions are in the list
        try:
            if 'open_positions' in system_state:
                # Clean symbols: remove /USDT, USDT, and /
                open_symbols = set(p['symbol'].replace('/USDT', '').replace('USDT', '').replace('/', '') for p in system_state['open_positions'])
                existing_symbols = set(c['symbol'].replace('/USDT', '').replace('USDT', '').replace('/', '') for c in display_coins)
            
                for symbol in open_symbols:
                    # Find in full list using clean comparison
                    found = next((c for c in coins if c['symbol'].replace('/USDT', '').replace('USDT', '').replace('/', '') == symbol), None)
                
                    if found:
                        found['is_open'] = True # MARK AS OPEN POSITION
                        if symbol not in existing_symbols:
                             display_coins.insert(0, found)
                        else:
                            for dc in display_coins:
                                if dc['symbol'].replace('/USDT', '').replace('USDT', '').replace('/', '') == symbol:
                                    dc['is_open'] = True
                                    break
                    else:
                        # NOT in Top 100/Market List -> Synthesize from position data
                        # so it still appears in "Active Trades"
                        # Find position with clean symbol match
                        pos = next((p for p in system_state['open_positions'] if p['symbol'].replace('/USDT', '').replace('USDT', '').replace('/', '') == symbol), None)
                    
                        if pos:
                            entry_price = float(pos.get('entry_price', 0))
                            # Try to get current price from global cache if available, else pos
                            current_price = latest_prices.get(symbol, float(pos.get('current_price', entry_price)))
                        
                            # Calculate ROI as percentage change for display (instead of 0)
                            roi = 0.0
                            if entry_price > 0:
                                roi = ((current_price - entry_price) / entry_price) * 100
                                if pos.get('side') == 'SELL':
                                    roi = -roi # Invert for short? No, frontend likely expects price move. 
                                    # Actually, standard change_24h is just price move. 
                                    # But for "Active Trades" user wants to see "How is it doing?".
                                    # Let's keep it as raw price move % for now to match "Change 24h" column.
                        
                            synthetic_coin = {
                                'symbol': symbol,
                                'price': current_price,
                                'change_24h': roi, 
                                'volume_24h': 0,
                                'is_open': True
                            }
                            display_coins.insert(0, synthetic_coin)

        except Exception as e:
            logger.error(f"Error injecting open positions: {e}\n{traceback.format_exc()}")

        # Log API call
        
        

        response_time_ms = int((time.time() * 1000) - start_time_ms)
        if DB_LOGGER_ENABLED and db_logger:
            db_logger.log_api_call('/api/top100', 'GET', response_time_ms, 200)

        return jsonify({'coins': display_coins, 'count': len(display_coins)})

    except Exception as e:
        error_trace = traceback.format_exc()
        
        

        response_time_ms = int((time.time() * 1000) - start_time_ms)
        if DB_LOGGER_ENABLED and db_logger:
            db_logger.log_api_call('/api/top100', 'GET', response_time_ms, 500, str(e))
            db_logger.log_event('api_error', {
                'endpoint': '/api/top100',
                'error': str(e),
                'traceback': error_trace
            }, status='error')
        logger.error(f"Error in get_top_100: {e}\n{error_trace}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/news')
def get_news():
    """Get latest crypto news"""
    start_time_ms = time.time() * 1000
    try:
        news = fetch_crypto_news()

        # Log API call
        
        

        response_time_ms = int((time.time() * 1000) - start_time_ms)
        if DB_LOGGER_ENABLED and db_logger:
            db_logger.log_api_call('/api/news', 'GET', response_time_ms, 200)

        return jsonify({'news': news, 'count': len(news)})

    except Exception as e:
        error_trace = traceback.format_exc()
        
        

        response_time_ms = int((time.time() * 1000) - start_time_ms)
        if DB_LOGGER_ENABLED and db_logger:
            db_logger.log_api_call('/api/news', 'GET', response_time_ms, 500, str(e))
            db_logger.log_event('api_error', {
                'endpoint': '/api/news',
                'error': str(e),
                'traceback': error_trace
            }, status='error')
        logger.error(f"Error in get_news: {e}\n{error_trace}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/update', methods=['POST'])
def update_status():
    """Update system state (called by trading system)"""
    global system_state
    start_time_ms = time.time() * 1000
    try:
        data = request.get_json()

        # Log update source/content (briefly)
        # logger.info(f"Received update with keys: {list(data.keys())}")

        # Smart Update: Don't overwrite existing data with empty lists
        # (Unless we explicitly want to clear it, but usually the bot sends full state)
        # If bot sends empty list, it means it has no data. If we have data from DB, keep ours.

        keys_to_protect = ['ai_decisions', 'recent_trades', 'open_positions']

        for key, value in data.items():
            if key in keys_to_protect:
                if isinstance(value, list) and len(value) == 0:
                    # Incoming is empty. Do we have data?
                    if system_state.get(key) and len(system_state[key]) > 0:
                        # Keep our data, ignore empty update
                        continue

            # Apply update
            system_state[key] = value

        # Persist full dashboard state to disk (survives restarts)
        _save_dashboard_state()

        # Persist open positions to database
        if POSITION_PERSISTENCE_ENABLED and 'open_positions' in data:
            positions = data.get('open_positions', [])
            if positions and len(positions) > 0:
                persist_open_positions(positions)
                logger.info(f"Persisted {len(positions)} open positions to DB")

        # Log API call and data sync event
        
        

        response_time_ms = int((time.time() * 1000) - start_time_ms)
        if DB_LOGGER_ENABLED and db_logger:
            db_logger.log_api_call('/api/update', 'POST', response_time_ms, 200)
            db_logger.log_data_sync('POST /api/update', len(data), 'success')

        return jsonify({'status': 'ok'})
    except Exception as e:
        error_trace = traceback.format_exc()
        
        

        response_time_ms = int((time.time() * 1000) - start_time_ms)
        if DB_LOGGER_ENABLED and db_logger:
            db_logger.log_api_call('/api/update', 'POST', response_time_ms, 500, str(e))
            db_logger.log_data_sync('POST /api/update', 0, 'error', str(e))
            db_logger.log_event('api_error', {
                'endpoint': '/api/update',
                'error': str(e),
                'traceback': error_trace
            }, status='error')
        logger.error(f"Error in update_status: {e}\n{error_trace}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

def load_system_state_from_file():
    """Load system state from JSON file (backup sync)"""
    global system_state
    try:
        if os.path.exists('logs/autonomous_stats.json'):
            with open('logs/autonomous_stats.json', 'r') as f:
                import json
                file_state = json.load(f)
                
                # Update keys that exist in file
                for k, v in file_state.items():
                    if k in system_state:
                        system_state[k] = v
                        
                # Ensure complex objects are updated correctly
                if 'open_positions' in file_state:
                    system_state['open_positions'] = file_state['open_positions']
                if 'recent_trades' in file_state:
                    system_state['recent_trades'] = file_state['recent_trades']
                if 'balance_usd' in file_state:
                    system_state['balance_usd'] = file_state['balance_usd']
                if 'performance' in file_state:
                    system_state['performance'] = file_state['performance']
                    
                logger.debug("System state loaded from file")
    except Exception as e:
        logger.error(f"Error loading state from file: {e}\n{traceback.format_exc()}")

# Modify the home route to load stats before rendering
@app.before_request
def before_request():
    if not str(request.endpoint).startswith('static'):
        load_system_state_from_file()

@app.route('/api/daily-report')
def get_daily_report():
    """Daily PnL report - trades grouped by date with totals from DB"""
    start_time_ms = time.time() * 1000
    try:
        from db_utils import get_db_connection
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 1. Fetch ALL CLOSED trades from DB
        cursor.execute("""
            SELECT symbol, side as action, entry_price, exit_price, quantity, 
                   leverage, pnl as profit_usd, pnl_percent as profit_pct, 
                   created_at, closed_at, exit_reason, ai_reasoning as reasoning, 
                   ai_confidence as confidence, size_usd, loss_analysis, ai_model
            FROM trades 
            WHERE LOWER(status) = 'closed'
            ORDER BY closed_at DESC
        """)
        trades = [dict(row) for row in cursor.fetchall()]
        logger.info(f"Report: Found {len(trades)} closed trades in DB")
        
        # 2. Add OPEN POSITIONS from system_state (Live)
        open_count = 0
        if 'open_positions' in system_state:
            for p in system_state['open_positions']:
                try:
                    open_count += 1
                    symbol = p.get('symbol')
                    entry_price = float(p.get('entry_price', 0))
                    size_usd = float(p.get('size_usd', 0))
                    leverage = float(p.get('leverage', 1))
                    side = p.get('side', 'BUY')
                    
                    # Calculate live PnL
                    current_price = float(p.get('current_price', 0))
                    if current_price == 0:
                         current_price = latest_prices.get(symbol.replace('/USDT',''), entry_price)
                    
                    if side == 'BUY':
                        pnl_pct = ((current_price - entry_price) / entry_price) * 100 * leverage
                    else:
                        pnl_pct = ((entry_price - current_price) / entry_price) * 100 * leverage
                    
                    pnl_usd = (size_usd * pnl_pct) / 100
                    
                    # Calculate hold hours for open position
                    entry_time = p.get('entry_time', datetime.now().isoformat())
                    if isinstance(entry_time, str):
                        try:
                            start_dt = datetime.fromisoformat(entry_time.replace('Z', '+00:00')[:19])
                        except:
                            start_dt = datetime.now()
                    else:
                        start_dt = entry_time

                    hold_hours = (datetime.now() - start_dt).total_seconds() / 3600
                    
                    trades.append({
                        'symbol': symbol,
                        'action': side,
                        'entry_price': entry_price,
                        'exit_price': current_price,
                        'leverage': leverage,
                        'profit_usd': pnl_usd,
                        'profit_pct': pnl_pct,
                        'hold_hours': hold_hours,
                        'exit_reason': 'AÇIK (Canlı)',
                        'reasoning': p.get('reasoning', 'Devam ediyor...'),
                        'confidence': p.get('confidence', 0),
                        'size_usd': size_usd,
                        'timestamp': datetime.now().isoformat(), # For display sorting
                        'loss_analysis': '',
                        'ai_model': p.get('ai_model', 'unknown')
                    })
                except Exception as e:
                    logger.error(f"Report: Error adding live position: {e}\n{traceback.format_exc()}")
        
        logger.info(f"Report: Added {open_count} live positions")
        conn.close()

        if not trades:
            logger.warning("Report: No trades found to display")
            return jsonify({'days': [], 'month_label': 'İşlem Yok', 'month_pnl': 0, 'month_trades': 0, 'month_wins': 0, 'month_losses': 0})
        
        # Group by date
        from collections import defaultdict
        daily = defaultdict(list)
        
        for t in trades:
            # Use closed_at for closed trades, fallback to created_at or now for open
            ts = t.get('closed_at') or t.get('created_at') or t.get('timestamp')
            
            if not ts:
                continue

            date_key = None
            try:
                # Handle variants of timestamp formats
                if isinstance(ts, str):
                    if 'T' in ts:
                        dt = datetime.fromisoformat(ts.replace('Z', '+00:00')[:19])
                    else:
                        dt = datetime.strptime(ts[:10], '%Y-%m-%d')
                else:
                    dt = ts # Assuming it's already datetime object
                
                # Define date_key for grouping
                date_key = dt.strftime('%Y-%m-%d')

                size_usd = t.get('size_usd', 20.0)
                leverage = t.get('leverage', 1.0)
                volume = size_usd * leverage

                # Calculate hold hours for closed trades if not present
                hold_hours = t.get('hold_hours', 0)
                if hold_hours == 0 and t.get('created_at') and t.get('closed_at'):
                    try:
                        start = datetime.fromisoformat(t['created_at'].replace('Z', '+00:00')[:19])
                        end = datetime.fromisoformat(t['closed_at'].replace('Z', '+00:00')[:19])
                        hold_hours = (end - start).total_seconds() / 3600
                    except Exception as date_err:
                        logger.debug(f"Failed to parse trade dates for hold time: {date_err}")

                daily[date_key].append({
                    'symbol': t.get('symbol', '?'),
                    'action': t.get('action', '?'),
                    'entry_price': t.get('entry_price', 0),
                    'exit_price': t.get('exit_price', 0),
                    'leverage': leverage,
                    'profit_usd': t.get('profit_usd', 0),
                    'profit_pct': t.get('profit_pct', 0),
                    'hold_hours': hold_hours,
                    'exit_reason': t.get('exit_reason', ''),
                    'reasoning': t.get('reasoning', ''),
                    'confidence': t.get('confidence', 0),
                    'loss_analysis': t.get('loss_analysis') or (f"Yapay Zeka Kayıp Analizi Bekleniyor..." if t.get('profit_usd', 0) < 0 and t.get('exit_reason') != 'AÇIK (Canlı)' else ''),
                    'volume': volume,
                    'timestamp': ts,
                    'ai_model': t.get('ai_model', 'unknown')
                })
            except Exception as e:
                logger.error(f"Report: Date parsing error for {ts} (date_key={date_key}): {e}")
                continue
        
        # Build response sorted by date (newest first)
        days = []
        month_pnl = 0
        month_trades = 0
        month_wins = 0
        month_losses = 0
        month_volume = 0
        
        for date_key in sorted(daily.keys(), reverse=True):
            day_trades = daily[date_key]
            day_pnl = sum(t['profit_usd'] for t in day_trades)
            day_volume = sum(t['volume'] for t in day_trades)
            day_wins = sum(1 for t in day_trades if t['profit_usd'] >= 0)
            day_losses = len(day_trades) - day_wins
            
            # Long/Short breakdown
            longs = [t for t in day_trades if t['action'] == 'BUY']
            shorts = [t for t in day_trades if t['action'] == 'SELL']
            
            long_pnl = sum(t['profit_usd'] for t in longs)
            short_pnl = sum(t['profit_usd'] for t in shorts)
            
            # Best/Worst trade
            sorted_by_pnl = sorted(day_trades, key=lambda x: x['profit_usd'], reverse=True)
            best_trade = sorted_by_pnl[0] if sorted_by_pnl else None
            worst_trade = sorted_by_pnl[-1] if sorted_by_pnl else None
            
            # Format date label
            try:
                dt = datetime.strptime(date_key, '%Y-%m-%d')
                gun_isimleri = ['Pazartesi', 'Salı', 'Çarşamba', 'Perşembe', 'Cuma', 'Cumartesi', 'Pazar']
                date_label = f"{gun_isimleri[dt.weekday()]} {dt.day:02d}.{dt.month:02d}.{dt.year}"
            except:
                date_label = date_key
            
            days.append({
                'date_key': date_key,
                'date_label': date_label,
                'total_pnl': day_pnl,
                'total_volume': day_volume,
                'trade_count': len(day_trades),
                'wins': day_wins,
                'losses': day_losses,
                'win_rate': (day_wins / len(day_trades) * 100) if day_trades else 0,
                'long_stats': {'count': len(longs), 'pnl': long_pnl},
                'short_stats': {'count': len(shorts), 'pnl': short_pnl},
                'best_trade': best_trade,
                'worst_trade': worst_trade,
                'trades': sorted(day_trades, key=lambda x: x['timestamp'], reverse=True)
            })
            
            month_pnl += day_pnl
            month_volume += day_volume
            month_trades += len(day_trades)
            month_wins += day_wins
            month_losses += day_losses
        
        # Month label
        now = datetime.now()
        ay_isimleri = ['', 'Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık']
        month_label = f"{ay_isimleri[now.month]} {now.year} Raporu"
        
        # Portfolio Stats
        initial_balance = 500.0
        # Access from system_state or DB instead of 'data' (which was from deleted JSON logic)
        if 'initial_capital' in system_state:
            initial_balance = float(system_state['initial_capital'])
        elif 'stats' in system_state and 'initial_balance' in system_state['stats']:
            initial_balance = float(system_state['stats']['initial_balance'])
            
        current_balance = system_state.get('balance_usd', initial_balance)
        total_pnl = current_balance - initial_balance
        pnl_pct = (total_pnl / initial_balance * 100) if initial_balance > 0 else 0
        
        # Log API call
        
        

        response_time_ms = int((time.time() * 1000) - start_time_ms)
        if DB_LOGGER_ENABLED and db_logger:
            db_logger.log_api_call('/api/daily-report', 'GET', response_time_ms, 200)

        return jsonify({
            'days': days,
            'month_label': month_label,
            'month_pnl': month_pnl,
            'month_volume': month_volume,
            'month_trades': month_trades,
            'month_wins': month_wins,
            'month_losses': month_losses,
            'month_win_rate': (month_wins / month_trades * 100) if month_trades > 0 else 0,
            'portfolio': {
                'initial_balance': initial_balance,
                'current_balance': current_balance,
                'total_pnl': total_pnl,
                'total_pnl_pct': pnl_pct
            }
        })
    except Exception as e:
        error_trace = traceback.format_exc()
        
        

        response_time_ms = int((time.time() * 1000) - start_time_ms)
        if DB_LOGGER_ENABLED and db_logger:
            db_logger.log_api_call('/api/daily-report', 'GET', response_time_ms, 500, str(e))
            db_logger.log_event('api_error', {
                'endpoint': '/api/daily-report',
                'error': str(e),
                'traceback': error_trace
            }, status='error')
        logger.error(f"Daily report error: {e}\n{error_trace}")
        return jsonify({'days': [], 'month_label': 'Hata', 'month_pnl': 0, 'month_trades': 0, 'month_wins': 0, 'month_losses': 0})


# Initialize WhaleTracker globally for caching
try:
    from whale_tracker import WhaleTracker
    whale_tracker_instance = WhaleTracker()
    logger.info("✅ Whale Tracker initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize Whale Tracker: {e}")
    whale_tracker_instance = None

@app.route('/api/whale_activity')
def get_whale_activity():
    """Get whale activity data"""
    start_time_ms = time.time() * 1000
    try:
        if not whale_tracker_instance:
            response_time_ms = int((time.time() * 1000) - start_time_ms)
            if DB_LOGGER_ENABLED and db_logger:
                db_logger.log_api_call('/api/whale_activity', 'GET', response_time_ms, 200)
            return jsonify({
                'success': False,
                'error': 'Whale Tracker not initialized',
                'whale_data': None
            })

        whale_data = whale_tracker_instance.analyze_whale_activity()
        response_time_ms = int((time.time() * 1000) - start_time_ms)
        if DB_LOGGER_ENABLED and db_logger:
            db_logger.log_api_call('/api/whale_activity', 'GET', response_time_ms, 200)

        return jsonify({
            'success': True,
            'whale_data': whale_data
        })
    except Exception as e:
        error_trace = traceback.format_exc()
        logger.error(f"Error in get_whale_activity: {e}\n{error_trace}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/market_sentiment')
def get_market_sentiment():
    """Get Fear & Greed Index and BTC Dominance"""
    start_time_ms = time.time() * 1000
    try:
        fear_greed = fetch_fear_greed_index()
        btc_dom = fetch_btc_dominance()

        # Log API call
        
        

        response_time_ms = int((time.time() * 1000) - start_time_ms)
        if DB_LOGGER_ENABLED and db_logger:
            db_logger.log_api_call('/api/market_sentiment', 'GET', response_time_ms, 200)

        return jsonify({
            'success': True,
            'fear_greed': fear_greed,
            'btc_dominance': btc_dom
        })
    except Exception as e:
        error_trace = traceback.format_exc()
        
        

        response_time_ms = int((time.time() * 1000) - start_time_ms)
        if DB_LOGGER_ENABLED and db_logger:
            db_logger.log_api_call('/api/market_sentiment', 'GET', response_time_ms, 500, str(e))
            db_logger.log_event('api_error', {
                'endpoint': '/api/market_sentiment',
                'error': str(e),
                'traceback': error_trace
            }, status='error')
        logger.error(f"Market sentiment error: {e}\n{error_trace}")
        return jsonify({
            'success': False,
            'error': str(e)
        })


@app.route('/api/chart/<symbol>')
def get_chart(symbol):
    """Get chart path for a specific coin"""
    start_time_ms = time.time() * 1000
    try:
        # Normalize symbol format
        normalized_symbol = symbol.replace('USDT', '').replace('/', '').replace('_', '').upper()
        chart_filename = f"{normalized_symbol}_USDT.html"
        chart_path = os.path.join(app.root_path, 'static', 'charts', chart_filename)

        if os.path.exists(chart_path):
            response_time_ms = int((time.time() * 1000) - start_time_ms)
            if DB_LOGGER_ENABLED and db_logger:
                db_logger.log_api_call(f'/api/chart/{symbol}', 'GET', response_time_ms, 200)
            return jsonify({
                'success': True,
                'chart_url': f'/static/charts/{chart_filename}'
            })
        else:
            response_time_ms = int((time.time() * 1000) - start_time_ms)
            if DB_LOGGER_ENABLED and db_logger:
                db_logger.log_api_call(f'/api/chart/{symbol}', 'GET', response_time_ms, 404)
            return jsonify({
                'success': False,
                'message': 'Chart not available yet. Will be generated on next analysis.'
            })
    except Exception as e:
        error_trace = traceback.format_exc()
        response_time_ms = int((time.time() * 1000) - start_time_ms)
        if DB_LOGGER_ENABLED and db_logger:
            db_logger.log_api_call(f'/api/chart/{symbol}', 'GET', response_time_ms, 500, str(e))
        logger.error(f"Chart error for {symbol}: {e}\n{error_trace}")
        return jsonify({'success': False, 'error': str(e)}), 500

def fetch_prices_loop():
    """Arka planda sürekli güncel fiyatları çeker"""
    global latest_prices
    logger.info("Starting live price fetch loop...")
    while True:
        try:
            # Tüm fiyatları tek seferde çek (çok hızlı)
            resp = requests.get('https://api.binance.com/api/v3/ticker/price', timeout=5)
            if resp.status_code == 200:
                for item in resp.json():
                    if item['symbol'].endswith('USDT'):
                        sym = item['symbol'].replace('USDT', '')
                        latest_prices[sym] = float(item['price'])
                # logger.info(f"Updated {len(latest_prices)} prices")
            time.sleep(3)
        except Exception as e:
            logger.error(f"Price fetch error: {e}")
            time.sleep(5)

def run_dashboard(port=5009):
    """Run the dashboard server"""
    global system_state

    # Log startup event
    if DB_LOGGER_ENABLED and db_logger:
        try:
            db_logger.log_event('dashboard_startup', {
                'port': port,
                'timestamp': datetime.now().isoformat(),
                'version': '2.0'
            })
        except Exception as e:
            logger.warning(f"Failed to log startup event: {e}")

    # Recover open positions from database on startup
    if POSITION_PERSISTENCE_ENABLED:
        try:
            recovered_positions = load_open_positions_from_db()
            if recovered_positions:
                system_state['open_positions'] = recovered_positions
                logger.info(f"✅ Recovered {len(recovered_positions)} open positions from DB")
        except Exception as e:
            logger.error(f"Failed to recover positions on startup: {e}")

    # Start Live Price Fetch Loop
    t = threading.Thread(target=fetch_prices_loop, daemon=True)
    t.start()

    # Start Data Sync Loop (News & Sentiment)
    t2 = threading.Thread(target=data_sync_loop, daemon=True)
    t2.start()

    # Get port from env
    port = int(os.getenv('PORT', 5009))

    logger.info(f"Dashboard starting on port {port}...")
    app.run(host='0.0.0.0', port=port, debug=False)

def data_sync_loop():
    """Background loop to fetch News and other low-freq data"""
    global system_state
    # Load persisted state before starting
    _load_dashboard_state()
    logger.info("Starting data sync loop...")

    # Initial delay to let system start
    time.sleep(2)

    while True:
        try:
            # 1. Fetch News
            try:
                latest_news = fetch_crypto_news()
                if latest_news:
                    system_state['news'] = latest_news
                    logger.info(f"Updated {len(latest_news)} news items")
            except Exception as e:
                logger.warning(f"News fetch failed: {e}")

            # 2. Fetch Macro Data (DXY, VIX, SPX, etc.)
            try:
                from macro_analyzer import MacroAnalyzer
                macro = MacroAnalyzer()
                macro_data = macro.get_macro_data()
                if macro_data:
                    system_state['macro_data'] = macro_data
                    logger.info(f"Updated macro data: DXY={macro_data.get('DXY', {}).get('value', 'N/A')}")
            except Exception as e:
                logger.warning(f"Macro data fetch failed: {e}")

            # 3. Fetch Market Sentiment (Fear & Greed + BTC Dominance)
            try:
                from market_sentiment import MarketSentiment
                sentiment = MarketSentiment()
                market_overview = sentiment.get_market_overview()
                if market_overview:
                    system_state['market_sentiment'] = market_overview
                    fg_value = market_overview.get('fear_greed', {}).get('value', 'N/A')
                    logger.info(f"Updated market sentiment: Fear&Greed={fg_value}")
            except Exception as e:
                logger.warning(f"Market sentiment fetch failed: {e}")

            # 4. Fetch Whale Activity
            try:
                from whale_tracker import WhaleTracker
                whale = WhaleTracker()
                whale_data = whale.analyze_whale_activity()
                if whale_data:
                    # Format for dashboard
                    system_state['whale_activity'] = {
                        'sentiment': whale_data.get('whale_sentiment', 'NEUTRAL'),
                        'sentiment_score': whale_data.get('total_score', 0),
                        'buy_volume_formatted': f"${whale_data.get('buy_pressure_usd', 0):,.0f}",
                        'sell_volume_formatted': f"${whale_data.get('sell_pressure_usd', 0):,.0f}",
                        'advice': whale_data.get('advice', 'No data')
                    }
                    logger.info(f"Updated whale activity: {whale_data.get('whale_sentiment', 'N/A')}")
            except Exception as e:
                logger.warning(f"Whale activity fetch failed: {e}")

            # 5. Fetch Economic Calendar (New!)
            try:
                from economic_calendar import EconomicCalendar
                calendar = EconomicCalendar()
                events = calendar.fetch_calendar()
                if events:
                    system_state['economic_calendar'] = events
                    # Check Safe Mode logic
                    safe_status = calendar.check_safe_mode()
                    system_state['safe_mode'] = safe_status
                    
                    logger.info(f"Updated economic calendar: {len(events)} events found")
            except Exception as e:
                logger.warning(f"Economic calendar fetch failed: {e}")

            logger.info("Data sync cycle completed. Next update in 5 minutes.")
            time.sleep(300) # 5 minutes
        except Exception as e:
            logger.error(f"Data sync error: {e}")
            time.sleep(60)

@app.route('/api/lessons')
def api_lessons():
    """Return all trade lessons from performance_memory.json"""
    try:
        import os as _os
        mem_file = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'data', 'performance_memory.json')
        if not _os.path.exists(mem_file):
            return jsonify({'lessons': [], 'total_symbols': 0, 'total_lessons': 0})
        with open(mem_file, 'r', encoding='utf-8') as f:
            memory = json.load(f)
        all_lessons = []
        summary = []
        for symbol, mem in memory.items():
            lessons = mem.get('lessons', [])
            total_wins = mem.get('total_wins', 0)
            total_losses = mem.get('total_losses', 0)
            total = total_wins + total_losses
            win_rate = total_wins / total if total > 0 else 0
            for lesson in lessons[-5:]:  # Last 5 per symbol
                all_lessons.append({
                    'symbol': symbol,
                    'lesson': lesson.get('lesson', ''),
                    'won': lesson.get('won', False),
                    'pnl_pct': lesson.get('pnl_pct', 0),
                    'hold_hours': lesson.get('hold_hours', 0),
                    'exit_reason': lesson.get('exit_reason', ''),
                    'confidence': lesson.get('confidence', 0),
                    'timestamp': lesson.get('timestamp', ''),
                })
            summary.append({
                'symbol': symbol,
                'total_wins': total_wins,
                'total_losses': total_losses,
                'win_rate': round(win_rate * 100, 1),
                'loss_streak': mem.get('loss_streak', 0),
                'win_streak': mem.get('win_streak', 0),
                'last_lesson': lessons[-1].get('lesson', '') if lessons else '',
            })
        # Sort by timestamp desc
        all_lessons.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
        summary.sort(key=lambda x: x['total_losses'], reverse=True)
        return jsonify({
            'lessons': all_lessons[:50],
            'summary': summary,
            'total_symbols': len(memory),
            'total_lessons': sum(len(m.get('lessons', [])) for m in memory.values())
        })
    except Exception as e:
        return jsonify({'error': str(e), 'lessons': [], 'total_symbols': 0, 'total_lessons': 0})

@app.route('/meta.json')
def meta_json():
    return jsonify({})

@app.route('/favicon.ico')
def favicon():
    return '', 204

if __name__ == '__main__':
    run_dashboard()
