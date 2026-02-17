#!/usr/bin/env python3
"""
Binance Canlı Veri ve AI Otomatik Trading Motoru
Gerçek piyasa verileri ile paper trading
"""

import asyncio
import requests
import sqlite3
import logging
import xml.etree.ElementTree as ET
import os
import time
import os
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import ccxt  # Binance exchange için
import json
from db_utils import get_db_connection

try:
    from advanced_ai_engine import AdvancedAIStrategyEngine
except:
    AdvancedAIStrategyEngine = None

try:
    from telegram_notifier import TelegramNotifier
except:
    TelegramNotifier = None

try:
    from advanced_ai_engine import AdvancedAIStrategyEngine
except:
    AdvancedAIStrategyEngine = None

try:
    from whale_tracker import WhaleTracker
except:
    WhaleTracker = None

try:
    from ai_assistant import AIAssistant  # AI Assistant import edildi
except:
    AIAssistant = None

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("binance_live_trader")


class BinanceLiveTrader:
    """Binance Futures canlı veri ile AI destekli paper trading"""
    
    def __init__(self, db_path: str = "data/trading.db", initial_balance: float = 1000, leverage: int = 10):
        self.db_path = db_path
        self.base_url = "https://fapi.binance.com/fapi/v1"  # Futures API
        self.balance = initial_balance
        self.leverage = leverage
        self.positions = {}

        self.exchange = ccxt.binance({
            'apiKey': os.getenv('BINANCE_API_KEY'),
            'secret': os.getenv('BINANCE_SECRET'),
            'enableRateLimit': True,
            'options': {'defaultType': 'future'}
        })
        
        # AI ve Yardımcı Sistemler
        self.ai_engine = AdvancedAIStrategyEngine() if AdvancedAIStrategyEngine else None
        self.ai = AIAssistant() if AIAssistant else None # AI Assistant initialize edildi
        self.notifier = TelegramNotifier() if TelegramNotifier else None
        self.whale_tracker = WhaleTracker() if WhaleTracker else None
        self.setup_database()

    def _safe_request(self, url: str, params: Dict = None, timeout: int = 10) -> requests.Response:
        """Execute HTTP request with retry logic"""
        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = requests.get(url, params=params, timeout=timeout)
                response.raise_for_status()
                return response
            except requests.RequestException as e:
                if attempt == max_retries - 1:
                    logger.error(f"Request failed after {max_retries} attempts: {e}")
                    raise e
                wait_time = 2 * (attempt + 1)
                logger.warning(f"Network error: {e}. Retrying in {wait_time}s...")
                time.sleep(wait_time)
        return None
        
    def setup_database(self):
        """Veritabanı tablolarını oluştur"""
        conn = get_db_connection(self.db_path)
        cursor = conn.cursor()
        
        # Live prices tablosu
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS live_prices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                price REAL NOT NULL,
                volume_24h REAL,
                price_change_24h REAL,
                high_24h REAL,
                low_24h REAL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(symbol, timestamp)
            )
        """)
        
        # Active positions tablosu (Futures uyumlu)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS active_positions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                side TEXT NOT NULL,
                leverage INTEGER DEFAULT 10,
                entry_price REAL NOT NULL,
                quantity REAL NOT NULL,
                current_price REAL,
                unrealized_pnl REAL,
                stop_loss REAL,
                take_profit REAL,
                ai_confidence REAL,
                ai_reasoning TEXT,
                opened_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Account balance tablosu
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS account_balance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                balance REAL NOT NULL,
                equity REAL NOT NULL,
                margin_used REAL,
                free_margin REAL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conn.commit()
        conn.close()
        logger.info("✅ Veritabanı tabloları hazır")
    
    def get_binance_ticker(self, symbol: str) -> Dict:
        """Binance Futures'dan anlık fiyat al"""
        try:
            url = f"{self.base_url}/ticker/24hr"
            params = {'symbol': symbol}
            
            # Retry logic via _safe_request
            response = self._safe_request(url, params=params, timeout=10)
            if not response: return None
            
            data = response.json()
            
            return {
                'symbol': symbol,
                'price': float(data['lastPrice']),
                'volume_24h': float(data['quoteVolume']),
                'price_change_24h': float(data['priceChangePercent']),
                'high_24h': float(data['highPrice']),
                'low_24h': float(data['lowPrice'])
            }
            
        except Exception as e:
            logger.error(f"Binance veri hatası ({symbol}): {e}")
            return None
    
    def get_binance_klines(self, symbol: str, interval: str = '1h', limit: int = 100) -> List:
        """Binance Futures'dan kline (mum) verisi al"""
        try:
            url = f"{self.base_url}/klines"
            params = {
                'symbol': symbol,
                'interval': interval,
                'limit': limit
            }
            response = self._safe_request(url, params=params, timeout=10)
            if not response: return []
            return response.json()
        except Exception as e:
            logger.error(f"Kline hatası ({symbol}): {e}")
            return []

    def get_top_100_symbols(self) -> List[str]:
        """Top 100 USDT Futures çiftini al"""
        try:
            url = f"{self.base_url}/ticker/24hr"
            response = self._safe_request(url, timeout=10)
            if not response: return []
            
            tickers = response.json()
            
            # USDT çiftlerini filtrele
            usdt_pairs = [
                t for t in tickers 
                if t['symbol'].endswith('USDT')
            ]
            
            # Hacme göre sırala (En popüler/gerçek coinler - Quote Volume)
            usdt_pairs.sort(key=lambda x: float(x['quoteVolume']), reverse=True)
            
            top_100 = [t['symbol'] for t in usdt_pairs[:100]]
            logger.info(f"✅ {len(top_100)} Futures USDT çifti bulundu (Hacme göre sıralandı)")
            return top_100
            
        except Exception as e:
            logger.error(f"Sembol listesi hatası: {e}")
            return []
    
    def save_live_price(self, ticker_data: Dict):
        """Canlı fiyatı kaydet"""
        try:
            conn = get_db_connection(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT OR REPLACE INTO live_prices 
                (symbol, price, volume_24h, price_change_24h, high_24h, low_24h, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                ticker_data['symbol'],
                ticker_data['price'],
                ticker_data['volume_24h'],
                ticker_data['price_change_24h'],
                ticker_data['high_24h'],
                ticker_data['low_24h'],
                datetime.now().isoformat()
            ))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Fiyat kayıt hatası: {e}")
    
    def open_position(self, symbol: str, side: str, price: float, quantity: float, 
                     stop_loss: float, take_profit: float, ai_data: Dict = None):
        """Pozisyon aç"""
        try:
            conn = get_db_connection(self.db_path)
            cursor = conn.cursor()
            
            # Trades tablosuna ekle
            cursor.execute("""
                INSERT INTO trades (
                    order_id, symbol, side, quantity, entry_price, 
                    stop_loss, take_profit, status, ai_decision, ai_confidence, ai_reason, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                f"AI_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                symbol,
                side,
                quantity,
                price,
                stop_loss,
                take_profit,
                'OPEN',
                ai_data.get('decision', side) if ai_data else side,
                ai_data.get('confidence', 0.0) if ai_data else 0.0,
                ai_data.get('reasoning', 'No reason provided') if ai_data else 'No reason provided',
                datetime.now().isoformat()
            ))
            
            trade_id = cursor.lastrowid
            
            # Active positions tablosuna ekle
            cursor.execute("""
                INSERT INTO active_positions (
                    symbol, side, leverage, entry_price, quantity, current_price,
                    stop_loss, take_profit, ai_confidence, ai_reasoning
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                symbol,
                side,
                self.leverage,
                price,
                quantity,
                price,
                stop_loss,
                take_profit,
                ai_data.get('confidence', 0.5) if ai_data else 0.5,
                ai_data.get('reasoning', '') if ai_data else ''
            ))
            
            conn.commit()
            conn.close()
            
            # Bakiyeyi güncelle
            position_value = price * quantity
            self.balance -= position_value
            
            logger.info(f"✅ Pozisyon açıldı: {symbol} {side} @ ${price:,.2f}")
            
            # Telegram bildirimi
            if self.notifier:
                self.notifier.send_trade_notification(symbol, side, price, quantity)
            
            return trade_id
            
        except Exception as e:
            logger.error(f"Pozisyon açma hatası: {e}")
            return None
    
    def close_position(self, position_id: int, exit_price: float, reason: str = "AI Decision"):
        """Pozisyon kapat"""
        try:
            conn = get_db_connection(self.db_path)
            cursor = conn.cursor()
            
            # Pozisyon bilgilerini al
            cursor.execute("""
                SELECT symbol, side, entry_price, quantity 
                FROM active_positions 
                WHERE id = ?
            """, (position_id,))
            
            position = cursor.fetchone()
            if not position:
                return False
            
            symbol, side, entry_price, quantity = position
            
            # PnL hesapla
            if side == 'BUY':
                pnl = (exit_price - entry_price) * quantity
            else:
                pnl = (entry_price - exit_price) * quantity
            
            pnl_percent = (pnl / (entry_price * quantity)) * 100
            
            # Trades tablosunu güncelle
            cursor.execute("""
                UPDATE trades 
                SET exit_price = ?, pnl = ?, pnl_percent = ?, 
                    status = 'CLOSED', closed_at = ?, notes = ?
                WHERE symbol = ? AND status = 'OPEN'
                ORDER BY created_at DESC LIMIT 1
            """, (
                exit_price,
                pnl,
                pnl_percent,
                datetime.now().isoformat(),
                reason,
                symbol
            ))
            
            # Active positions'dan sil
            cursor.execute("DELETE FROM active_positions WHERE id = ?", (position_id,))
            
            conn.commit()
            conn.close()
            
            # Bakiyeyi güncelle
            self.balance += (entry_price * quantity) + pnl
            
            logger.info(f"✅ Pozisyon kapatıldı: {symbol} PnL: ${pnl:,.2f} (%{pnl_percent:.2f})")
            
            # Telegram bildirimi
            if self.notifier:
                self.notifier.send_trade_notification(symbol, side, exit_price, quantity, pnl, pnl_percent)
            
            return True
            
        except Exception as e:
            logger.error(f"Pozisyon kapatma hatası: {e}")
            return False
    
    def update_positions(self):
        """Açık pozisyonları güncelle"""
        try:
            conn = get_db_connection(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("SELECT * FROM active_positions")
            positions = cursor.fetchall()
            
            for pos in positions:
                # Güncel fiyatı al
                ticker = self.get_binance_ticker(pos['symbol'])
                if not ticker:
                    continue
                
                current_price = ticker['price']
                
                # Unrealized PnL hesapla
                if pos['side'] == 'BUY':
                    unrealized_pnl = (current_price - pos['entry_price']) * pos['quantity']
                else:
                    unrealized_pnl = (pos['entry_price'] - current_price) * pos['quantity']
                
                # Pozisyonu güncelle
                cursor.execute("""
                    UPDATE active_positions 
                    SET current_price = ?, unrealized_pnl = ?, updated_at = ?
                    WHERE id = ?
                """, (current_price, unrealized_pnl, datetime.now().isoformat(), pos['id']))
                
                # Stop loss / Take profit kontrolü
                if pos['side'] == 'BUY':
                    if current_price <= pos['stop_loss']:
                        self.close_position(pos['id'], current_price, "Stop Loss Hit")
                    elif current_price >= pos['take_profit']:
                        self.close_position(pos['id'], current_price, "Take Profit Hit")
                else:
                    if current_price >= pos['stop_loss']:
                        self.close_position(pos['id'], current_price, "Stop Loss Hit")
                    elif current_price <= pos['take_profit']:
                        self.close_position(pos['id'], current_price, "Take Profit Hit")
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Pozisyon güncelleme hatası: {e}")
    
    def save_account_balance(self):
        """Hesap bakiyesini kaydet"""
        try:
            conn = get_db_connection(self.db_path)
            cursor = conn.cursor()
            
            # Açık pozisyonların toplam değeri
            cursor.execute("""
                SELECT SUM(unrealized_pnl) FROM active_positions
            """)
            unrealized_pnl = cursor.fetchone()[0] or 0
            
            equity = self.balance + unrealized_pnl
            
            cursor.execute("""
                INSERT INTO account_balance (balance, equity, timestamp)
                VALUES (?, ?, ?)
            """, (self.balance, equity, datetime.now().isoformat()))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Bakiye kayıt hatası: {e}")
    
    async def _dummy_async(self): pass # Keep for compatibility if needed

    def get_market_news(self):
        """Fetch market news for sentiment analysis"""
        news_summary = ""
        try:
            # RSS Feed (CoinTelegraph)
            rss_url = "https://cointelegraph.com/rss"
            response = requests.get(rss_url, timeout=5)
            if response.status_code == 200:
                root = ET.fromstring(response.content)
                channel = root.find('channel')
                titles = []
                if channel is not None:
                    for item in channel.findall('item')[:3]: # Top 3 news
                        t = item.find('title')
                        if t is not None: titles.append(t.text)
                if titles:
                    news_summary = "\nHABERLER:\n" + "\n".join([f"- {t}" for t in titles])
        except Exception as e:
            logger.warning(f"News fetch error: {e}")
        return news_summary

    def calculate_indicators(self, klines):
        """Calculate RSI, MACD, Bollinger Bands"""
        try:
            df = pd.DataFrame(klines, columns=['time', 'open', 'high', 'low', 'close', 'vol', 'close_time', 'qav', 'num_trades', 'taker_base', 'taker_quote', 'ignore'])
            df['close'] = df['close'].astype(float)
            
            # RSI (14) - EMA based
            delta = df['close'].diff()
            gain = (delta.where(delta > 0, 0)).ewm(alpha=1/14, adjust=False).mean()
            loss = (-delta.where(delta < 0, 0)).ewm(alpha=1/14, adjust=False).mean()
            rs = gain / loss
            df['rsi'] = 100 - (100 / (1 + rs))
            
            # MACD (12, 26, 9)
            ema12 = df['close'].ewm(span=12, adjust=False).mean()
            ema26 = df['close'].ewm(span=26, adjust=False).mean()
            df['macd'] = ema12 - ema26
            df['macd_signal'] = df['macd'].ewm(span=9, adjust=False).mean()
            df['macd_hist'] = df['macd'] - df['macd_signal']
            
            # Bollinger Bands (20, 2)
            sma20 = df['close'].rolling(window=20).mean()
            std20 = df['close'].rolling(window=20).std()
            df['bb_upper'] = sma20 + (std20 * 2)
            df['bb_lower'] = sma20 - (std20 * 2)
            
            return df
        except:
            return None

    def run_cycle(self, symbols: List[str] = None):
        """Tek bir analiz ve trading döngüsü çalıştır (Screening -> AI -> Trade)"""
        import time
        
        # 1. PIYASA TARAMASI (100 Coin)
        if not symbols:
            all_symbols = self.get_top_100_symbols()
        else:
            all_symbols = symbols
        
        logger.info(f"🚀 Piyasa Taraması Başlıyor: {len(all_symbols)} coin. Haberler alınıyor...")
        
        # Haberleri çek (Global Sentiment)
        news_info = self.get_market_news()
        
        # Veritabanını optimize et
        try:
            conn = get_db_connection(self.db_path)
            conn.close()
        except: pass
        
        candidates = []
        scan_list = [s for s in all_symbols if s not in self.positions]
        
        for symbol in scan_list:
            klines = self.get_binance_klines(symbol, interval='15m', limit=50) # Limit 50 for MACD/BB
            if not klines: continue
            
            df = self.calculate_indicators(klines)
            if df is None or df.empty: continue
            
            # Technical Values
            current_rsi = df['rsi'].iloc[-1]
            last_price = df['close'].iloc[-1]
            macd_hist = df['macd_hist'].iloc[-1]
            bb_upper = df['bb_upper'].iloc[-1]
            bb_lower = df['bb_lower'].iloc[-1]
            
            # Logic: Bolling Band konumu
            bb_status = "NORMAL"
            if last_price >= bb_upper: bb_status = "UPPER_BAND_HIT"
            elif last_price <= bb_lower: bb_status = "LOWER_BAND_HIT"
            
            # SCREENING RULES (Stricter: 30/70)
            signal = None
            if current_rsi < 30: # OVERSOLD
                signal = 'OVERSOLD'
            elif current_rsi > 70: # OVERBOUGHT
                signal = 'OVERBOUGHT'
            
            # WHALE CHECK
            whale_track = False
            whale_info = ""
            if self.whale_tracker:
                 try:
                     w_sig = self.whale_tracker.get_whale_signals_for_coin(symbol)
                     if w_sig.get('has_whale_activity'):
                         whale_track = True
                         whale_info = f"\n🐋 WHALE: {w_sig['signal']} ({w_sig['reason']})"
                 except: pass
            
            if signal or whale_track or (bb_status != "NORMAL" and abs(macd_hist) > 0): 
                logger.info(f"🔎 Aday: {symbol} | RSI: {current_rsi:.1f} | BB: {bb_status} | Whale: {whale_track}")
                candidates.append({
                    'symbol': symbol,
                    'price': last_price,
                    'rsi': current_rsi,
                    'macd_status': f"Hist: {macd_hist:.4f}",
                    'bb_status': bb_status,
                    'whale': whale_track,
                    'whale_info': whale_info,
                    'ticker': self.get_binance_ticker(symbol) or {}
                })
        
        logger.info(f"✨ AI Analizi İçin Seçilenler: {len(candidates)} coin")
        
        # 2. AI ANALIZI
        for cand in candidates[:5]:
            symbol = cand['symbol']
            last_price = cand['price']
            ticker = cand['ticker']
            
            prompt = f"""Kripto Piyasa Analizi:
{news_info}

VARLIK: {symbol}
FİYAT: ${last_price:.4f}
GÖSTERGELER:
- RSI(14): {cand['rsi']:.1f} (Nötr: 30-70)
- MACD: {cand['macd_status']}
- BOLLINGER: {cand['bb_status']}
- 24H HACİM: ${ticker.get('volume_24h', 0):,.0f}
- 24H DEĞİŞİM: %{ticker.get('price_change_24h', 0):.2f}{cand['whale_info']}

GÖREV: Disiplinli ve profesyonel bir teknik analistsin. Haberleri ve teknik verileri (RSI, MACD, Bollinger) sentezle.
- RSI 30 altı veya Bollinger Alt Bandı + Pozitif MACD -> BUY Fırsatı?
- RSI 70 üstü veya Bollinger Üst Bandı + Negatif MACD -> SELL Fırsatı?
- Belirsizse -> HOLD.

KARARIN NEDİR?
[KARAR: BUY/SELL/HOLD] | [GÜVEN: %0-100] | [NEDEN: Teknik ve temel gerekçe]"""

            try:
                ai_response = self.ai.generate(prompt, temperature=0.1)
                logger.info(f"🤖 {symbol} Yanıt: {ai_response[:80]}...")
            except Exception as e:
                logger.error(f"AI hatası: {e}")
                continue

            # Parsing
            side = None
            confidence = 0.0
            reasoning = "AI analizi"
            import re
            
            if "BUY" in ai_response.upper() and "HOLD" not in ai_response.upper(): side = 'BUY'
            elif "SELL" in ai_response.upper() and "HOLD" not in ai_response.upper(): side = 'SELL'
            
            conf_match = re.search(r'GÜVEN[:\s]+([0-9]+)', ai_response, re.IGNORECASE)
            if conf_match: confidence = float(conf_match.group(1)) / 100.0
            
            reason_match = re.search(r'NEDEN[:\s]+(.+?)(?:\]|$)', ai_response, re.IGNORECASE)
            if reason_match: reasoning = reason_match.group(1).strip()

            # Trade Execution
            if side and confidence >= 0.7:
                quantity = (self.balance * 0.03) / last_price
                sl_pct = 0.02
                tp_pct = 0.04
                
                if side == 'BUY':
                    stop_loss = last_price * (1 - sl_pct)
                    take_profit = last_price * (1 + tp_pct)
                else:
                    stop_loss = last_price * (1 + sl_pct)
                    take_profit = last_price * (1 - tp_pct)
                
                ai_data = {'confidence': confidence, 'reasoning': reasoning, 'decision': side, 'whale_signal': cand.get('whale_info') != ""}
                
                logger.info(f"✅ Onaylandı: {symbol} {side} (RSI: {cand['rsi']:.1f})")
                self.open_position(symbol, side, last_price, quantity, stop_loss, take_profit, ai_data)
            else:
                logger.info(f"⏸️ Bekle: {symbol} (Güven: {confidence:.2f})")
                
            time.sleep(1)

        self.update_positions()
        self.save_account_balance()
        logger.info("✅ Screening Döngüsü Tamamlandı.")


def main():
    """Ana fonksiyon (Standalone Test)"""
    import sys
    import io
    import time
    if sys.platform == "win32":
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    
    print("=" * 70)
    print("AI BINANCE SYSTEM (SINGLE PROCESS MODE)")
    print("=" * 70)
    
    trader = BinanceLiveTrader(db_path="data/trading_autonomous.db", initial_balance=10000)
    
    while True:
        trader.run_cycle()
        print("⏳ 30 saniye bekleniyor...")
        time.sleep(30)


if __name__ == "__main__":
    main()
