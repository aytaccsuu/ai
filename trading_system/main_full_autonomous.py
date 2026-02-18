"""
TAM OTONOM TRADING SISTEMI
- Local AI engine (API gerekmez)
- Paper trading (gerçek para kullanmaz)
- 2-3 hafta kesintisiz çalışır
- Tüm kararlar ve işlemler kaydedilir
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import asyncio
import ccxt
from dotenv import load_dotenv
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging
import json
import os
import time

# Telegram bildirim sistemi
try:
    from telegram_notifier import TelegramNotifier
except:
    TelegramNotifier = None

# Hybrid AI Engine (Claude + OpenAI + Local)
from ai_engine.hybrid_ai_engine import HybridAIEngine

# Adaptif Karar Motoru (Kelly Criterion, dinamik esikler)
try:
    from adaptive_engine import AdaptiveEngine
    ADAPTIVE_ENGINE_AVAILABLE = True
except Exception as _ae_err:
    ADAPTIVE_ENGINE_AVAILABLE = False
    print(f'[WARN] AdaptiveEngine yuklenemedi: {_ae_err}')

# TradingView Pattern Detector
from pattern_detector import PatternDetector

# Market Sentiment (Fear & Greed + BTC Dominance)
from market_sentiment import MarketSentiment

# Whale Tracker (Balina Hareketleri)
from whale_tracker import WhaleTracker

# Candlestick Pattern Analyzer (Grafik Okuma)
from technical_analysis.candlestick_patterns import CandlestickAnalyzer

# Crypto News Analyzer (Haber Takibi)
from crypto_news_analyzer import CryptoNewsAnalyzer

# Enhanced Sentiment Analyzer (AI-powered multi-source)
from enhanced_sentiment_analyzer import EnhancedSentimentAnalyzer

# Advanced Trading Strategies (Fibonacci, SMC, Volume Profile)
from ai_engine.advanced_strategies import AdvancedStrategies

# Chart Analyzer (Grafik Görselleştirme + Destek/Direnç)
from chart_analyzer import ChartAnalyzer

# Ekonomik Takvim (Safe Mode)
from economic_calendar import EconomicCalendar

load_dotenv('config/.env')

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/full_autonomous.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def safe_api_call(func, *args, **kwargs):
    """Execute API call with retry logic for network errors"""
    max_retries = 3
    for attempt in range(max_retries):
        try:
            return func(*args, **kwargs)
        except (ccxt.NetworkError, ccxt.RequestTimeout, ccxt.ExchangeNotAvailable) as e:
            if attempt == max_retries - 1:
                logger.error(f"API call failed after {max_retries} attempts: {e}")
                raise e
            wait_time = 2 * (attempt + 1)
            logger.warning(f"Network error: {e}. Retrying in {wait_time}s...")
            time.sleep(wait_time)
        except Exception as e:
            logger.error(f"API Error: {e}")
            raise e


class FullAutonomousTradingSystem:
    """
    Tam otonom trading sistemi
    Local AI ile karar verir, paper trading yapar, her şeyi kaydeder
    """

    def __init__(
        self,
        initial_capital: float = 500.0,
        max_positions: int = 8,  # Increased from 3 for more opportunities
        scan_interval_minutes: int = 5,  # Increased to 5 min for API limit optimization
        run_duration_days: int = 21,
        num_coins_to_monitor: int = 100,  # Increased from 50 for better selection
        min_confidence: float = 0.80,  # Lowered from 0.92 for more trades (strong signals)
        dashboard_callback=None
    ):
        self.initial_capital = initial_capital
        self.max_positions = max_positions
        self.scan_interval = scan_interval_minutes * 60
        self.min_confidence = min_confidence
        self.start_time = datetime.now()
        self.end_time = self.start_time + timedelta(days=run_duration_days)
        self.num_coins_to_monitor = num_coins_to_monitor
        self.dashboard_callback = dashboard_callback

        # Virtual portfolio
        self.balance_usd = initial_capital
        self.positions: Dict = {}
        self.completed_trades: List[Dict] = []
        self.last_trade_time = None  # Track last trade time for rate limiting
        self.last_ai_check_time = datetime.now() # Throttle AI re-evaluations
        self.ai_decisions: List[Dict] = []  # Store AI decisions for dashboard

        # Load previous AI decisions from disk to prevent stale dashboard data
        try:
            if os.path.exists('logs/autonomous_stats.json'):
                with open('logs/autonomous_stats.json', 'r') as f:
                    old_state = json.load(f)
                    if old_state and 'ai_decisions' in old_state:
                        self.ai_decisions = old_state['ai_decisions']
                        logger.info(f"✅ Loaded {len(self.ai_decisions)} previous AI decisions from disk.")
        except Exception as e:
            logger.warning(f"⚠️ Could not load previous AI decisions: {e}")

        # Hybrid AI (auto selects Claude > OpenAI > Local)
        ai_mode = os.getenv('AI_ENGINE', 'local')  # local, auto, groq, openai
        self.ai_engine = HybridAIEngine(preferred_engine=ai_mode)

        # Pattern Detector (TradingView formasyonları)
        self.pattern_detector = PatternDetector()

        # Adaptif Karar Motoru - tum parametreleri dinamik ayarlar
        if ADAPTIVE_ENGINE_AVAILABLE:
            self.adaptive = AdaptiveEngine(initial_capital=initial_capital)
        else:
            self.adaptive = None
        logger.info(f'[ADAPTIVE] Motor: {"AKTIF" if self.adaptive else "DEVRE DISI"}')


        # Database connection for resuming state
        try:
            from db_utils import get_db_connection
            self.load_state_from_db()
        except Exception as e:
            logger.error(f"Failed to load state from DB: {e}")

        # Smart Monitoring State
        self.monitoring_state = {'watch': {}, 'ignore': {}}
        self.load_monitoring_state()

    def load_state_from_db(self):
        """Initialize stats and load open positions/performance from database.

        Guard: balance deduction for locked funds only happens ONCE per position.
        Subsequent calls (e.g. re-sync) use the 'skip duplicate' check inside the loop.
        """
        # 1. Initialize Default Stats FIRST
        self.stats = {
            'cycles_completed': 0,
            'coins_analyzed': 0,
            'buy_signals': 0,
            'sell_signals': 0,
            'buy_orders': 0,    # FIX: was missing, caused KeyError in execute_trade
            'sell_orders': 0,   # FIX: was missing, caused KeyError in execute_trade
            'total_trades': 0,
            'winning_trades': 0,
            'losing_trades': 0,
            'best_trade_pct': 0.0,
            'worst_trade_pct': 0.0,
            'total_pnl_usd': 0.0,
            'initial_balance': self.balance_usd,  # Default to current balance
            'current_balance': self.balance_usd
        }

        # 2. Market Sentiment, Whale Tracker etc.
        self.market_sentiment = MarketSentiment()
        self.whale_tracker = WhaleTracker()
        self.candle_analyzer = CandlestickAnalyzer()
        self.news_analyzer = CryptoNewsAnalyzer()
        self.chart_analyzer = ChartAnalyzer()
        self.economic_calendar = EconomicCalendar()
        self.telegram = TelegramNotifier() if TelegramNotifier else None

        # Advanced Strategies (Fibonacci, SMC, Volume Profile)
        self.advanced_strategies = AdvancedStrategies()
        logger.info("✅ Advanced Trading Strategies initialized")

        # Enhanced Sentiment Analyzer (AI-powered)
        try:
            from ai_assistant import AIAssistant
            self.ai_assistant = AIAssistant()
            self.enhanced_sentiment = EnhancedSentimentAnalyzer(ai_assistant=self.ai_assistant)
            logger.info("✅ Enhanced Sentiment Analyzer initialized with DeepSeek-R1")
        except Exception as e:
            logger.warning(f"⚠️ Enhanced Sentiment disabled: {e}")
            self.ai_assistant = None
            self.enhanced_sentiment = None

        # 3. Load from DB
        try:
            from db_utils import get_db_connection
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Load Open Positions (Case-insensitive check)
            cursor.execute("SELECT symbol, side, entry_price, quantity, leverage, stop_loss, take_profit, created_at, size_usd FROM trades WHERE LOWER(status)='open'")
            rows = cursor.fetchall()
            
            for row in rows:
                symbol = row[0]

                # Standardize symbol: Ensure it has /USDT for consistency with CCXT
                if 'USDT' in symbol and '/' not in symbol:
                    # e.g. BTCUSDT -> BTC/USDT
                    standard_symbol = symbol.replace('USDT', '/USDT')
                    logger.info(f"🔄 Standardizing symbol {symbol} -> {standard_symbol}")
                    symbol = standard_symbol

                # Skip if already loaded (prevent double-loading when called multiple times)
                if symbol in self.positions:
                    logger.debug(f"[STARTUP] {symbol} already in positions - skipping duplicate load")
                    continue

                _entry_price  = float(row[2] or 0)
                _quantity     = float(row[3] or 0)
                _leverage     = float(row[4] or 1)
                _raw_size_usd = float(row[8] or 0)

                # Calculate size_usd if missing or zero in DB
                if _raw_size_usd <= 0:
                    if _leverage > 0:
                        _raw_size_usd = _entry_price * _quantity / _leverage
                    else:
                        _raw_size_usd = _entry_price * _quantity
                    if _raw_size_usd > 0:
                        logger.info(f"🔧 Calculated size_usd for {symbol}: ${_raw_size_usd:.2f}")

                self.positions[symbol] = {
                    'side': row[1],
                    'entry_price': _entry_price,
                    'quantity': _quantity,
                    'leverage': _leverage,
                    'stop_loss': row[5],
                    'take_profit': row[6],
                    'entry_time': datetime.fromisoformat(row[7]) if isinstance(row[7], str) else row[7],
                    'size_usd': _raw_size_usd,
                    'decision': {'action': row[1], 'confidence': 0.0, 'reasoning': 'Resumed from DB'}
                }

                # FIX: locked_funds = calculated size_usd (not raw row[8] which may be 0)
                locked_funds = _raw_size_usd
                if locked_funds > 0:
                    if self.balance_usd >= locked_funds:
                        self.balance_usd -= locked_funds
                        logger.info(f"[STARTUP] {symbol}: locked ${locked_funds:.2f} from balance → remaining ${self.balance_usd:.2f}")
                    else:
                        # Balance too low - position will still be tracked, no further deduction
                        logger.warning(
                            f"⚠️ Balance ${self.balance_usd:.2f} too low for resumed ${locked_funds:.2f} "
                            f"position in {symbol} - tracking without deduction"
                        )

            logger.info(f"✅ Resumed {len(self.positions)} active positions from database.")

            # ── STARTUP VALIDATION: Check live prices for resumed positions ──────
            # If a position hit stop/TP while bot was offline, close it now
            positions_to_close = []
            # exchange may not be initialized yet during __init__ (it's set in initialize())
            if not hasattr(self, 'exchange'):
                logger.info('[STARTUP] Exchange not ready yet - skipping startup validation (will run in scan_cycle)')
            for sym, pos in list(self.positions.items()) if hasattr(self, 'exchange') else []:
                try:
                    ticker = self.exchange.fetch_ticker(sym)
                    live_price = ticker['last']
                    entry = pos['entry_price']
                    side = pos.get('side', 'BUY')
                    sl = pos.get('stop_loss')
                    tp = pos.get('take_profit')
                    lev = pos.get('leverage', 1)
                    size_usd = pos.get('size_usd', 0)

                    price_chg = ((live_price - entry) / entry) * 100
                    if side == 'SELL':
                        price_chg = -price_chg
                    pnl_pct = price_chg * lev
                    pnl_usd = size_usd * (pnl_pct / 100)

                    # Check stop loss / take profit
                    hit_reason = None
                    if sl and side == 'BUY' and live_price <= sl:
                        hit_reason = f'STOP LOSS @ {sl:.4f}'
                    elif sl and side == 'SELL' and live_price >= sl:
                        hit_reason = f'STOP LOSS @ {sl:.4f}'
                    elif tp and side == 'BUY' and live_price >= tp:
                        hit_reason = f'TAKE PROFIT @ {tp:.4f}'
                    elif tp and side == 'SELL' and live_price <= tp:
                        hit_reason = f'TAKE PROFIT @ {tp:.4f}'

                    # Update live PnL on the position
                    pos['current_price'] = live_price
                    pos['pnl_pct'] = pnl_pct
                    pos['pnl_usd'] = pnl_usd

                    if hit_reason:
                        logger.warning(f'[STARTUP] {sym}: Hit {hit_reason} while offline (entry={entry} live={live_price:.4f} pnl={pnl_pct:+.1f}%)')
                        positions_to_close.append((sym, live_price, pnl_pct, pnl_usd, hit_reason))
                    else:
                        logger.info(f'[STARTUP] {sym}: Position OK (entry={entry} live={live_price:.4f} pnl={pnl_pct:+.1f}%)')
                except Exception as val_e:
                    logger.warning(f'[STARTUP] Could not validate {sym}: {val_e}')

            # Close positions that hit stop/TP while offline
            for sym, live_price, pnl_pct, pnl_usd, reason in positions_to_close:
                try:
                    pos = self.positions[sym]
                    size_usd = pos.get('size_usd', 0)
                    new_balance = self.balance_usd + size_usd + pnl_usd
                    logger.warning(f'[STARTUP CLOSE] {sym}: {reason} | PnL: ${pnl_usd:+.2f} ({pnl_pct:+.1f}%) | Balance: ${self.balance_usd:.2f} -> ${new_balance:.2f}')
                    self.balance_usd = new_balance
                    # Normalize symbol for DB update (handle both PAXG/USDT and PAXGUSDT formats)
                    sym_db = sym.replace('/', '')  # PAXG/USDT -> PAXGUSDT
                    sym_slash = sym if '/' in sym else sym.replace('USDT', '/USDT')  # PAXGUSDT -> PAXG/USDT
                    cursor.execute("""
                        UPDATE trades SET status='closed', exit_price=?, pnl=?, pnl_percent=?,
                        exit_reason=?, closed_at=CURRENT_TIMESTAMP
                        WHERE symbol IN (?, ?) AND LOWER(status)='open'
                    """, (live_price, pnl_usd, pnl_pct, reason, sym_db, sym_slash))
                    # Record in completed trades
                    entry_time = pos.get('entry_time')
                    hold_h = 0
                    if isinstance(entry_time, datetime):
                        hold_h = (datetime.now() - entry_time).total_seconds() / 3600
                    self.completed_trades.append({
                        'symbol': sym, 'side': pos['side'],
                        'entry_price': pos['entry_price'], 'exit_price': live_price,
                        'pnl_usd': pnl_usd, 'pnl_pct': pnl_pct,
                        'hold_hours': hold_h, 'reason': reason,
                        'timestamp': datetime.now().isoformat()
                    })
                    del self.positions[sym]
                except Exception as close_e:
                    logger.error(f'Error closing startup position {sym}: {close_e}')
            if positions_to_close:
                conn.commit()
                logger.info(f'[STARTUP] Closed {len(positions_to_close)} positions that hit stop/TP while offline')

            # Load Performance Stats (Case-insensitive check)
            cursor.execute("SELECT COUNT(*), SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END), SUM(pnl), MAX(pnl_percent), MIN(pnl_percent) FROM trades WHERE LOWER(status)='closed'")
            db_stats = cursor.fetchone()
            if db_stats:
                self.stats['total_trades'] = db_stats[0] or 0
                self.stats['winning_trades'] = db_stats[1] or 0
                self.stats['losing_trades'] = (db_stats[0] or 0) - (db_stats[1] or 0)
                self.stats['total_pnl_usd'] = db_stats[2] or 0.0
                self.stats['best_trade_pct'] = db_stats[3] or 0.0
                self.stats['worst_trade_pct'] = db_stats[4] or 0.0

            # Load Recent Trades for Dashboard (Case-insensitive check)
            cursor.execute("""
                SELECT symbol, side, entry_price, exit_price, pnl_percent, pnl, 
                       created_at, exit_reason, ai_confidence, ai_reasoning, 
                       loss_analysis, closed_at, ai_model 
                FROM trades 
                WHERE LOWER(status)='closed' 
                ORDER BY closed_at DESC LIMIT 50
            """)
            trades = cursor.fetchall()
            for t in trades:
                self.completed_trades.append({
                    'symbol': t[0],
                    'action': t[1],
                    'entry_price': t[2],
                    'exit_price': t[3],
                    'profit_pct': t[4],
                    'profit': t[5],
                    'timestamp': t[6], # Keep original creation time as timestamp for some UI compat
                    'closed_at': t[11], # New field
                    'exit_reason': t[7],
                    'confidence': t[8],
                    'reasoning': t[9],
                    'loss_analysis': t[10],
                    'ai_model': t[12]
                })

            # Load Recent AI Decisions for Dashboard
            cursor.execute("SELECT symbol, ai_decision, ai_confidence, ai_reason, created_at FROM trades ORDER BY created_at DESC LIMIT 5")
            decisions = cursor.fetchall()
            for d in decisions:
                self.ai_decisions.append({
                    'symbol': d[0],
                    'action': d[1],
                    'confidence': d[2],
                    'reasoning': d[3],
                    'timestamp': d[4]
                })
                
            conn.close()
            logger.info("✅ Database state (positions, stats, history) loaded successfully.")
        except Exception as e:
            logger.error(f"Error loading DB state: {e}")

    def load_state(self):
        """Load state from JSON file to persist history across restarts"""
        try:
            log_file = 'logs/autonomous_stats.json'
            if os.path.exists(log_file):
                with open(log_file, 'r') as f:
                    data = json.load(f)
                    
                # Restore stats
                if 'stats' in data:
                    saved_stats = data['stats']
                    # Preserve initial_balance from file if exists
                    if 'initial_balance' in saved_stats:
                        self.stats['initial_balance'] = saved_stats['initial_balance']
                    
                    # Update other stats
                    for k, v in saved_stats.items():
                        if k != 'initial_balance': # Already handled or preserve current
                            self.stats[k] = v
                    
                    # Restore balance
                    if 'balance_usd' in data:
                        self.balance_usd = data['balance_usd']
                        
                    # Restore history
                    if 'recent_trades' in data:
                        self.completed_trades = data['recent_trades']
                        
                    # Restore AI decisions
                    if 'ai_decisions' in data:
                        self.ai_decisions = data['ai_decisions']
                    
                    # Restore active positions
                    if 'open_positions' in data:
                        for pos in data['open_positions']:
                            if 'symbol' in pos:
                                # Ensure datetime format
                                if 'entry_time' in pos and isinstance(pos['entry_time'], str):
                                    try: pos['entry_time'] = datetime.fromisoformat(pos['entry_time'])
                                    except: pos['entry_time'] = datetime.now()
                                self.positions[pos['symbol']] = pos
                    
            logger.info(f"✅ Previous state loaded: {len(self.completed_trades)} trades, {len(self.positions)} positions")
        except Exception as e:
            logger.error(f"⚠️ Failed to load previous state: {e}")

    def load_monitoring_state(self):
        """Load smart monitoring state (WATCH/IGNORE lists)"""
        try:
            if os.path.exists('logs/monitoring_state.json'):
                with open('logs/monitoring_state.json', 'r') as f:
                    self.monitoring_state = json.load(f)
                    # Helper cleanup for old ignores
                    now = datetime.now()
                    expired_ignores = []
                    for symbol, data in self.monitoring_state.get('ignore', {}).items():
                        try:
                            ts = datetime.fromisoformat(data['timestamp'])
                            if (now - ts).total_seconds() > 3600: # 1 hour expiry
                                expired_ignores.append(symbol)
                        except: expired_ignores.append(symbol)
                    
                    for s in expired_ignores:
                        del self.monitoring_state['ignore'][s]
                        
                    logger.info(f"✅ Monitoring State Loaded: {len(self.monitoring_state.get('watch', {}))} watching, {len(self.monitoring_state.get('ignore', {}))} ignoring")
        except Exception as e:
            logger.warning(f"⚠️ Could not load monitoring state: {e}")
            self.monitoring_state = {'watch': {}, 'ignore': {}}

    def save_monitoring_state(self):
        """Save smart monitoring state"""
        try:
             with open('logs/monitoring_state.json', 'w') as f:
                json.dump(self.monitoring_state, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving monitoring state: {e}")

    async def initialize(self):
        """Initialize system"""
        logger.info("="*100)
        logger.info(" TAM OTONOM TRADING SISTEMI ".center(100, "="))
        logger.info("="*100)
        logger.info("===== TAM OTONOM TRADING SISTEMI =====")
        logger.info("      Local AI - Paper Trading - No Real Money")
        logger.info("="*100)

        # Load previous state if exists (Priority: DB over JSON)
        # self.load_state()

        logger.info(f"  Başlangıç: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info(f"  Bitiş: {self.end_time.strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info(f"  Süre: {(self.end_time - self.start_time).days} gün")
        logger.info(f"  Başlangıç Sermayesi: ${self.initial_capital:,.2f}")
        logger.info(f"  Max Pozisyon: {self.max_positions}")
        if self.scan_interval >= 60:
            logger.info(f"  Tarama Aralığı: {self.scan_interval // 60} dakika")
        else:
            logger.info(f"  Tarama Aralığı: {self.scan_interval} saniye (ULTRA AGGRESSIVE MODE)")
        
        # Immediate Macro Refresh for Dashboard
        if hasattr(self, 'market_sentiment') and self.market_sentiment:
            logger.info("🌍 Başlangıç Makro verileri çekiliyor...")
            self.market_sentiment.macro_analyzer.get_macro_data()
        
        logger.info("="*100)

        # Binance SPOT (3X Leverage Simülasyonu - Sahte Para ile Test)
        self.exchange = ccxt.binance({
            'apiKey': os.getenv('BINANCE_API_KEY'),
            'secret': os.getenv('BINANCE_API_SECRET'),
            'enableRateLimit': True,
            'options': {
                'defaultType': 'spot',
                'recvWindow': 60000,  # 60 saniye tolerance (timestamp sync için)
                'timeDifference': 0
            }
        })

        # LEVERAGE SIMULATION for paper trading
        self.leverage = 5  # 5x leverage simülasyonu
        self.use_leverage = True

        logger.info("="*100)
        logger.info(" SPOT TRADING - DINAMİK LEVERAGE SİMÜLASYONU (SAHTE PARA) ".center(100, "="))
        logger.info("="*100)
        logger.info("Binance SPOT markets yükleniyor (Dinamik leverage simülasyonu aktif)...")
        logger.info("Binance SPOT markets yükleniyor (Dinamik leverage simülasyonu aktif)...")
        # Retry logic for load_markets explicitly
        for attempt in range(3):
            try:
                markets = self.exchange.load_markets()
                break
            except (ccxt.NetworkError, ccxt.RequestTimeout) as e:
                if attempt == 2: raise e
                logger.warning(f"Failed to load markets: {e}. Retrying...")
                time.sleep(2)

        # USDT SPOT pairs (leverage simülasyonu ile)
        usdt_pairs = [
            s for s, m in markets.items()
            if (m['quote'] == 'USDT' and m['active'] and m['spot'] and
                all(x not in s for x in ['UP', 'DOWN', 'BULL', 'BEAR']))
        ]

        logger.info(f"Toplam SPOT pair bulundu: {len(usdt_pairs)} (Dinamik leverage simülasyonu aktif)")

        tickers = self.exchange.fetch_tickers()

        # IMPROVED FILTERING: High volume + volatility for better opportunities
        filtered_pairs = []
        for s in usdt_pairs:
            ticker = tickers.get(s, {})
            volume = ticker.get('quoteVolume', 0)
            change_24h = abs(ticker.get('percentage', 0))
            
            # Filter criteria:
            # 1. Volume > $1M (high liquidity)
            # 2. 24h change > 3% (volatility for profit opportunities)
            # 3. Exclude stablecoins
            # Filter criteria: Volume > $1M AND (Volatility > 1.0% OR Major Coin)
            major_symbols = ['BTC/USDT', 'ETH/USDT', 'BNB/USDT', 'SOL/USDT', 'XRP/USDT', 'LINK/USDT', 'ADA/USDT']
            if (volume > 1000000 and 
                (change_24h > 1.0 or s in major_symbols) and
                not any(stable in s for stable in ['USDT/', 'USDC/', 'BUSD/', 'DAI/', 'TUSD/'])):
                filtered_pairs.append((s, volume, change_24h))
        
        # Sort by volume (primary) and volatility (secondary)
        filtered_pairs.sort(key=lambda x: (x[1], x[2]), reverse=True)
        
        # Extract just the symbols
        sorted_pairs = [s for s, v, c in filtered_pairs]

        # Limit to specified number of coins
        self.coins_to_monitor = sorted_pairs[:self.num_coins_to_monitor]

        logger.info(f"[OK] {len(self.coins_to_monitor)} high-volume, volatile coins selected (Top {self.num_coins_to_monitor})")
        logger.info(f"[OK] Volume filter: >$1M, Volatility filter: >3% 24h change")
        logger.info(f"[OK] İlk 20: {', '.join(c.split('/')[0] for c in self.coins_to_monitor[:20])}")
        logger.info("="*100)

        # ESKİ VERİ ANALİZİ - AI öğrenmesi için
        logger.info("\n" + "="*100)
        logger.info(" ESKİ VERİ ANALİZİ - AI ÖĞRENME ".center(100, "="))
        logger.info("="*100)
        await self.analyze_historical_patterns()
        logger.info("="*100)

    async def analyze_historical_patterns(self):
        """Eski verileri analiz et - AI öğrenmesi için"""
        logger.info("İlk 20 coin için son 7 günlük verileri analiz ediliyor...")

        patterns_learned = 0
        for i, symbol in enumerate(self.coins_to_monitor[:20]):
            try:
                # Son 7 günlük 1 saatlik veri (168 mum)
                ohlcv = safe_api_call(self.exchange.fetch_ohlcv, symbol, timeframe='1h', limit=168)

                if len(ohlcv) < 50:
                    continue

                closes = [c[4] for c in ohlcv]

                # İndikatörleri hesapla
                sma_20 = sum(closes[-20:]) / 20
                sma_50 = sum(closes[-50:]) / 50

                # RSI
                changes = [closes[i] - closes[i-1] for i in range(1, len(closes))]
                gains = [c if c > 0 else 0 for c in changes[-14:]]
                losses = [abs(c) if c < 0 else 0 for c in changes[-14:]]
                avg_gain = sum(gains) / 14 if gains else 0
                avg_loss = sum(losses) / 14 if losses else 0.001
                rs = avg_gain / avg_loss
                rsi = 100 - (100 / (1 + rs))

                # 7 günlük değişim
                price_change_7d = ((closes[-1] - closes[0]) / closes[0]) * 100

                # AI'ye pattern öğret (basit analiz)
                pattern_data = {
                    'symbol': symbol,
                    'rsi': rsi,
                    'sma_20': sma_20,
                    'sma_50': sma_50,
                    'price': closes[-1],
                    'change_7d': price_change_7d
                }

                # AI'nin geçmiş verilerden öğrenmesi
                # NOT: make_trading_decision yerine doğrudan LocalAI analizi kullanıyoruz
                # böylece confirmation_counts kirletilmiyor ve gerçek pozisyon açılmıyor
                decision = None
                local_eng = getattr(self.ai_engine, 'engines', {}).get('local')
                if local_eng and hasattr(local_eng, 'make_trading_decision'):
                    try:
                        decision = local_eng.make_trading_decision(
                            symbol=symbol,
                            current_price=closes[-1],
                            indicators={
                                'rsi': rsi,
                                'sma_20': sma_20,
                                'sma_50': sma_50,
                                'price_change_24h_pct': price_change_7d / 7
                            },
                            market_context={
                                'trend': 'up' if sma_20 > sma_50 else 'down',
                                'volatility': 'high' if abs(price_change_7d) > 10 else 'low'
                            },
                            portfolio_state={
                                'balance_usd': self.balance_usd,
                                'open_positions': len(self.positions),
                                'max_positions': self.max_positions
                            }
                        )
                        # Tarihsel analiz için confirmation_counts'ı sıfırla
                        # (bu pre-warm kararları gerçek sinyaller değil)
                        if hasattr(local_eng, '_confirmation_counts'):
                            local_eng._confirmation_counts.clear()
                    except Exception as _hist_e:
                        logger.debug(f"Historical pattern AI error for {symbol}: {_hist_e}")

                if decision:
                    patterns_learned += 1
                    logger.info(f"  {symbol}: {decision['action']} ({decision['confidence']:.0%} güven)")

                if (i + 1) % 5 == 0:
                    logger.info(f"  İlerleme: {i+1}/20 coin analiz edildi...")
                    await asyncio.sleep(0.5)  # Rate limit

            except Exception as e:
                logger.error(f"Pattern analiz hatası {symbol}: {e}")
                continue

        logger.info(f"\n[OK] {patterns_learned} pattern öğrenildi - AI hazır!")

    def _calculate_ema(self, data: List[float], window: int) -> List[float]:
        """Calculate Exponential Moving Average"""
        if not data: return []
        alpha = 2 / (window + 1)
        ema = [data[0]]
        for i in range(1, len(data)):
            ema.append(alpha * data[i] + (1 - alpha) * ema[-1])
        return ema

    def _calculate_rsi_series(self, ohlcv: List, period: int = 14) -> List[float]:
        """
        Returns RSI value for every candle in ohlcv (same length as closes).
        Used by divergence detection to get RSI at each swing point.
        """
        try:
            closes = [c[4] for c in ohlcv]
            if len(closes) < period + 1:
                return []
            rsi_values = [50.0] * period  # pad first N with neutral
            changes = [closes[i] - closes[i-1] for i in range(1, len(closes))]
            # Wilder smoothed RS
            gains  = [max(c, 0) for c in changes[:period]]
            losses = [abs(min(c, 0)) for c in changes[:period]]
            avg_gain = sum(gains) / period
            avg_loss = sum(losses) / period if sum(losses) > 0 else 0.001
            rsi_values.append(100 - (100 / (1 + avg_gain / avg_loss)))
            for i in range(period, len(changes)):
                g = max(changes[i], 0)
                l = abs(min(changes[i], 0))
                avg_gain = (avg_gain * (period - 1) + g) / period
                avg_loss = (avg_loss * (period - 1) + l) / period
                rs = avg_gain / (avg_loss if avg_loss > 0 else 0.001)
                rsi_values.append(100 - (100 / (1 + rs)))
            return rsi_values
        except Exception:
            return []

    def _build_portfolio_state(self, symbol: str) -> Dict:
        """Build rich portfolio state with trade history for AI decisions"""
        state = {
            'balance_usd': self.balance_usd,
            'start_balance_usd': getattr(self, 'start_balance_usd', self.balance_usd),
            'open_positions': len(self.positions),
            'max_positions': self.max_positions,
            'total_trades': self.stats.get('total_trades', 0),
            'win_rate': self.stats.get('win_rate', 0),
            'total_pnl_usd': self.stats.get('total_pnl_usd', 0),
            'last_winning_pattern': 'N/A',
            'last_losing_pattern': 'N/A',
            'coin_history': 'İlk analiz'
        }
        
        try:
            # Load recent trades from stats file
            stats_path = 'logs/autonomous_stats.json'
            if os.path.exists(stats_path):
                with open(stats_path, 'r', encoding='utf-8') as f:
                    all_data = json.load(f)
                
                recent_trades = all_data.get('recent_trades', [])
                
                # Find last winning/losing patterns
                for t in reversed(recent_trades):
                    if t.get('profit_usd', 0) > 0 and state['last_winning_pattern'] == 'N/A':
                        state['last_winning_pattern'] = t.get('reasoning', 'N/A')[:80]
                    elif t.get('profit_usd', 0) < 0 and state['last_losing_pattern'] == 'N/A':
                        state['last_losing_pattern'] = t.get('reasoning', 'N/A')[:80]
                    if state['last_winning_pattern'] != 'N/A' and state['last_losing_pattern'] != 'N/A':
                        break
                
                # Coin-specific history
                coin_trades = [t for t in recent_trades if t.get('symbol') == symbol]
                if coin_trades:
                    wins = sum(1 for t in coin_trades if t.get('profit_usd', 0) > 0)
                    losses = len(coin_trades) - wins
                    total_pnl = sum(t.get('profit_usd', 0) for t in coin_trades)
                    last_trade = coin_trades[-1]
                    state['coin_history'] = (
                        f"{len(coin_trades)} işlem ({wins}W/{losses}L), "
                        f"PnL: ${total_pnl:.2f}, "
                        f"Son: {last_trade.get('exit_reason', 'N/A')}"
                    )
        except Exception as e:
            logger.debug(f"Portfolio state enrichment error: {e}")
        
        return state

    def _calculate_indicators(self, ohlcv: List) -> Dict:
        """Calculate all technical indicators centrally"""
        try:
            if not ohlcv or len(ohlcv) < 50: return {}
            
            closes = [c[4] for c in ohlcv]
            highs = [c[2] for c in ohlcv]
            lows = [c[3] for c in ohlcv]
            
            current_price = closes[-1]
            
            # 1. RSI
            changes = [closes[i] - closes[i-1] for i in range(1, len(closes))]
            gains = [c if c > 0 else 0 for c in changes[-14:]]
            losses = [abs(c) if c < 0 else 0 for c in changes[-14:]]
            avg_gain = sum(gains) / 14 if gains else 0
            avg_loss = sum(losses) / 14 if losses else 0.001
            rs = avg_gain / avg_loss
            rsi = 100 - (100 / (1 + rs))
            
            # 2. SMA
            sma_20 = sum(closes[-20:]) / 20
            sma_50 = sum(closes[-50:]) / 50
            
            # 3. MACD (12, 26, 9)
            ema_12 = self._calculate_ema(closes, 12)
            ema_26 = self._calculate_ema(closes, 26)
            macd_line = []
            if len(ema_12) == len(ema_26):
                macd_line = [e12 - e26 for e12, e26 in zip(ema_12, ema_26)]
            
            macd_val = macd_line[-1] if macd_line else 0
            
            # Signal Line (EMA 9 of MACD Line)
            macd_signal = 0
            if len(macd_line) >= 9:
                signal_line = self._calculate_ema(macd_line, 9)
                macd_signal = signal_line[-1]
                
            macd_hist = macd_val - macd_signal

            # 4. Bollinger Bands (20, 2)
            # SMA20 is already calculated
            variance = sum([((x - sma_20) ** 2) for x in closes[-20:]]) / 20
            std_dev = variance ** 0.5
            bb_upper = sma_20 + (2 * std_dev)
            bb_lower = sma_20 - (2 * std_dev)
            
            # 5. Stochastic (14, 3)
            # Find lowest low and highest high in last 14 periods
            low_14 = min(lows[-14:])
            high_14 = max(highs[-14:])
            
            stoch_k = 50
            if high_14 - low_14 > 0:
                stoch_k = 100 * ((current_price - low_14) / (high_14 - low_14))
            
            # Stoch D (SMA 3 of K) - approximate with just K if history hard, 
            # but we can calc K for last 3 candles easily
            # Simplified: just use K for now or simple smoothing
            stoch_d = stoch_k # Placeholder if we don't calculate series
            
            # 6. EMA200 (Long-term trend filter)
            ema_200 = None
            if len(closes) >= 200:
                ema_200 = self._calculate_ema(closes, 200)[-1]
            elif len(closes) >= 50:
                ema_200 = sum(closes[-50:]) / 50  # SMA50 fallback

            # 7. ATR (Average True Range) - Volatility for dynamic SL/TP
            atr = 0
            if len(ohlcv) >= 14:
                true_ranges = []
                for i in range(1, 15):
                    idx = -(15 - i)
                    prev_close = closes[idx - 1] if abs(idx - 1) <= len(closes) else closes[0]
                    tr = max(
                        highs[idx] - lows[idx],
                        abs(highs[idx] - prev_close),
                        abs(lows[idx] - prev_close)
                    )
                    true_ranges.append(tr)
                atr = sum(true_ranges) / len(true_ranges)
            atr_pct = (atr / current_price) * 100 if current_price > 0 else 0

            # 8. Volume Spike (compared to 20-period average)
            avg_volume_20 = sum([c[5] for c in ohlcv[-20:]]) / 20
            current_volume = ohlcv[-1][5]
            volume_spike = current_volume / avg_volume_20 if avg_volume_20 > 0 else 1.0

            return {
                'rsi': rsi,
                'sma_20': sma_20,
                'sma_50': sma_50,
                'sma_200': ema_200 or sma_50,
                'ema_200': ema_200,
                'macd_line': macd_val,
                'macd_signal': macd_signal,
                'macd_hist': macd_hist,
                'bb_upper': bb_upper,
                'bb_lower': bb_lower,
                'stoch_k': stoch_k,
                'stoch_d': stoch_d,
                'atr': atr,
                'atr_pct': atr_pct,
                'price_change_24h_pct': ((current_price - closes[-24]) / closes[-24]) * 100 if len(closes) >= 24 else 0,
                'volume_spike': volume_spike
            }
        except Exception as e:
            logger.error(f"Indicator calculation error: {e}")
            return {}

    async def analyze_coin(self, symbol: str) -> Optional[Dict]:
        """Analyze coin and get AI decision"""
        try:
            # 1. Veri toplama ve Temel Analiz
            ohlcv = safe_api_call(self.exchange.fetch_ohlcv, symbol, timeframe='1h', limit=100)
            if not ohlcv or len(ohlcv) < 50:
                return None

            closes = [c[4] for c in ohlcv]
            highs = [c[2] for c in ohlcv]
            lows = [c[3] for c in ohlcv]
            opens = [c[1] for c in ohlcv]
            volumes = [c[5] for c in ohlcv]
            current_price = closes[-1]

            logger.info(f"🔍 [{symbol}] Derin analiz başlatıldı (${current_price:,.4f})")

            # 2. Candlestick Pattern Analizi (Grafik Okuma)
            # Son 10 mumu analiz et
            candle_data = []
            for i in range(max(0, len(ohlcv) - 10), len(ohlcv)):
                candle_data.append({
                    'open': opens[i],
                    'high': highs[i],
                    'low': lows[i],
                    'close': closes[i],
                    'volume': volumes[i]
                })

            candle_analysis = self.candle_analyzer.analyze_candles(candle_data)
            if candle_analysis['patterns']:
                logger.info(f"   - Candlestick Pattern: {', '.join(candle_analysis['patterns'])} → {candle_analysis['signal']} ({candle_analysis['strength']}%)")

            # 3. Teknik Göstergeler
            # 3. Teknik Göstergeler
            indicators = self._calculate_indicators(ohlcv)
            if not indicators: return None
            
            rsi = indicators['rsi']
            sma_20 = indicators['sma_20']
            sma_50 = indicators['sma_50']
            price_change_24h = indicators['price_change_24h_pct']
            
            logger.debug(f"   - Göstergeler: RSI {rsi:.1f}, MACD Hist: {indicators['macd_hist']:.4f}, BB Width: {(indicators['bb_upper']-indicators['bb_lower']):.2f}")

            # 3. Formasyon ve Pattern Analizi
            patterns = self.pattern_detector.detect_all_patterns(closes, highs, lows)
            if patterns:
                 all_patterns = patterns.get('bullish', []) + patterns.get('bearish', []) + patterns.get('neutral', [])
                 if all_patterns:
                    logger.info(f"   - Formasyon Tespit Edildi: {', '.join(all_patterns)}")

            # 4. Market Duyarlılığı
            market_overview = self.market_sentiment.get_market_overview()

            # 5. Balina Takibi
            whale_signal = self.whale_tracker.get_whale_signals_for_coin(symbol)
            if whale_signal and whale_signal.get('signal') != 'NEUTRAL':
                logger.info(f"   - Balina Aktivitesi: {whale_signal.get('signal')} ({whale_signal.get('strength')})")

            # 6. News Sentiment (10 dakikada bir güncellenir - cache'li)
            news_sentiment = self.news_analyzer.get_crypto_news_sentiment()

            # 6.5. Enhanced AI-Powered Sentiment (Multi-source aggregation)
            enhanced_sentiment = None
            if self.enhanced_sentiment and news_sentiment.get('news'):
                try:
                    enhanced_sentiment = self.enhanced_sentiment.get_enhanced_sentiment(news_sentiment.get('news', []))
                    if enhanced_sentiment and enhanced_sentiment.get('score', 0) != 0:
                        logger.info(f"   - Enhanced Sentiment (AI): {enhanced_sentiment.get('score'):+.1f}/100 (conf: {enhanced_sentiment.get('confidence'):.0%})")
                        # Override basic sentiment with enhanced version
                        news_sentiment['score'] = enhanced_sentiment['score']
                        news_sentiment['confidence'] = enhanced_sentiment['confidence']
                        news_sentiment['reasoning'] = enhanced_sentiment.get('reasoning', '')
                except Exception as e:
                    logger.warning(f"Enhanced sentiment analysis failed: {e}")

            if news_sentiment.get('score', 0) != 0:
                logger.info(f"   - News Sentiment: {news_sentiment.get('score'):+.1f} ({news_sentiment.get('reasoning')})")

            # 6.5. Chart Analysis (Destek/Direnç + Grafik)
            ohlcv_formatted = []
            for candle in ohlcv:
                ohlcv_formatted.append({
                    'timestamp': candle[0],
                    'open': candle[1],
                    'high': candle[2],
                    'low': candle[3],
                    'close': candle[4],
                    'volume': candle[5]
                })

            chart_analysis = self.chart_analyzer.analyze_chart_with_ai(
                symbol=symbol,
                ohlcv_data=ohlcv_formatted,
                indicators={'rsi': rsi, 'sma_20': sma_20, 'sma_50': sma_50}
            )

            if chart_analysis.get('signals'):
                logger.info(f"   - Chart Signals: {len(chart_analysis['signals'])} fırsat tespit edildi")
                for sig in chart_analysis['signals'][:2]:
                    logger.info(f"     • {sig['type']}: {sig['reason']}")

            # 6.6. Advanced Strategy Analysis (Fibonacci, SMC, Volume Profile)
            fib_analysis = None
            smc_analysis = None
            volume_profile = None

            try:
                # Fibonacci Retracement
                fib_analysis = self.advanced_strategies.fibonacci_retracement(
                    highs=highs, lows=lows, current_price=current_price
                )
                if fib_analysis and fib_analysis.get('signal'):
                    logger.info(f"   - Fibonacci: {fib_analysis['signal']} ({fib_analysis['reasoning']})")

                # Smart Money Concepts (Order Blocks, Liquidity Sweeps, FVG)
                smc_analysis = self.advanced_strategies.smart_money_concepts(
                    highs=highs, lows=lows, closes=closes,
                    volumes=volumes, current_price=current_price
                )
                if smc_analysis and smc_analysis.get('signal'):
                    logger.info(f"   - SMC: {smc_analysis['signal']} | {smc_analysis['reasoning']}")

                # Volume Profile & VWAP
                volume_profile = self.advanced_strategies.volume_profile_analysis(
                    ohlcv_data=ohlcv_formatted, current_price=current_price
                )
                if volume_profile and volume_profile.get('signal'):
                    logger.info(f"   - Volume Profile: VWAP=${volume_profile['vwap']:.4f} ({volume_profile['distance_to_vwap_pct']:+.2f}%)")

            except Exception as e:
                logger.warning(f"Advanced strategies error for {symbol}: {e}")

            # 6.7. Multi-Timeframe Data (FIX 1 - 4h trend + 15m trigger)
            mtf_4h  = {}
            mtf_15m = {}
            try:
                ohlcv_4h = safe_api_call(self.exchange.fetch_ohlcv, symbol, timeframe='4h', limit=60)
                if ohlcv_4h and len(ohlcv_4h) >= 20:
                    ind_4h = self._calculate_indicators(ohlcv_4h)
                    if ind_4h:
                        mtf_4h = {
                            'rsi':          ind_4h.get('rsi', 50),
                            'sma_20':       ind_4h.get('sma_20', current_price),
                            'sma_50':       ind_4h.get('sma_50', current_price),
                            'macd_hist':    ind_4h.get('macd_hist', 0),
                            'current_price': ohlcv_4h[-1][4],
                        }
                        logger.debug(f"   - 4h RSI:{ind_4h['rsi']:.1f}")
            except Exception as e:
                logger.debug(f"MTF 4h fetch error {symbol}: {e}")

            try:
                ohlcv_15m = safe_api_call(self.exchange.fetch_ohlcv, symbol, timeframe='15m', limit=50)
                if ohlcv_15m and len(ohlcv_15m) >= 20:
                    ind_15m = self._calculate_indicators(ohlcv_15m)
                    if ind_15m:
                        mtf_15m = {
                            'rsi':          ind_15m.get('rsi', 50),
                            'sma_20':       ind_15m.get('sma_20', current_price),
                            'sma_50':       ind_15m.get('sma_50', current_price),
                            'macd_hist':    ind_15m.get('macd_hist', 0),
                            'current_price': ohlcv_15m[-1][4],
                        }
            except Exception as e:
                logger.debug(f"MTF 15m fetch error {symbol}: {e}")

            # 6.8. Swing Points for Divergence Detection (FIX 10)
            # Detect local highs/lows and their RSI values over last 50 candles
            price_highs = []
            price_lows  = []
            rsi_highs   = []
            rsi_lows    = []
            try:
                rsi_series = self._calculate_rsi_series(ohlcv)
                if rsi_series and len(rsi_series) >= 5:
                    # Simple swing detection: local high = higher than 2 neighbors on each side
                    for idx in range(2, len(closes) - 2):
                        # Swing high
                        if closes[idx] >= closes[idx-1] and closes[idx] >= closes[idx-2] and \
                           closes[idx] >= closes[idx+1] and closes[idx] >= closes[idx+2]:
                            price_highs.append(closes[idx])
                            if idx < len(rsi_series):
                                rsi_highs.append(rsi_series[idx])
                        # Swing low
                        if closes[idx] <= closes[idx-1] and closes[idx] <= closes[idx-2] and \
                           closes[idx] <= closes[idx+1] and closes[idx] <= closes[idx+2]:
                            price_lows.append(closes[idx])
                            if idx < len(rsi_series):
                                rsi_lows.append(rsi_series[idx])
                    # Keep only last 3 swings
                    price_highs = price_highs[-3:]
                    rsi_highs   = rsi_highs[-3:]
                    price_lows  = price_lows[-3:]
                    rsi_lows    = rsi_lows[-3:]
            except Exception as e:
                logger.debug(f"Swing detection error {symbol}: {e}")

            # 6.9. BB width history for squeeze detection (FIX 9)
            avg_bb_width_pct = 0
            try:
                bb_widths = []
                for i in range(max(0, len(ohlcv) - 20), len(ohlcv)):
                    ind_slice = self._calculate_indicators(ohlcv[max(0, i-19):i+1])
                    if ind_slice and ind_slice.get('bb_upper') and ind_slice.get('bb_lower'):
                        w = (ind_slice['bb_upper'] - ind_slice['bb_lower']) / ind_slice['sma_20'] * 100
                        bb_widths.append(w)
                if bb_widths:
                    avg_bb_width_pct = sum(bb_widths) / len(bb_widths)
            except Exception as e:
                logger.debug(f"BB width history error {symbol}: {e}")

            # 7. AI Karar Mekanizması
            logger.debug(f"   - AI motoruna veriler gönderiliyor...")

            # Prepare indicators dict for AI and DB saving
            analysis_indicators = {
                'rsi': rsi,
                'sma_20': sma_20,
                'sma_50': sma_50,
                'sma_200': indicators.get('sma_200', sma_50),
                'ema_200': indicators.get('ema_200'),
                'price_change_24h_pct': price_change_24h,
                'macd_line': indicators.get('macd_line', 0),
                'macd_signal': indicators.get('macd_signal', 0),
                'macd_hist': indicators.get('macd_hist', 0),
                'bb_upper': indicators.get('bb_upper', 0),
                'bb_lower': indicators.get('bb_lower', 0),
                'stoch_k': indicators.get('stoch_k', 50),
                'atr_pct': indicators.get('atr_pct', 2.0),
                'volume_spike': indicators.get('volume_spike', 1.0),
                'current_price': current_price,
                'symbol': symbol,
                'patterns': patterns,
                'candlestick_patterns': candle_analysis,
                'market_sentiment': market_overview,
                'whale_activity': whale_signal,
                'news_sentiment': news_sentiment,
                'chart_analysis': chart_analysis,
                'economic_calendar': self.economic_calendar.fetch_calendar() if self.economic_calendar else [],
                # Advanced Strategy signals
                'fibonacci': fib_analysis,
                'smc': smc_analysis,
                'volume_profile': volume_profile,
                # FIX 1: Multi-timeframe data
                'mtf_4h':  mtf_4h,
                'mtf_15m': mtf_15m,
                # FIX 9: BB squeeze support
                'avg_bb_width_pct': avg_bb_width_pct,
                # FIX 10: Divergence swing points
                'price_highs': price_highs,
                'price_lows':  price_lows,
                'rsi_highs':   rsi_highs,
                'rsi_lows':    rsi_lows,
            }

            decision = self.ai_engine.make_trading_decision(
                symbol=symbol,
                current_price=current_price,
                indicators=analysis_indicators,
                market_context={},
                portfolio_state=self._build_portfolio_state(symbol)
            )

            # Inject market data into decision for DB persistence
            if decision:
                decision['market_data'] = analysis_indicators

            # Store AI decision for dashboard (keep last 50)
            if decision:
                decision['timestamp'] = datetime.now().isoformat()
                self.ai_decisions.append(decision)
                if len(self.ai_decisions) > 50:
                    self.ai_decisions = self.ai_decisions[-50:]

                # SMART MONITORING UPDATE
                monitoring = decision.get('monitoring', 'NORMAL')
                timestamp = datetime.now().isoformat()
                
                if monitoring == 'WATCH':
                    self.monitoring_state.setdefault('watch', {})[symbol] = {
                        'symbol': symbol,
                        'confidence': decision.get('confidence', 0),
                        'reasoning': decision.get('reasoning', ''),
                        'current_price': current_price,
                        'timestamp': timestamp
                    }
                    if 'ignore' in self.monitoring_state and symbol in self.monitoring_state['ignore']:
                        del self.monitoring_state['ignore'][symbol]
                    logger.info(f"👀 WATCH LIST: {symbol} eklendi/güncellendi")
                    
                elif monitoring == 'IGNORE':
                    self.monitoring_state.setdefault('ignore', {})[symbol] = {
                        'symbol': symbol,
                        'timestamp': timestamp
                    }
                    if 'watch' in self.monitoring_state and symbol in self.monitoring_state['watch']:
                        del self.monitoring_state['watch'][symbol]
                    logger.info(f"🙈 IGNORE LIST: {symbol} eklendi (1 saat yok sayılacak)")
                
                self.save_monitoring_state()

            return decision

        except Exception as e:
            logger.error(f"Analiz hatası {symbol}: {e}")
            return None

    async def execute_order(self, decision: Dict) -> bool:
        """Execute BUY or SELL (SHORT) order"""
        symbol = decision['symbol']
        side = decision.get('action', 'BUY')

        if len(self.positions) >= self.max_positions:
            logger.info(f"⚠️ Max positions ({self.max_positions}) reached ({len(self.positions)} open), skipping {symbol}")
            return False

        # AYNI COIN KONTROLÜ: Zaten açık pozisyon varsa yenisini açma
        if symbol in self.positions:
            logger.info(f"⚠️ Position already open for {symbol}, skipping")
            return False

        # ADAPTIF GUVEN ESIGI: Adaptive motor veya fallback statik esik
        confidence = decision.get('confidence', 0)
        current_pos_count = len(self.positions)
        if self.adaptive:
            effective_min_confidence = self.adaptive.get_effective_min_confidence(current_pos_count)
            self.min_confidence = self.adaptive.min_confidence  # Dashboard icin senkronize et
        else:
            # Fallback statik esik
            if current_pos_count >= 4:
                effective_min_confidence = 0.90
            elif current_pos_count == 3:
                effective_min_confidence = 0.85
            else:
                effective_min_confidence = self.min_confidence
        if confidence < effective_min_confidence:
            logger.info(
                f"ESIK: {confidence:.2%} < {effective_min_confidence:.2%} "
                f"(pos={current_pos_count}/{self.max_positions}) "
                f"{symbol} atlandi"
            )
            return False


        try:
            ticker = self.exchange.fetch_ticker(symbol)
            price = ticker['last']

            # === ADAPTIF MOTOR: Pozisyon Boyu + Kaldirac + TP/SL ===
            if self.adaptive:
                # ATR ve volatilite hesapla (1h OHLCV ile)
                try:
                    ohlcv_1h = self.exchange.fetch_ohlcv(symbol, '1h', limit=30)
                    atr_pct  = self.adaptive.get_atr_pct(ohlcv_1h)
                    vol_pct  = self.adaptive.get_volatility_pct(ohlcv_1h)
                except Exception:
                    atr_pct, vol_pct = 3.0, 5.0

                # Pozisyon boyu (Kelly Criterion)
                position_size_usd = self.adaptive.get_position_size(
                    balance=self.balance_usd,
                    confidence=confidence,
                    n_open_positions=len(self.positions),
                    volatility_pct=vol_pct
                )

                # Kaldirac
                leverage = self.adaptive.get_leverage(
                    confidence=confidence,
                    volatility_pct=vol_pct
                )
                if not self.use_leverage:
                    leverage = 1

                # TP / SL
                take_profit, stop_loss = self.adaptive.get_tp_sl(
                    price=price, side=side,
                    confidence=confidence,
                    atr_pct=atr_pct,
                    volatility_pct=vol_pct
                )

                tp_pct = abs(take_profit - price) / price * 100
                sl_pct = abs(stop_loss  - price) / price * 100
                logger.info(
                    f"[ADAPTIVE] {symbol} boyut={position_size_usd:.2f}$ "
                    f"lev={leverage}x TP={tp_pct:.1f}% SL={sl_pct:.1f}% "
                    f"ATR={atr_pct:.1f}% vol={vol_pct:.1f}%"
                )
            else:
                # Adaptif motor yok: eski sabit mantik
                ai_size_pct = decision.get('position_size_pct', 10.0) / 100.0
                if confidence >= 0.92:
                    position_size_usd = min(self.balance_usd * 0.20, self.balance_usd * ai_size_pct)
                    logger.info(f"VERY HIGH confidence ({confidence:.2%}) - Position: ${position_size_usd:.2f}")
                elif confidence >= 0.88:
                    position_size_usd = min(self.balance_usd * 0.15, self.balance_usd * ai_size_pct)
                    logger.info(f"HIGH confidence ({confidence:.2%}) - Position: ${position_size_usd:.2f}")
                elif confidence >= 0.83:
                    position_size_usd = min(self.balance_usd * 0.12, self.balance_usd * ai_size_pct)
                    logger.info(f"GOOD confidence ({confidence:.2%}) - Position: ${position_size_usd:.2f}")
                else:
                    position_size_usd = self.balance_usd * 0.08
                    logger.info(f"BASE confidence ({confidence:.2%}) - Position: ${position_size_usd:.2f}")

                base_leverage = 5
                dynamic_leverage = base_leverage
                if confidence >= 0.95:
                    dynamic_leverage = 30
                elif confidence >= 0.90:
                    dynamic_leverage = 20
                elif confidence >= 0.85:
                    dynamic_leverage = 10
                leverage = max(decision.get('leverage', 1), dynamic_leverage) if self.use_leverage else 1

                stop_loss_pct   = decision.get('stop_loss_pct', 3)
                take_profit_pct = decision.get('take_profit_pct', 8)
                if side == 'BUY':
                    stop_loss   = price * (1 - stop_loss_pct / 100)
                    take_profit = price * (1 + take_profit_pct / 100)
                else:
                    stop_loss   = price * (1 + stop_loss_pct / 100)
                    take_profit = price * (1 - take_profit_pct / 100)

            # Quantity hesapla (position_size / fiyat)
            quantity = position_size_usd / price if price > 0 else 0.0

            # Minimum islem buyuklugu: 
            if position_size_usd < 5:
                position_size_usd = min(self.balance_usd, 5.0)
                quantity = position_size_usd / price if price > 0 else 0.0

            # Yeterli bakiye kontrolu
            if self.balance_usd < position_size_usd or position_size_usd < 5:
                logger.warning(f"Insufficient balance: ${self.balance_usd:.2f} < ${position_size_usd:.2f}")
                return False

            # LIQUIDATION PRICE CALCULATION
            # Long: liq = entry * (1 - 1/leverage) | Short: liq = entry * (1 + 1/leverage)
            if leverage > 1:
                if side == 'BUY':
                    liquidation_price = price * (1 - 1 / leverage)
                else:  # SHORT
                    liquidation_price = price * (1 + 1 / leverage)
            else:
                liquidation_price = 0  # No liquidation without leverage

            # Telegram bildirimi
            telegram_sent = False
            if self.telegram and self.telegram.enabled:
                try:
                    self.telegram.send_trade_notification(
                        symbol=symbol.replace('/USDT', ''),
                        side=side,
                        price=price,
                        quantity=quantity,
                        size_usd=position_size_usd,
                        tp=take_profit,
                        sl=stop_loss
                    )
                    telegram_sent = True
                except: pass

            self.positions[symbol] = {
                'side': side,
                'entry_price': price,
                'quantity': quantity,
                'size_usd': position_size_usd,
                'leverage': leverage,
                'entry_time': datetime.now(),
                'stop_loss': stop_loss,
                'take_profit': take_profit,
                'liquidation_price': liquidation_price,
                'decision': decision,
                'telegram_notified': telegram_sent
            }

            self.balance_usd -= position_size_usd
            # total_trades should only count closed trades for the stats
            # Safety: ensure keys exist even if loaded from old JSON without them
            self.stats.setdefault('buy_orders', 0)
            self.stats.setdefault('sell_orders', 0)
            if side == 'BUY': self.stats['buy_orders'] += 1
            else: self.stats['sell_orders'] += 1
            self.stats['total_trades'] += 1 # We count opens as trades involved
            
            logger.info(f"✅ ORDER EXECUTED: {side} {symbol} @ ${price:.4f} (${position_size_usd:.2f}, {leverage}x)")

            # We don't add to completed_trades here anymore to avoid 0-profit entries in history
            # completed_trades should only contain closed trades for the dashboard history

            logger.info("="*100)
            logger.info(f"🚀 [{'LONG' if side=='BUY' else 'SHORT'}] {symbol} @ ${price:,.4f}")
            effective_position_usd = position_size_usd * leverage
            logger.info(f"   💰 Position Size: ${position_size_usd:,.2f} ({leverage}x leverage = ${effective_position_usd:,.2f} exposure)")
            logger.info(f"   📊 Confidence: {confidence*100:.1f}% | Quantity: {quantity:.6f}")
            logger.info(f"   🎯 Take Profit: ${take_profit:,.4f} (+{take_profit_pct:.1f}%)")
            logger.info(f"   🛡️  Stop Loss: ${stop_loss:,.4f} (-{stop_loss_pct:.1f}%)")
            logger.info(f"   💣 Liquidation: ${liquidation_price:,.4f}")
            logger.info(f"   💡 Reasoning: {decision.get('reasoning', 'N/A')}")
            logger.info(f"   💵 Remaining Balance: ${self.balance_usd:,.2f}")
            logger.info("="*100)

            # VERİTABANINA KAYDET (AÇIK POZİSYON)
            try:
                from db_utils import get_db_connection
                conn = get_db_connection()
                cursor = conn.cursor()
                
                # Market Context (Indicators)
                market_data_json = json.dumps(decision.get('market_data', {}))
                
                cursor.execute("""
                    INSERT INTO trades (
                        symbol, side, entry_price, quantity, leverage, 
                        stop_loss, take_profit, status, ai_confidence, 
                        ai_reasoning, created_at, size_usd, ai_model,
                        ai_decision, ai_reason, market_data
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    symbol, side, price, quantity, leverage,
                    stop_loss, take_profit, 'open', confidence,
                    decision.get('reasoning', 'N/A'),
                    datetime.now().isoformat(), position_size_usd,
                    decision.get('ai_engine', 'unknown'),
                    decision.get('action', 'BUY'), # ai_decision
                    decision.get('reasoning', 'N/A')[:50], # ai_reason (short) - using truncate
                    market_data_json
                ))
                conn.commit()
                conn.close()
                logger.debug(f"✅ Position {symbol} saved to DB with FULL CONTEXT")
            except Exception as e:
                logger.error(f"Error saving open position to DB: {e}")

            # Dashboard update
            if self.dashboard_callback:
                try: self.dashboard_callback(self.get_dashboard_data())
                except: pass

            return True

        except Exception as e:
            logger.error(f"İşlem hatası {symbol}: {e}")
            return False

    async def execute_sell(self, symbol: str, reason: str = "") -> bool:
        """Close position (SELL for BUY, BUY for SHORT)"""
        if symbol not in self.positions:
            return False

        try:
            ticker = safe_api_call(self.exchange.fetch_ticker, symbol)
            price = ticker['last']

            pos = self.positions[symbol]
            side = pos.get('side', 'BUY')
            
            # Profit/Loss calculation
            if side == 'BUY':
                profit_usd = (price - pos['entry_price']) * pos['quantity']
            else: # SHORT
                profit_usd = (pos['entry_price'] - price) * pos['quantity']
                
            profit_pct = (profit_usd / pos['size_usd']) * 100 if pos['size_usd'] > 0 else 0
            return_to_balance = pos['size_usd'] + profit_usd
            hold_hours = (datetime.now() - pos['entry_time']).total_seconds() / 3600

            # Telegram bildirimi - ÖNCELİKLE GÖNDER (retry sırasında tekrar gönderilmeyi önlemek için)
            # Sadece daha önce bildirilmemişse gönder
            if self.telegram and self.telegram.enabled and not pos.get('telegram_notified_sell', False):
                try:
                    self.telegram.send_trade_notification(
                        symbol=symbol.replace('/USDT', ''),
                        side=side, # Use original side (BUY/SELL) not the closing action
                        price=price,
                        quantity=pos['quantity'],
                        pnl=profit_usd,
                        pnl_pct=profit_pct
                    )
                    pos['telegram_notified_sell'] = True
                except Exception as e:
                    logger.debug(f"Telegram bildirim hatası: {e}")

            self.balance_usd += return_to_balance
            del self.positions[symbol]

            # Stats
            self.stats['total_pnl_usd'] += profit_usd
            self.stats['total_trades'] += 1
            if profit_usd > 0:
                self.stats['winning_trades'] += 1
            else:
                self.stats['losing_trades'] += 1

            if profit_pct > self.stats['best_trade_pct']:
                self.stats['best_trade_pct'] = profit_pct
            if profit_pct < self.stats['worst_trade_pct']:
                self.stats['worst_trade_pct'] = profit_pct

            self.stats['sell_signals'] += 1

            # Adaptif motora islemi kaydet (parametreleri yeniden ayarlar)
            if self.adaptive:
                try:
                    pos_confidence = pos.get("decision", {}).get("confidence", 0.80) if isinstance(pos.get("decision"), dict) else 0.80
                    self.adaptive.record_trade(
                        symbol=symbol,
                        pnl_pct=profit_pct,
                        pnl_usd=profit_usd,
                        confidence=pos_confidence,
                        hold_hours=hold_hours,
                        current_balance=self.balance_usd,
                    )
                    # max_positions dinamik guncelle
                    self.max_positions = self.adaptive.max_positions
                except Exception as _ae:
                    logger.debug(f"[ADAPTIVE] record_trade hatasi: {_ae}")

            # Trigger AI Loss Analysis if PnL is negative
            loss_analysis = ""
            if profit_usd < 0:
                try:
                    # Enforce a final reason to avoid None/Empty analysis
                    final_reason = reason if reason else "No specific reason provided"
                    loss_analysis = self._analyze_loss_with_ai(symbol, pos, price, profit_usd, profit_pct, hold_hours, final_reason)
                except Exception as e:
                    logger.error(f"Loss analysis error: {e}")

                # Add cooldown to prevent revenge trading after a loss
                try:
                    if hasattr(self.ai_engine, 'engines') and 'local' in self.ai_engine.engines:
                        # Record win for profitable trades (performance memory)
                        pass  # handled below
                except Exception:
                    pass

            # Record win in performance memory (profitable trades)
            if profit_usd > 0:
                try:
                    if hasattr(self.ai_engine, 'engines') and 'local' in self.ai_engine.engines:
                        local_engine = self.ai_engine.engines['local']
                        if hasattr(local_engine, 'record_win'):
                            local_engine.record_win(symbol)
                            logger.debug(f"[PERF] Win recorded for {symbol}")
                except Exception as e:
                    logger.debug(f"record_win error: {e}")

            if profit_usd < 0:
                try:
                    if hasattr(self.ai_engine, 'engines') and 'local' in self.ai_engine.engines:
                        local_engine = self.ai_engine.engines['local']
                        if hasattr(local_engine, 'add_cooldown'):
                            # STOP LOSS = 4h cooldown, early cut/AI exit = 2h cooldown
                            if 'STOP LOSS' in reason.upper() or 'STOP_LOSS' in reason.upper():
                                local_engine.add_cooldown(symbol, hours=4.0)
                                logger.info(f"🛑 COOLDOWN 4h applied to {symbol} after STOP LOSS")
                            elif 'THESIS' in reason.upper() or 'EARLY CUT' in reason.upper():
                                local_engine.add_cooldown(symbol, hours=6.0)
                                logger.info(f"🛑 COOLDOWN 6h applied to {symbol} after thesis invalidation")
                            else:
                                local_engine.add_cooldown(symbol, hours=2.0)
                                logger.info(f"🛑 COOLDOWN 2h applied to {symbol} after loss exit")
                except Exception as e:
                    logger.error(f"Cooldown apply error for {symbol}: {e}")

            # ── LEARN from this trade (AI self-improvement) ──────
            try:
                if hasattr(self.ai_engine, 'engines') and 'local' in self.ai_engine.engines:
                    local_engine = self.ai_engine.engines['local']
                    if hasattr(local_engine, 'record_trade_result'):
                        local_engine.record_trade_result(
                            symbol      = symbol,
                            side        = pos.get('side', 'BUY'),
                            entry_price = pos['entry_price'],
                            exit_price  = price,
                            pnl_pct     = profit_pct,
                            hold_hours  = hold_hours,
                            exit_reason = reason,
                            entry_decision = pos.get('decision', {}),
                        )
                        logger.debug(f"[LEARN] Trade result recorded for {symbol}")
            except Exception as e:
                logger.debug(f"record_trade_result error: {e}")

            # Save trade
            trade_record = {
                'symbol': symbol,
                'action': 'SELL',
                'entry_price': pos['entry_price'],
                'exit_price': price,
                'quantity': pos['quantity'],
                'profit_usd': profit_usd,
                'profit_pct': profit_pct,
                'hold_hours': hold_hours,
                'exit_reason': reason,
                'timestamp': datetime.now().isoformat(),  # JSON serializable
                'leverage': pos.get('leverage', 1),
                'reasoning': pos.get('decision', {}).get('reasoning', 'N/A'),
                'confidence': pos.get('decision', {}).get('confidence', 0),
                'loss_analysis': loss_analysis,
                'ai_model': pos.get('decision', {}).get('ai_engine', 'unknown')
            }
            self.completed_trades.append(trade_record)

            # VERİTABANINI GÜNCELLE (KAPALI POZİSYON)
            try:
                from db_utils import get_db_connection
                conn = get_db_connection()
                cursor = conn.cursor()

                # 'trades' tablosundaki 'open' olan kaydı güncelle
                cursor.execute("""
                    UPDATE trades 
                    SET status = 'closed',
                        exit_price = ?,
                        pnl = ?,
                        pnl_percent = ?,
                        exit_reason = ?,
                        loss_analysis = ?,
                        closed_at = ?
                    WHERE symbol = ? AND LOWER(status) = 'open'
                """, (
                    price, profit_usd, profit_pct, reason, loss_analysis,
                    datetime.now().isoformat(), symbol
                ))

                conn.commit()
                conn.close()
                logger.debug(f"✅ Trade {symbol} updated in DB as CLOSED")
            except Exception as e:
                logger.error(f"Trade DB update error: {e}")

            logger.info("="*100)
            logger.info(f"[SATIŞ] {symbol}")
            logger.info(f"  Giriş: ${pos['entry_price']:,.4f} | Çıkış: ${price:,.4f}")
            logger.info(f"  Kar/Zarar: ${profit_usd:,.2f} ({profit_pct:+.2f}%)")
            logger.info(f"  Tutma Süresi: {hold_hours:.1f} saat")
            logger.info(f"  Sebep: {reason}")
            logger.info(f"  Yeni Bakiye: ${self.balance_usd:,.2f}")
            logger.info("="*100)

            # Update dashboard immediately after trade
            if self.dashboard_callback:
                try:
                    dashboard_data = self.get_dashboard_data()
                    self.dashboard_callback(dashboard_data)
                except Exception as e:
                    logger.debug(f"Dashboard update error: {e}")

            return True

        except Exception as e:
            logger.error(f"SELL hatası {symbol}: {e}")
            return False

    async def check_stop_loss_take_profit(self):
        """Check stop-loss, take-profit, and LIQUIDATION for open positions"""
        for symbol, pos in list(self.positions.items()):
            try:
                ticker = safe_api_call(self.exchange.fetch_ticker, symbol)
                price = ticker['last']
                side = pos.get('side', 'BUY')
                liq_price = pos.get('liquidation_price', 0)

                # LIQUIDATION CHECK (highest priority)
                if liq_price > 0:
                    if side == 'BUY' and price <= liq_price:
                        logger.warning(f"💥 LIQUIDATION {symbol} @ ${price:,.4f} (liq: ${liq_price:,.4f})")
                        await self.execute_sell(symbol, f"💥 LIQUIDATED @ ${price:,.4f}")
                        continue
                    elif side == 'SELL' and price >= liq_price:
                        logger.warning(f"💥 LIQUIDATION {symbol} @ ${price:,.4f} (liq: ${liq_price:,.4f})")
                        await self.execute_sell(symbol, f"💥 LIQUIDATED @ ${price:,.4f}")
                        continue

                # TRAILING STOP & DYNAMIC PROFIT TAKING
                
                entry_price = pos['entry_price']
                current_sl = pos.get('stop_loss', 0)
                
                # 1. Track Peak Price (En yüksek görülen fiyat)
                if 'peak_price' not in pos:
                    pos['peak_price'] = entry_price
                
                if side == 'BUY':
                    pos['peak_price'] = max(pos['peak_price'], price)
                    peak_profit_pct = ((pos['peak_price'] - entry_price) / entry_price) * 100
                    current_profit_pct = ((price - entry_price) / entry_price) * 100
                    drop_from_peak_pct = peak_profit_pct - current_profit_pct
                    
                    # 2. DYNAMIC CLOSE (Kar koruma - Zirveden dönüş)
                    # Eğer iyi kar varsa ve zirveden döndüyse kapat
                    should_close_dynamic = False
                    dynamic_reason = ""
                    
                    if peak_profit_pct > 15 and drop_from_peak_pct > 4:
                        should_close_dynamic = True
                        dynamic_reason = f"DYNAMIC TP: Peak +{peak_profit_pct:.1f}% -> Dropped {drop_from_peak_pct:.1f}%"
                    elif peak_profit_pct > 8 and drop_from_peak_pct > 2.5:
                        should_close_dynamic = True
                        dynamic_reason = f"DYNAMIC TP: Peak +{peak_profit_pct:.1f}% -> Dropped {drop_from_peak_pct:.1f}%"
                    elif peak_profit_pct > 4 and drop_from_peak_pct > 1.5:
                         # Ufak karları da koru (User request: 24 -> 10 olmasın)
                        should_close_dynamic = True
                        dynamic_reason = f"DYNAMIC TP: Peak +{peak_profit_pct:.1f}% -> Dropped {drop_from_peak_pct:.1f}%"

                    if should_close_dynamic:
                        await self.execute_sell(symbol, dynamic_reason)
                        continue

                    # 3. HARD TRAILING STOP (Stop Loss'u yukarı çekme)
                    target_sl = current_sl
                    
                    if current_profit_pct > 20:
                        # %20 kardaysak, stop %15'e gelsin
                        target_sl = max(target_sl, entry_price * 1.15)
                    elif current_profit_pct > 10:
                        # %10 kardaysak, stop %7'ye gelsin
                        target_sl = max(target_sl, entry_price * 1.07)
                    elif current_profit_pct > 5:
                        # %5 kardaysak, stop %3'e gelsin
                        target_sl = max(target_sl, entry_price * 1.03)
                    elif current_profit_pct > 2:
                        # %2 kardaysak, stop başabaş+komisyon (1.005)
                        target_sl = max(target_sl, entry_price * 1.005)
                        
                    if target_sl > current_sl:
                        pos['stop_loss'] = target_sl
                        logger.info(f"🔄 TRAILING STOP {symbol}: ${current_sl:.4f} -> ${target_sl:.4f} (Profit: {current_profit_pct:.1f}%)")

                elif side == 'SELL': # SHORT
                    pos['peak_price'] = min(pos['peak_price'], price)
                    # Short karı: (Giriş - Güncel) / Giriş
                    peak_profit_pct = ((entry_price - pos['peak_price']) / entry_price) * 100
                    current_profit_pct = ((entry_price - price) / entry_price) * 100
                    drop_from_peak_pct = peak_profit_pct - current_profit_pct # Pozitif değer (kar azalması)

                    # Dynamic Close Short
                    should_close_dynamic = False
                    dynamic_reason = ""
                    
                    if peak_profit_pct > 15 and drop_from_peak_pct > 4:
                         should_close_dynamic = True
                         dynamic_reason = f"DYNAMIC TP (SHORT): Peak +{peak_profit_pct:.1f}% -> Dropped {drop_from_peak_pct:.1f}%"
                    elif peak_profit_pct > 8 and drop_from_peak_pct > 2.5:
                         should_close_dynamic = True
                         dynamic_reason = f"DYNAMIC TP (SHORT): Peak +{peak_profit_pct:.1f}% -> Dropped {drop_from_peak_pct:.1f}%"
                    elif peak_profit_pct > 4 and drop_from_peak_pct > 1.5:
                         should_close_dynamic = True
                         dynamic_reason = f"DYNAMIC TP (SHORT): Peak +{peak_profit_pct:.1f}% -> Dropped {drop_from_peak_pct:.1f}%"
                    
                    if should_close_dynamic:
                        await self.execute_sell(symbol, dynamic_reason)
                        continue

                    # Hard Trailing Short (SL Price decreases as we profit)
                    # entry: 100. profit 10% (price 90). SL target: entry * 0.93 (93)
                    target_sl = current_sl
                    
                    if current_profit_pct > 20:
                        target_sl = min(target_sl, entry_price * 0.85)
                    elif current_profit_pct > 10:
                        target_sl = min(target_sl, entry_price * 0.93)
                    elif current_profit_pct > 5:
                        target_sl = min(target_sl, entry_price * 0.97)
                    elif current_profit_pct > 2:
                        target_sl = min(target_sl, entry_price * 0.995)
                    
                    # For Short, we update if target_sl < current_sl (and target > price obviously)
                    # Initial SL is usually 103 (entry * 1.03). Target becomes 99.5. 99.5 < 103. Update.
                    if target_sl < current_sl:
                        pos['stop_loss'] = target_sl
                        logger.info(f"🔄 TRAILING STOP (SHORT) {symbol}: ${current_sl:.4f} -> ${target_sl:.4f} (Profit: {current_profit_pct:.1f}%)")

                # STOP LOSS / TAKE PROFIT
                if side == 'BUY':
                    if price <= pos['stop_loss']:
                        await self.execute_sell(symbol, f"STOP LOSS @ ${price:,.4f}")
                    elif price >= pos['take_profit']:
                        await self.execute_sell(symbol, f"TAKE PROFIT @ ${price:,.4f}")
                else: # SHORT
                    if price >= pos['stop_loss']:
                        await self.execute_sell(symbol, f"STOP LOSS @ ${price:,.4f}")
                    elif price <= pos['take_profit']:
                        await self.execute_sell(symbol, f"TAKE PROFIT @ ${price:,.4f}")

            except Exception as e:
                logger.error(f"SL/TP check error {symbol}: {e}")

    async def check_ai_sell_signals(self):
        """Check AI sell signals for existing positions"""
        
        # THROTTLE: Run only every 15 mins for AI check
        if self.last_ai_check_time and (datetime.now() - self.last_ai_check_time).total_seconds() < 900:
             return
        self.last_ai_check_time = datetime.now()
        
        logger.info("🔍 [15m CHECK] Açık pozisyonlar yapay zeka ile tekrar değerlendiriliyor...")
        for symbol, pos in list(self.positions.items()):
            try:
                ohlcv = safe_api_call(self.exchange.fetch_ohlcv, symbol, timeframe='1h', limit=100)
                if not ohlcv or len(ohlcv) < 50:
                    continue

                closes = [c[4] for c in ohlcv]
                current_price = closes[-1]

                # Indicators
                # Indicators
                indicators = self._calculate_indicators(ohlcv)
                if not indicators: continue
                
                rsi = indicators['rsi']
                sma_20 = indicators['sma_20']
                sma_50 = indicators['sma_50']
                price_change_24h = indicators['price_change_24h_pct']

                entry_time = pos['entry_time']
                if isinstance(entry_time, str):
                    try: entry_time = datetime.fromisoformat(entry_time)
                    except: entry_time = datetime.now()
                
                hold_hours = (datetime.now() - entry_time).total_seconds() / 3600

                # Ask AI - pass ALL new indicators including ATR, volume, advanced strategies
                highs = [c[2] for c in ohlcv]
                lows = [c[3] for c in ohlcv]
                volumes = [c[5] for c in ohlcv]

                # Advanced strategy signals for exit evaluation
                fib_analysis = {}
                smc_analysis = {}
                volume_profile = {}
                if hasattr(self, 'advanced_strategies') and self.advanced_strategies:
                    try:
                        ohlcv_fmt = [{'open': c[1], 'high': c[2], 'low': c[3], 'close': c[4], 'volume': c[5]} for c in ohlcv]
                        fib_analysis = self.advanced_strategies.fibonacci_retracement(highs, lows, current_price)
                        smc_analysis = self.advanced_strategies.smart_money_concepts(highs, lows, closes, volumes, current_price)
                        volume_profile = self.advanced_strategies.volume_profile_analysis(ohlcv_fmt, current_price)
                    except Exception as e:
                        logger.debug(f"Advanced strategy signals error in sell check: {e}")

                sell_decision = self.ai_engine.evaluate_sell_signal(
                    symbol=symbol,
                    entry_price=pos['entry_price'],
                    current_price=current_price,
                    indicators={
                        'rsi': rsi,
                        'sma_20': sma_20,
                        'sma_50': sma_50,
                        'price_change_24h_pct': price_change_24h,
                        'macd_line': indicators['macd_line'],
                        'macd_hist': indicators['macd_hist'],
                        'bb_upper': indicators['bb_upper'],
                        'bb_lower': indicators['bb_lower'],
                        'stoch_k': indicators['stoch_k'],
                        # New indicators for human-like exit logic
                        'atr_pct': indicators.get('atr_pct', 0),
                        'volume_spike': indicators.get('volume_spike', 1.0),
                        'ema_200': indicators.get('ema_200'),
                        'sma_200': indicators.get('sma_200'),
                        'fibonacci': fib_analysis,
                        'smc': smc_analysis,
                        'volume_profile': volume_profile,
                    },
                    hold_hours=hold_hours,
                    side=pos.get('side', 'BUY')
                )

                # AGGRESSIVE LEARNING MODE: Lower threshold for more trades
                if sell_decision and sell_decision['action'] == 'SELL':
                    # Add to dashboard decisions
                    sell_decision['timestamp'] = datetime.now().strftime('%H:%M:%S')
                    self.ai_decisions.append(sell_decision)
                    if len(self.ai_decisions) > 20:
                        self.ai_decisions = self.ai_decisions[-20:]

                    if sell_decision['confidence'] > 0.80: # Daha muhafazakar çıkış
                         await self.execute_sell(symbol, f"AI: {sell_decision['reasoning']}")

            except Exception as e:
                logger.error(f"AI sell check error {symbol}: {e}")

    async def scan_cycle(self):
        """Single scan cycle"""
        self.stats['cycles_completed'] += 1
        # Adaptif motorun sermaye bilgisini guncelle
        if self.adaptive:
            self.adaptive.update_capital(self.balance_usd)
            self.max_positions = self.adaptive.max_positions  # Dinamik max pozisyon


        logger.info("="*100)
        logger.info(f" TARAMA #{self.stats['cycles_completed']} - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ".center(100, "="))
        logger.info("="*100)

        safe_mode = {'is_safe': True}
        if self.economic_calendar:
            safe_status = self.economic_calendar.check_safe_mode()
            if not safe_status['is_safe']:
                logger.warning(f"🚨 SAFE MODE AKTİF: {safe_status['reason']}. Yeni işlem açılmayacak, mevcutlar izleniyor.")
                safe_mode = {'is_safe': False, 'reason': safe_status['reason']}
                logger.warning("   ⚠️ YENİ İŞLEM TARAMASI DEVRE DIŞI (Sadece Mevcut Pozisyonlar Yönetiliyor)")

        # --- SMART EXIT MONITORING ---
        # Her döngüde açık pozisyonları kontrol et (AI ile yeniden değerlendir)
        if self.positions:
            logger.info(f"👀 Smart Exit: {len(self.positions)} açık pozisyon kontrol ediliyor...")
            for symbol, pos in list(self.positions.items()):
                try:
                    # 5 dakikada bir kontrol et (çok sık API harcamamak için)
                    last_check = pos.get('last_smart_check')
                    if last_check and (datetime.now() - last_check).total_seconds() < 300:
                        continue
                    
                    # Güncel veriyi çek
                    ticker = safe_api_call(self.exchange.fetch_ticker, symbol)
                    current_price = ticker['last']
                    
                    # Teknik veriyi tazele (1h)
                    ohlcv_1h = safe_api_call(self.exchange.fetch_ohlcv, symbol, '1h', limit=100)
                    indicators = self._calculate_indicators(ohlcv_1h) if ohlcv_1h else {}
                    
                    # Süre hesapla
                    hold_hours = (datetime.now() - pos['entry_time']).total_seconds() / 3600
                    
                    # AI'ya sor (evaluate_sell_signal method of HybridAIEngine)
                    decision = self.ai_engine.evaluate_sell_signal(
                        symbol=symbol,
                        entry_price=pos['entry_price'],
                        current_price=current_price,
                        indicators=indicators,
                        hold_hours=hold_hours,
                        side=pos.get('side', 'BUY')
                    )
                    
                    pos['last_smart_check'] = datetime.now()

                    # --- TRAILING PROFIT TARGET (Activation: 25 USD, Trail: 15%) ---
                    entry_price = pos['entry_price']
                    size_usd = pos['size_usd']
                    side = pos.get('side', 'BUY')
                    
                    price_diff_pct = (current_price - entry_price) / entry_price
                    if side == 'SELL':
                        price_diff_pct = -price_diff_pct
                    
                    current_pnl_usd = size_usd * (price_diff_pct * pos.get('leverage', self.leverage))
                    
                    # Trailing Mode Activation
                    if current_pnl_usd >= 25.0:
                        if not pos.get('trailing_active'):
                            pos['trailing_active'] = True
                            pos['max_pnl_seen'] = current_pnl_usd
                            pos['pnl_stop_level'] = 25.0 # Lock at least 25$
                            logger.info(f"🛡️ TRAILING AKTIF: {symbol} 25 USD karı kilitledi, izliyor...")
                        
                        # Update peak and pull up stop level
                        if current_pnl_usd > pos.get('max_pnl_seen', 0):
                            pos['max_pnl_seen'] = current_pnl_usd
                            # Trail at 15% distance, but never below the initial 25$ lock
                            potential_stop = current_pnl_usd * 0.85
                            pos['pnl_stop_level'] = max(25.0, potential_stop)
                            logger.debug(f"📈 Trailing Stop Yükseldi: {symbol} -> {pos['pnl_stop_level']:.2f} USD")

                    # Check for exit (Trailing Stop Hit)
                    if pos.get('trailing_active'):
                        if current_pnl_usd < pos['pnl_stop_level']:
                            reason = f"🎯 Trailing Stop Tetiklendi: +{current_pnl_usd:.2f} USD (Max: {pos.get('max_pnl_seen'):.2f})"
                            logger.info(f"🚨 TRAILING EXIT: {symbol} - {reason}")
                            await self.close_position(symbol, reason)
                            continue
                    # ---------------------------------------------------------------

                    # 2. AI SMART EXIT
                    if decision and decision.get('action') == 'CLOSE' and decision.get('confidence', 0) > 0.7:
                        reason = f"Smart Exit: {decision.get('reason', 'AI kararı')}"
                        logger.info(f"🚨 SMART EXIT TETİKLENDİ: {symbol} - {reason}")
                        await self.close_position(symbol, reason)
                    
                except Exception as e:
                    logger.error(f"Smart monitoring error for {symbol}: {e}")
        # -----------------------------

        # Check existing positions (ALWAYS DO THIS)
        await self.check_stop_loss_take_profit()
        await self.check_ai_sell_signals()
        
        # Save state AFTER monitoring (Ensure dashboard sees updated PnLs and Trailing Stops)
        self.save_autonomous_stats()

        # If Safe Mode is active, skip new opportunities
        if not safe_mode['is_safe']:
            return

        # Analyze new opportunities
        # SMART SCAN LOGIC
        # 1. WATCH LIST (Always prioritized)
        watch_list = list(self.monitoring_state.get('watch', {}).keys())
        
        # 2. NORMAL LIST (Filtered by IGNORE)
        normal_list = []
        now = datetime.now()
        
        for coin in self.coins_to_monitor:
            # Skip if in watch list (already covered)
            if coin in watch_list:
                continue
                
            # Check IGNORE status
            if coin in self.monitoring_state.get('ignore', {}):
                try:
                    ignore_data = self.monitoring_state['ignore'][coin]
                    ignore_time = datetime.fromisoformat(ignore_data['timestamp'])
                    if (now - ignore_time).total_seconds() < 3600: # 1 hour
                        # Still ignoring
                        continue
                    else:
                        # Expired ignore
                        del self.monitoring_state['ignore'][coin]
                except:
                    del self.monitoring_state['ignore'][coin]
            
            normal_list.append(coin)
            
        # Combine: Watch List + Top Normal Coins
        # Watch coins önce, sonra normal liste (toplam 100 coin)
        high_priority = watch_list + normal_list[:max(0, 100 - len(watch_list))]

        BATCH_SIZE = 20  # 20 coin eş zamanlı analiz
        semaphore  = asyncio.Semaphore(BATCH_SIZE)

        logger.info(f"\n{'='*60}")
        logger.info(f"  {len(high_priority)} coin taranacak ({BATCH_SIZE}'li paralel batch)")
        logger.info(f"  WATCH listesi: {len(watch_list)} coin öncelikli")
        logger.info(f"{'='*60}")

        async def analyze_with_semaphore(symbol: str):
            """Semaphore ile korunan eş zamanlı analiz"""
            async with semaphore:
                try:
                    result = await self.analyze_coin(symbol)
                    self.stats['coins_analyzed'] += 1
                    return symbol, result
                except Exception as e:
                    logger.debug(f"Analiz hatası {symbol}: {e}")
                    return symbol, None

        # Batch'ler halinde tara
        for batch_start in range(0, len(high_priority), BATCH_SIZE):
            batch = high_priority[batch_start:batch_start + BATCH_SIZE]
            batch_num = batch_start // BATCH_SIZE + 1
            total_batches = (len(high_priority) + BATCH_SIZE - 1) // BATCH_SIZE

            logger.info(f"\n  Batch {batch_num}/{total_batches}: {', '.join(s.split('/')[0] for s in batch)}")

            # 20 coin'i paralel analiz et
            tasks   = [analyze_with_semaphore(sym) for sym in batch]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            # Sonuçları işle
            trade_candidates = []
            for item in results:
                if isinstance(item, Exception):
                    continue
                symbol, decision = item
                if not decision:
                    continue

                monitoring = decision.get('monitoring', 'NORMAL')
                action     = decision.get('action', 'HOLD')

                # WATCH listesini güncelle
                if monitoring == 'WATCH':
                    self.monitoring_state.setdefault('watch', {})[symbol] = {
                        'symbol':       symbol,
                        'confidence':   decision.get('confidence', 0),
                        'reasoning':    decision.get('reasoning', ''),
                        'current_price': decision.get('current_price', 0),
                        'dominant':     decision.get('dominant', 'MIXED'),
                        'signal_counts': decision.get('signal_counts', {}),
                        'mtf':          decision.get('mtf', {}),
                        'timestamp':    datetime.now().isoformat(),
                    }
                    if 'ignore' in self.monitoring_state and symbol in self.monitoring_state['ignore']:
                        del self.monitoring_state['ignore'][symbol]

                elif monitoring == 'IGNORE':
                    self.monitoring_state.setdefault('ignore', {})[symbol] = {
                        'symbol':    symbol,
                        'timestamp': datetime.now().isoformat(),
                    }
                    if 'watch' in self.monitoring_state and symbol in self.monitoring_state['watch']:
                        del self.monitoring_state['watch'][symbol]

                # İşlem adaylarını topla
                if action in ('BUY', 'SELL') and decision.get('confidence', 0) >= self.min_confidence:
                    trade_candidates.append((symbol, decision))

            # İşlem adaylarını güven sırasıyla işle
            trade_candidates.sort(key=lambda x: x[1].get('confidence', 0), reverse=True)
            for symbol, decision in trade_candidates:
                if self.last_trade_time:
                    elapsed = (datetime.now() - self.last_trade_time).total_seconds()
                    if elapsed < 15:
                        await asyncio.sleep(15 - elapsed)
                await self.execute_order(decision)
                self.last_trade_time = datetime.now()

            # Batch sonunda state kaydet, dashboard güncelle
            self.save_monitoring_state()
            try:
                self.save_autonomous_stats()
                if self.dashboard_callback:
                    self.dashboard_callback(self.get_dashboard_data())
            except Exception as e:
                logger.debug(f"State saving error: {e}")

            # Batch arası kısa mola (API rate limit)
            if batch_start + BATCH_SIZE < len(high_priority):
                await asyncio.sleep(2)

        await self.print_status()

        # Dashboard güncelleme - Her döngü sonunda pozisyonları güncelle
        if self.dashboard_callback:
            try:
                dashboard_data = self.get_dashboard_data()
                self.dashboard_callback(dashboard_data)
                logger.debug(f"Dashboard position update sent - {len(self.positions)} positions")
            except Exception as e:
                logger.debug(f"Dashboard update error: {e}")

    def get_dashboard_data(self) -> dict:
        """Get data for dashboard display"""
        # Calculate current portfolio value
        total_value = self.balance_usd
        open_positions = []

        for symbol, pos in self.positions.items():
            try:
                ticker = safe_api_call(self.exchange.fetch_ticker, symbol)
                current_price = ticker['last']

                side = pos.get('side', 'BUY')
                # Fiyat değişimi yüzdesi
                price_change_pct = ((current_price - pos['entry_price']) / pos['entry_price']) * 100
                if side == 'SELL':
                    price_change_pct = -price_change_pct # Short'ta ters çalışır

                # Pozisyon bazlı leverage ile kar/zarar çarpılır
                pos_leverage = pos.get('leverage', self.leverage)
                pnl_pct = price_change_pct * pos_leverage
                # USD kar/zarar - gerçek sermayeye göre
                pnl_usd = pos['size_usd'] * (pnl_pct / 100)

                # PORTFÖY DEĞERİ = Gerçek sermaye + Kar/Zarar
                position_current_value = pos['size_usd'] + pnl_usd
                total_value += position_current_value

                hold_time = datetime.now() - pos['entry_time']

                # Liquidation price
                if side == 'BUY':
                    liq_price = pos['entry_price'] * (1 - (1 / (pos_leverage)) + 0.005)
                else: # SELL / SHORT
                    liq_price = pos['entry_price'] * (1 + (1 / (pos_leverage)) - 0.005)

                open_positions.append({
                    'symbol': symbol.replace('/USDT', ''),
                    'entry_price': pos['entry_price'],
                    'current_price': current_price,
                    'quantity': pos['quantity'],
                    'pnl_usd': pnl_usd,
                    'pnl_pct': pnl_pct,
                    'hold_time': f"{hold_time.seconds // 3600}h {(hold_time.seconds % 3600) // 60}m",
                    'stop_loss': pos.get('stop_loss', 0),
                    'take_profit': pos.get('take_profit', 0),
                    'leverage': pos_leverage,
                    'position_size_usd': pos.get('size_usd', 0),
                    'side': side,
                    'type': side,
                    'liquidation_price': liq_price,
                    'smart_monitoring': True, # AI Akıllı İzleme Aktif
                    'last_check': pos.get('last_smart_check').strftime('%H:%M') if pos.get('last_smart_check') else "Bekliyor",
                    'trailing_active': pos.get('trailing_active', False),
                    'trailing_stop_pnl': pos.get('pnl_stop_level', 0)
                })
            except:
                pass

        # Calculate performance
        win_rate = (self.stats['winning_trades'] / self.stats['total_trades'] * 100) if self.stats['total_trades'] > 0 else 0

        # Format recent trades for dashboard
        recent_trades = []
        history_pool = []

        # 1. Closed trades (kapatılmış işlemler)
        # Filter: exit_price must exist AND exit_reason should not contain "Opened"
        closed_trades = [
            t for t in self.completed_trades
            if t.get('exit_price') is not None
            and t.get('exit_price', 0) > 0  # Must have valid exit price
            and 'Opened' not in str(t.get('exit_reason', ''))  # Exclude "SELL Opened", "BUY Opened"
        ]
        if closed_trades:
            history_pool.extend(closed_trades[-50:])  # Son 50 closed trade

        # 2. Open positions (açık pozisyonlar) - REAL-TIME PNL ile
        for symbol, pos in list(self.positions.items()):
            entry_time = pos.get('entry_time', datetime.now())
            if isinstance(entry_time, str):
                try: entry_time = datetime.fromisoformat(entry_time)
                except: entry_time = datetime.now()

            # Real-time PNL hesaplama (açık pozisyonlar için)
            try:
                ticker = safe_api_call(self.exchange.fetch_ticker, symbol)
                current_price = ticker['last']
                side = pos.get('side', 'BUY')
                leverage = pos.get('leverage', 1)
                size_usd = pos.get('size_usd', 0)

                # Dashboard ile aynı mantık
                price_change_pct = ((current_price - pos['entry_price']) / pos['entry_price']) * 100
                if side == 'SELL':
                    price_change_pct = -price_change_pct

                pnl_pct = price_change_pct * leverage
                pnl_usd = size_usd * (pnl_pct / 100)
            except:
                current_price = pos.get('entry_price', 0)
                pnl_usd = 0
                pnl_pct = 0

            history_pool.append({
                'symbol': symbol,
                'action': pos.get('side', 'BUY'),
                'entry_price': pos.get('entry_price', 0),
                'exit_price': current_price,  # Current price for open positions
                'quantity': pos.get('quantity', 0),
                'profit_usd': pnl_usd,  # Real-time PNL
                'profit_pct': pnl_pct,  # Real-time PNL %
                'hold_hours': (datetime.now() - entry_time).total_seconds() / 3600,
                'exit_reason': 'OPEN',
                'timestamp': pos.get('entry_time', datetime.now().isoformat()),
                'leverage': pos.get('leverage', 1),
                'reasoning': pos.get('decision', {}).get('reasoning', 'N/A'),
                'confidence': pos.get('decision', {}).get('confidence', 0)
            })
        
        for trade in history_pool:
            # Handle both datetime objects and ISO format strings
            if isinstance(trade['timestamp'], datetime):
                ts = trade['timestamp'].strftime('%H:%M:%S')
            elif isinstance(trade['timestamp'], str):
                # Parse ISO format and extract time
                try:
                    ts = datetime.fromisoformat(trade['timestamp']).strftime('%H:%M:%S')
                except:
                    ts = trade['timestamp'][:8] if len(trade['timestamp']) >= 8 else trade['timestamp']
            else:
                ts = str(trade['timestamp'])

            profit_usd_val = trade.get('profit_usd', 0)
            profit_pct_val = trade.get('profit_pct', 0)

            recent_trades.append({
                'symbol': trade['symbol'].replace('/USDT', ''),
                'action': trade['action'],
                'profit_pct': profit_pct_val,
                'profit_usd': profit_usd_val,
                'profit': profit_usd_val,  # Alias for JS
                'timestamp': trade['timestamp'], # Keep original ISO
                'entry_price': trade.get('entry_price', 0),
                'exit_price': trade.get('exit_price', 0),
                'leverage': trade.get('leverage', 1),
                'reasoning': trade.get('reasoning', 'N/A'),
                'confidence': trade.get('confidence', 0),
                'exit_reason': trade.get('exit_reason', 'N/A'),
                'loss_analysis': trade.get('loss_analysis', '')
            })

            # DEBUG: İlk 3 trade'i logla
            if len(recent_trades) <= 3:
                logger.info(f"[DEBUG] Trade #{len(recent_trades)}: {trade['symbol']} - profit_usd={profit_usd_val:.2f}, profit_pct={profit_pct_val:.2f}%, exit_reason={trade.get('exit_reason', 'N/A')}")

        # Market Sentiment (Fear & Greed + BTC Dominance)
        market_sentiment_data = self.market_sentiment.get_market_overview()

        # Whale Activity (Balina Hareketleri)
        whale_data = self.whale_tracker.analyze_whale_activity()

        return {
            'balance_usd': self.balance_usd,
            'initial_capital': self.initial_capital,
            'portfolio_value': total_value,
            'open_positions': open_positions,
            'recent_trades': recent_trades,
            'ai_decisions': self.ai_decisions[-10:],
            'coins_analyzed': self.stats['coins_analyzed'],
            'active_ai_engine': self.ai_engine.active_engine if hasattr(self.ai_engine, 'active_engine') else 'local',
            'performance': {
                'total_trades': self.stats['total_trades'],
                'winning_trades': self.stats['winning_trades'],
                'losing_trades': self.stats['losing_trades'],
                'win_rate': win_rate,
                'total_pnl_usd': self.stats['total_pnl_usd'],
                'best_trade': self.stats['best_trade_pct'],
                'worst_trade': self.stats['worst_trade_pct'],
            },
            'adaptive_status': self.adaptive.get_status() if self.adaptive else {},
            'market_overview': {
                'total_coins': len(self.coins_to_monitor),
                'coins_up': 0,
                'coins_down': 0,
                'avg_change_24h': 0.0
            },
            'market_sentiment': market_sentiment_data,  # Fear & Greed + BTC Dominance
            'monitoring_list': list(self.monitoring_state.get('watch', {}).values()), # For Dashboard Watchlist
            'top_performers': []
        }

    def save_autonomous_stats(self):
        """Save current state to autonomous_stats.json for the dashboard"""
        try:
            # ── STATE PROTECTION: If memory is empty but DB has open trades, re-sync ──
            # NOTE: load_state_from_db() is NOT called here to avoid double-deducting
            # locked_funds from balance. Instead we do a lightweight re-sync.
            if not self.positions:
                try:
                    from db_utils import get_db_connection
                    conn_sp = get_db_connection()
                    cursor_sp = conn_sp.cursor()
                    cursor_sp.execute(
                        "SELECT symbol, side, entry_price, quantity, leverage, stop_loss, take_profit, created_at, size_usd "
                        "FROM trades WHERE LOWER(status)='open'"
                    )
                    sp_rows = cursor_sp.fetchall()
                    conn_sp.close()
                    if sp_rows:
                        logger.warning(
                            f"🛡️ State Protection: Memory has 0 positions but DB has {len(sp_rows)}. "
                            "Re-loading positions (no balance deduction - positions already counted)."
                        )
                        for sp_row in sp_rows:
                            sym = sp_row[0]
                            if 'USDT' in sym and '/' not in sym:
                                sym = sym.replace('USDT', '/USDT')
                            if sym in self.positions:
                                continue
                            _ep  = float(sp_row[2] or 0)
                            _qty = float(sp_row[3] or 0)
                            _lev = float(sp_row[4] or 1)
                            _sz  = float(sp_row[8] or 0)
                            if _sz <= 0:
                                _sz = _ep * _qty / max(_lev, 1)
                            self.positions[sym] = {
                                'side': sp_row[1],
                                'entry_price': _ep,
                                'quantity': _qty,
                                'leverage': _lev,
                                'stop_loss': sp_row[5],
                                'take_profit': sp_row[6],
                                'entry_time': datetime.fromisoformat(sp_row[7]) if isinstance(sp_row[7], str) else sp_row[7],
                                'size_usd': _sz,
                                'decision': {'action': sp_row[1], 'confidence': 0.0, 'reasoning': 'Re-synced from DB'},
                            }
                        logger.info(f"🛡️ State Protection: Re-synced {len(self.positions)} positions.")
                except Exception as sync_e:
                    logger.error(f"State Protection error: {sync_e}")

            # Calculate Total Portfolio Value (Cash + Market Value of Positions)
            total_position_value = 0
            open_positions_data = []
            
            for symbol, pos in self.positions.items():
                current_price = pos['entry_price']
                try:
                    # Sync call might be slow, so we rely on what we have or fetch quickly
                    # Actually, we can just use the margin (size_usd) if we want to be conservative,
                    # BUT the user wants PnL to match Telegram. Telegram fetches live prices.
                    # We should try to fetch live price here.
                    ticker = self.exchange.fetch_ticker(symbol)
                    current_price = ticker['last']
                except:
                    pass
                
                # Calculate PnL
                entry_price = pos['entry_price']
                leverage = pos.get('leverage', 1)
                size_usd = pos['size_usd']
                side = pos.get('side', 'BUY')
                
                price_change_pct = ((current_price - entry_price) / entry_price) * 100
                if side == 'SELL':
                    price_change_pct = -price_change_pct
                    
                pnl_pct = price_change_pct * leverage
                pnl_usd = size_usd * (pnl_pct / 100)
                
                # Position Value = Margin + PnL
                pos_val = size_usd + pnl_usd
                total_position_value += pos_val
                
                # Update position data for JSON - ensure all values are JSON-serializable
                pos_data = {}
                for _k, _v in pos.items():
                    if isinstance(_v, datetime):
                        pos_data[_k] = _v.isoformat()
                    elif hasattr(_v, 'isoformat'):
                        pos_data[_k] = str(_v)
                    else:
                        pos_data[_k] = _v
                pos_data['symbol'] = symbol
                pos_data['current_price'] = current_price
                pos_data['pnl_usd'] = pnl_usd
                pos_data['pnl_pct'] = pnl_pct
                pos_data['entry_time'] = pos['entry_time'].isoformat() if isinstance(pos['entry_time'], datetime) else pos['entry_time']
                open_positions_data.append(pos_data)
            
            total_portfolio_value = self.balance_usd + total_position_value
            
            pnl = total_portfolio_value - self.initial_capital
            pnl_pct = (pnl / self.initial_capital) * 100
            runtime = datetime.now() - self.start_time
            hours = runtime.total_seconds() / 3600

            # Ensure all data in recent_trades and ai_decisions is JSON serializable
            serialized_recent_trades = []
            for trade in self.completed_trades[-50:]:
                t_copy = trade.copy()
                if 'timestamp' in t_copy and isinstance(t_copy['timestamp'], datetime):
                    t_copy['timestamp'] = t_copy['timestamp'].isoformat()
                serialized_recent_trades.append(t_copy)
                
            serialized_ai_decisions = []
            for decision in self.ai_decisions[-25:]:
                d_copy = decision.copy()
                if 'timestamp' in d_copy and isinstance(d_copy['timestamp'], datetime):
                    d_copy['timestamp'] = d_copy['timestamp'].isoformat()
                serialized_ai_decisions.append(d_copy)

            # Safe atomic write to prevent "Expecting value: line 1 column 1 (char 0)" errors
            Path('logs').mkdir(exist_ok=True)
            temp_path = 'logs/autonomous_stats.json.tmp'
            final_path = 'logs/autonomous_stats.json'
            
            # ── AI lessons summary ─────────────────────────────────
            ai_lessons = []
            try:
                if hasattr(self.ai_engine, 'engines') and 'local' in self.ai_engine.engines:
                    local_engine = self.ai_engine.engines['local']
                    if hasattr(local_engine, 'get_all_lessons_summary'):
                        ai_lessons = local_engine.get_all_lessons_summary()
            except Exception:
                pass

            # Pre-build ALL data BEFORE opening file to avoid truncation on lazy evaluation
            _save_data = {
                'timestamp': datetime.now().isoformat(),
                'runtime_hours': hours,
                'portfolio_value': total_portfolio_value,
                'balance_usd': self.balance_usd,
                'pnl_usd': pnl,
                'pnl_pct': pnl_pct,
                'initial_capital': self.initial_capital,
                'macro_data': self.market_sentiment.macro_analyzer.cached_data if self.market_sentiment and hasattr(self.market_sentiment, 'macro_analyzer') else {},
                'economic_calendar': self.economic_calendar.cached_events if self.economic_calendar else [],
                'safe_mode': self.economic_calendar.check_safe_mode() if self.economic_calendar else {'is_safe': True},
                'market_sentiment': self.market_sentiment.get_market_overview() if self.market_sentiment else {},
                'whale_activity': (lambda: self.whale_tracker.analyze_whale_activity() if hasattr(self, 'whale_tracker') and self.whale_tracker else {})(),
                'news': self.news_analyzer.latest_news[-20:] if hasattr(self, 'news_analyzer') and hasattr(self.news_analyzer, 'latest_news') else [],
                'stats': self.stats,
                'open_positions': open_positions_data,
                'recent_trades': serialized_recent_trades,
                'ai_decisions': serialized_ai_decisions,
                'ai_lessons': ai_lessons,
            }
            # Serialize to string first - catches any serialization errors before touching disk
            _json_str = json.dumps(_save_data, indent=2)
            with open(temp_path, 'w', encoding='utf-8') as f:
                f.write(_json_str)
                f.flush()
                import os as _os_flush
                _os_flush.fsync(f.fileno())
            
            # Windows-safe atomic write: use os.replace (atomic on Windows too)
            import time as _time
            max_retries = 5
            for _attempt in range(max_retries):
                try:
                    os.replace(temp_path, final_path)  # Atomic on both Linux and Windows
                    break
                except PermissionError as _rename_err:
                    # File is locked by dashboard reader - retry
                    if _attempt < max_retries - 1:
                        _time.sleep(0.3)
                    else:
                        # Last resort: shutil copy
                        try:
                            import shutil as _shutil
                            _shutil.copy2(temp_path, final_path)
                            os.remove(temp_path)
                        except Exception as _copy_err:
                            logger.warning(f'JSON save retry failed: {_copy_err}')
                except Exception as _rename_err:
                    if _attempt < max_retries - 1:
                        _time.sleep(0.2)
                    else:
                        logger.warning(f'JSON save failed: {_rename_err}')
        except Exception as e:
            logger.error(f"Error saving autonomous stats: {e}")

    async def print_status(self):
        """Print status"""
        total_value = self.balance_usd
        for symbol, pos in self.positions.items():
            try:
                ticker = safe_api_call(self.exchange.fetch_ticker, symbol)
                current_price = ticker.get('last', pos['entry_price'])

                # DOĞRU HESAPLAMA: Gerçek sermaye + Kar/Zarar (SHORT pozisyonlar için ters)
                side = pos.get('side', 'BUY')
                price_change_pct = ((current_price - pos['entry_price']) / pos['entry_price']) * 100
                
                # SHORT pozisyonlarda fiyat düşerse kar, yükselirse zarar
                if side == 'SELL':
                    price_change_pct = -price_change_pct
                
                pnl_pct = price_change_pct * (self.leverage if self.use_leverage else 1)
                pnl_usd = pos['size_usd'] * (pnl_pct / 100)
                position_current_value = pos['size_usd'] + pnl_usd
                total_value += position_current_value
            except:
                total_value += pos['size_usd']

        pnl = total_value - self.initial_capital
        pnl_pct = (pnl / self.initial_capital) * 100

        win_rate = (self.stats['winning_trades'] / self.stats['total_trades'] * 100) if self.stats['total_trades'] > 0 else 0

        runtime = datetime.now() - self.start_time
        hours = runtime.total_seconds() / 3600

        logger.info("="*100)
        logger.info(" DURUM RAPORU ".center(100, "="))
        logger.info("="*100)
        logger.info(f"  Çalışma Süresi: {hours:.1f} saat ({runtime.days} gün {runtime.seconds // 3600} saat)")
        logger.info(f"  Nakit: ${self.balance_usd:,.2f}")
        logger.info(f"  Açık Pozisyonlar: {len(self.positions)}/{self.max_positions}")
        logger.info(f"  Portföy Değeri: ${total_value:,.2f}")
        logger.info(f"  Kar/Zarar: ${pnl:,.2f} ({pnl_pct:+.2f}%)")
        logger.info(f"  Tamamlanan İşlem: {len(self.completed_trades)}")
        logger.info(f"  Kazanan/Kaybeden: {self.stats['winning_trades']}/{self.stats['losing_trades']}")
        logger.info(f"  Kazanma Oranı: %{win_rate:.1f}")
        logger.info(f"  En İyi İşlem: {self.stats['best_trade_pct']:+.2f}%")
        logger.info(f"  En Kötü İşlem: {self.stats['worst_trade_pct']:+.2f}%")
        logger.info(f"  Analiz Edilen Coin: {self.stats['coins_analyzed']}")
        logger.info(f"  Alış/Satış Sinyali: {self.stats['buy_signals']}/{self.stats['sell_signals']}")
        logger.info("="*100)

        # Save to JSON via helper
        self.save_autonomous_stats()

        # Update dashboard if callback provided
        if self.dashboard_callback:
            try:
                dashboard_data = self.get_dashboard_data()
                self.dashboard_callback(dashboard_data)
            except Exception as e:
                logger.error(f"Dashboard update error: {e}")

    async def telegram_listener(self):
        """Telegram üzerinden gelen komutları dinle"""
        if not self.telegram or not self.telegram.enabled:
            return

        logger.info("📡 Telegram komut dinleyici başlatıldı (Kanal Desteği Aktif)...")
        while True:
            try:
                messages = self.telegram.get_new_messages()
                for msg_data in messages:
                    # Yeni yapı: dictionary
                    text = msg_data.get('text', '').strip()
                    chat_id = msg_data.get('chat_id')
                    sender = msg_data.get('sender', 'Unknown')

                    # Bot mention temizle (örn. /pnl@Aitraderarin_bot -> /pnl)
                    if '@' in text:
                        text = text.split('@')[0]
                    
                    text = text.lower() # Küçük harfe çevir

                    logger.info(f"📩 Telegram Mesajı: '{text}' (Kimden: {sender}, ChatID: {chat_id})")

                    if text in ['pnl', '/pnl', 'durum', 'status', '/status']:
                        await self.send_detailed_pnl_report(chat_id)
                        
                    elif text in ['help', '/help', 'yardim', '/start']:
                         help_msg = (
                             "🆘 *Kullanılabilir Komutlar:*\n\n"
                             "• `/pnl` - Detaylı Portföy ve PnL Durumu\n"
                             "• `/status` - Sistem Durumu\n"
                             "• `/help` - Bu mesajı gösterir"
                         )
                         self.telegram.send_message(help_msg, chat_id)
                         
            except Exception as e:
                logger.debug(f"Telegram listener hatası: {e}")
            
            await asyncio.sleep(2)  # Daha sık kontrol et (2sn)

    async def send_detailed_pnl_report(self, chat_id):
        """Anlık fiyatlarla detaylı PnL raporu oluştur ve gönder"""
        try:
            # Toplam Equity = Nakit + Açık Pozisyonların Değeri
            total_equity = self.balance_usd  # Başlangıç: Nakit
            temp_pnl = 0
            open_positions_msg = ""

            # 1. Açık pozisyonların anlık değeri
            if self.positions:
                open_positions_msg += "\n📂 *AÇIK POZİSYONLAR:*\n"
                for symbol, pos in self.positions.items():
                    try:
                        ticker = safe_api_call(self.exchange.fetch_ticker, symbol)
                        current_price = ticker['last']
                        entry_price = pos['entry_price']
                        quantity = pos['quantity']
                        side = pos['side']
                        leverage = pos.get('leverage', 1)
                        size_usd = pos['size_usd']
                        
                        # PnL Hesabı (Dashboard ile aynı mantık)
                        # 1. Fiyat değişim yüzdesi
                        price_change_pct = ((current_price - entry_price) / entry_price) * 100
                        if side == 'SELL':  # SHORT pozisyonu
                            price_change_pct = -price_change_pct

                        # 2. Leverage ile çarpılmış PnL yüzdesi
                        pnl_pct = price_change_pct * leverage

                        # 3. USD cinsinden kar/zarar (gerçek sermayeye göre)
                        pnl = size_usd * (pnl_pct / 100)

                        # 4. Pozisyon mevcut değeri = Yatırılan sermaye + Kar/Zarar
                        position_current_value = size_usd + pnl

                        temp_pnl += pnl
                        total_equity += position_current_value
                        
                        icon = "🟢" if pnl >= 0 else "🔴"
                        open_positions_msg += f"{icon} *{symbol}* ({side} {leverage}x)\n"
                        open_positions_msg += f"   Giriş: ${entry_price:.4f} | Anlık: ${current_price:.4f}\n"
                        open_positions_msg += f"   PnL: ${pnl:.2f} (%{pnl_pct:.2f})\n"
                    except Exception as e:
                        logger.error(f"Fiyat çekme hatası {symbol}: {e}")
                        total_equity += pos['size_usd'] # Hata varsa maliyeti ekle
            else:
                open_positions_msg += "\n📂 *Açık pozisyon yok.*\n"

            # 2. Genel Durum
            total_pnl = total_equity - self.initial_capital
            total_pnl_pct = (total_pnl / self.initial_capital) * 100
            
            msg = f"📊 *DETAYLI PNL RAPORU* 📊\n\n"
            msg += f"💰 *Toplam Varlık:* ${total_equity:,.2f}\n"
            msg += f"💵 *Nakit:* ${self.balance_usd:,.2f}\n"
            msg += f"📈 *Toplam PnL:* ${total_pnl:,.2f} (%{total_pnl_pct:.2f})\n"
            msg += f"⏱️ *Süre:* {(datetime.now() - self.start_time).days} gün\n"
            
            if self.stats.get('total_trades', 0) > 0:
                win_rate = (self.stats.get('winning_trades', 0) / self.stats.get('total_trades', 1)) * 100
                msg += f"🏆 *Win Rate:* %{win_rate:.1f} ({self.stats.get('winning_trades',0)}/{self.stats.get('total_trades',0)})\n"
            
            msg += open_positions_msg
            msg += f"\n🤖 _AI Trading Bot v2_"
            
            self.telegram.send_message(msg, chat_id)
            return True
            
        except Exception as e:
            logger.error(f"PnL raporu oluşturma hatası: {e}")
            self.telegram.send_message(f"❌ PnL raporu hatası: {e}", chat_id)
            return False

    def _analyze_loss_with_ai(self, symbol, pos, exit_price, pnl_usd, pnl_pct, hold_hours, exit_reason):
        """Ask AI why this trade failed"""
        try:
            prompt = f"""
            ANALYSIS REQUIRED: Trade Loss on {symbol}
            
            TRADE DETAILS:
            - Action: {pos.get('side', 'BUY')}
            - Entry Price: ${pos['entry_price']}
            - Exit Price: ${exit_price}
            - PnL: ${pnl_usd:.2f} ({pnl_pct:.2f}%)
            - Duration: {hold_hours:.1f} hours
            - Exit Reason: {exit_reason}
            - Original Strategy: {pos.get('decision', {}).get('reasoning', 'Unknown')}
            
            TASK:
            Briefly analyze why this trade likely failed. Was it a fakeout, trend reversal, or bad timing? 
            Provide a 1-sentence "Lesson Learned" for future trades.
            """
            
            # Use 'generate' instead of 'generate_check' as generate_check is not defined in AIAssistant
            # Also using a specific system prompt for this analysis
            if not getattr(self, 'ai_assistant', None):
                return "AI Assistant not initialized for loss analysis."
                
            response = self.ai_assistant.generate(prompt, system_prompt="You are a strict trading risk manager analyzing losses. Be critical and concise.")
            return response.strip()
        except Exception as e:
            logger.error(f"AI loss analysis failed: {e}")
            return "Analysis failed."

    async def run(self):
        """Main run loop"""
        await self.initialize()

        # Telegram dinleyiciyi arka planda başlat
        if self.telegram and self.telegram.enabled:
            asyncio.create_task(self.telegram_listener())

        logger.info("\n" + "="*100)
        logger.info(" SİSTEM BAŞLATILIYOR ".center(100, "="))
        logger.info("="*100)
        logger.info("")

        try:
            while datetime.now() < self.end_time:
                await self.scan_cycle()

                if self.scan_interval >= 60:
                    logger.info(f"\nSonraki tarama {self.scan_interval // 60} dakika sonra...")
                else:
                    logger.info(f"\nSonraki tarama {self.scan_interval} saniye sonra... (SÜREKLI ÖĞRENME MODU)")
                logger.info("(Durdurmak için Ctrl+C)")
                logger.info("")

                await asyncio.sleep(self.scan_interval)

        except KeyboardInterrupt:
            logger.info("\n\nKullanıcı tarafından durduruldu\n")

        logger.info("\n" + "="*100)
        logger.info(" SİSTEM DURDURULDU ".center(100, "="))
        logger.info("="*100)
        await self.print_status()
        logger.info("\nTüm veriler logs/autonomous_stats.json'a kaydedildi")


async def main():
    system = FullAutonomousTradingSystem(
        initial_capital=300.0,
        max_positions=5,
        scan_interval_minutes=5,
        run_duration_days=30,
        min_confidence=0.80,
    )

    await system.run()


if __name__ == "__main__":
    print("\n" + "="*100)
    print(" TAM OTONOM TRADING SISTEMI ".center(100, "="))
    print(" Local AI - Paper Trading - No Real Money ".center(100))
    print("="*100 + "\n")

    asyncio.run(main())
