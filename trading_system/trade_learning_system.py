"""
TRADE LEARNING SYSTEM
Her işlemden öğrenir ve başarılı stratejileri güçlendirir
"""

import json
import sqlite3
from datetime import datetime
from typing import Dict, List
import logging
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("TradeLearning")


class TradeLearningSystem:
    """
    İşlem geçmişini analiz eder ve başarılı pattern'leri öğrenir
    """

    def __init__(self, db_path='data/trade_learning.db'):
        self.db_path = db_path
        os.makedirs('data', exist_ok=True)
        self._init_database()

        # Hedefler
        self.daily_profit_target = 20.0  # $20 günlük hedef
        self.min_win_rate = 0.60  # %60 başarı oranı
        self.min_profit_per_trade = 5.0  # İşlem başına min %5 kar

    def _init_database(self):
        """Initialize SQLite database for trade learning"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Trades table - HER İŞLEM DETAYLI
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            symbol TEXT,
            action TEXT,
            entry_price REAL,
            exit_price REAL,
            quantity REAL,
            leverage REAL,
            profit_pct REAL,
            profit_usd REAL,
            hold_hours REAL,

            -- AI Decision Factors
            confidence REAL,
            reasoning TEXT,

            -- Technical Indicators
            rsi REAL,
            sma_20 REAL,
            sma_50 REAL,
            price_change_24h REAL,

            -- Patterns
            tradingview_patterns TEXT,
            candlestick_patterns TEXT,
            candle_signal TEXT,
            candle_strength REAL,

            -- Market Context
            fear_greed INT,
            btc_dominance REAL,
            whale_signal TEXT,
            news_sentiment REAL,

            -- Outcome (ÖĞRENME İÇİN)
            outcome TEXT,  -- SUCCESS, FAIL, BREAKEVEN
            exit_reason TEXT,

            -- Learning Metrics
            strategy_used TEXT,
            win BOOLEAN,
            big_win BOOLEAN,  -- >10% kar

            created_at TEXT
        )
        ''')

        # Strategy Performance table - STRATEJİ BAŞARI TAKİBİ
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS strategy_performance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            strategy_name TEXT UNIQUE,
            total_trades INT DEFAULT 0,
            winning_trades INT DEFAULT 0,
            losing_trades INT DEFAULT 0,
            total_profit_usd REAL DEFAULT 0,
            avg_profit_pct REAL DEFAULT 0,
            win_rate REAL DEFAULT 0,
            confidence_multiplier REAL DEFAULT 1.0,  -- Başarılı strateji = daha yüksek confidence
            last_updated TEXT
        )
        ''')

        # Daily Performance - GÜNLÜK TAKİP
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS daily_performance (
            date TEXT PRIMARY KEY,
            total_trades INT,
            winning_trades INT,
            total_profit_usd REAL,
            daily_target_met BOOLEAN,
            notes TEXT
        )
        ''')

        conn.commit()
        conn.close()
        logger.info(f"✅ Trade Learning Database initialized: {self.db_path}")

    def log_trade_entry(self, trade_data: Dict) -> int:
        """
        İşlem açılışını kaydet
        Returns: trade_id
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
        INSERT INTO trades (
            timestamp, symbol, action, entry_price, quantity, leverage,
            confidence, reasoning,
            rsi, sma_20, sma_50, price_change_24h,
            tradingview_patterns, candlestick_patterns, candle_signal, candle_strength,
            fear_greed, btc_dominance, whale_signal, news_sentiment,
            strategy_used, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            trade_data.get('timestamp', datetime.now().isoformat()),
            trade_data.get('symbol'),
            trade_data.get('action'),
            trade_data.get('entry_price'),
            trade_data.get('quantity'),
            trade_data.get('leverage', 1.0),
            trade_data.get('confidence', 0.0),
            trade_data.get('reasoning', ''),
            trade_data.get('rsi'),
            trade_data.get('sma_20'),
            trade_data.get('sma_50'),
            trade_data.get('price_change_24h'),
            json.dumps(trade_data.get('tradingview_patterns', [])),
            json.dumps(trade_data.get('candlestick_patterns', [])),
            trade_data.get('candle_signal'),
            trade_data.get('candle_strength'),
            trade_data.get('fear_greed'),
            trade_data.get('btc_dominance'),
            trade_data.get('whale_signal'),
            trade_data.get('news_sentiment'),
            trade_data.get('strategy_used', 'UNKNOWN'),
            datetime.now().isoformat()
        ))

        trade_id = cursor.lastrowid
        conn.commit()
        conn.close()

        logger.info(f"📝 Trade logged: {trade_data.get('symbol')} {trade_data.get('action')} (ID: {trade_id})")
        return trade_id

    def log_trade_exit(self, symbol: str, exit_data: Dict):
        """İşlem kapanışını kaydet ve öğren"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Find open trade
        cursor.execute('''
        SELECT * FROM trades
        WHERE symbol = ? AND exit_price IS NULL
        ORDER BY id DESC LIMIT 1
        ''', (symbol,))

        row = cursor.fetchone()
        if not row:
            logger.warning(f"No open trade found for {symbol}")
            conn.close()
            return

        # Calculate outcome
        profit_pct = exit_data.get('profit_pct', 0)
        profit_usd = exit_data.get('profit_usd', 0)

        if profit_pct > 1.0:
            outcome = 'SUCCESS'
            win = True
            big_win = profit_pct > 10.0
        elif profit_pct < -1.0:
            outcome = 'FAIL'
            win = False
            big_win = False
        else:
            outcome = 'BREAKEVEN'
            win = False
            big_win = False

        # Update trade
        cursor.execute('''
        UPDATE trades SET
            exit_price = ?,
            profit_pct = ?,
            profit_usd = ?,
            hold_hours = ?,
            outcome = ?,
            exit_reason = ?,
            win = ?,
            big_win = ?
        WHERE id = ?
        ''', (
            exit_data.get('exit_price'),
            profit_pct,
            profit_usd,
            exit_data.get('hold_hours', 0),
            outcome,
            exit_data.get('exit_reason', 'Unknown'),
            win,
            big_win,
            row[0]  # trade_id
        ))

        conn.commit()

        # Update strategy performance
        strategy = row[21]  # strategy_used column
        if strategy:
            self._update_strategy_performance(cursor, strategy, win, profit_usd, profit_pct)

        conn.commit()
        conn.close()

        logger.info(f"✅ Trade closed: {symbol} - {outcome} ({profit_pct:+.2f}% / ${profit_usd:+.2f})")

        # Learn from this trade
        self._learn_from_trade(row, exit_data, outcome)

    def _update_strategy_performance(self, cursor, strategy: str, win: bool, profit_usd: float, profit_pct: float):
        """Update strategy performance metrics"""
        cursor.execute('SELECT * FROM strategy_performance WHERE strategy_name = ?', (strategy,))
        row = cursor.fetchone()

        if row:
            # Update existing
            total_trades = row[2] + 1
            winning_trades = row[3] + (1 if win else 0)
            losing_trades = row[4] + (0 if win else 1)
            total_profit = row[5] + profit_usd
            avg_profit = total_profit / total_trades
            win_rate = winning_trades / total_trades

            # Adjust confidence multiplier based on performance
            if win_rate > 0.70:
                confidence_multiplier = 1.15  # +15% boost
            elif win_rate > 0.60:
                confidence_multiplier = 1.10  # +10% boost
            elif win_rate > 0.50:
                confidence_multiplier = 1.0
            else:
                confidence_multiplier = 0.90  # -10% penalty

            cursor.execute('''
            UPDATE strategy_performance SET
                total_trades = ?,
                winning_trades = ?,
                losing_trades = ?,
                total_profit_usd = ?,
                avg_profit_pct = ?,
                win_rate = ?,
                confidence_multiplier = ?,
                last_updated = ?
            WHERE strategy_name = ?
            ''', (total_trades, winning_trades, losing_trades, total_profit, avg_profit,
                  win_rate, confidence_multiplier, datetime.now().isoformat(), strategy))
        else:
            # Insert new
            cursor.execute('''
            INSERT INTO strategy_performance (
                strategy_name, total_trades, winning_trades, losing_trades,
                total_profit_usd, avg_profit_pct, win_rate, confidence_multiplier, last_updated
            ) VALUES (?, 1, ?, ?, ?, ?, ?, 1.0, ?)
            ''', (strategy, 1 if win else 0, 0 if win else 1, profit_usd, profit_pct,
                  1.0 if win else 0.0, datetime.now().isoformat()))

    def _learn_from_trade(self, trade_row, exit_data, outcome):
        """Analyze trade and extract learnings"""
        # Extract data from trade
        symbol = trade_row[2]
        action = trade_row[3]
        confidence = trade_row[11]
        reasoning = trade_row[12]
        profit_pct = exit_data.get('profit_pct', 0)

        logger.info(f"🧠 Learning from {symbol} {action}: {outcome}")

        if outcome == 'SUCCESS':
            logger.info(f"   ✅ SUCCESSFUL PATTERN: {reasoning[:100]}")
            logger.info(f"   💰 Profit: {profit_pct:+.2f}%")
        elif outcome == 'FAIL':
            logger.info(f"   ❌ FAILED PATTERN: {reasoning[:100]}")
            logger.info(f"   📉 Loss: {profit_pct:.2f}%")

    def get_strategy_confidence_boost(self, strategy_name: str) -> float:
        """Get confidence multiplier for a strategy based on past performance"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('SELECT confidence_multiplier, win_rate FROM strategy_performance WHERE strategy_name = ?', (strategy_name,))
        row = cursor.fetchone()
        conn.close()

        if row:
            multiplier = row[0]
            win_rate = row[1]
            logger.debug(f"Strategy '{strategy_name}': Win Rate {win_rate:.1%}, Multiplier {multiplier:.2f}x")
            return multiplier
        return 1.0  # Default

    def get_best_strategies(self, min_trades=5) -> List[Dict]:
        """Get top performing strategies"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
        SELECT * FROM strategy_performance
        WHERE total_trades >= ?
        ORDER BY win_rate DESC, avg_profit_pct DESC
        LIMIT 10
        ''', (min_trades,))

        strategies = []
        for row in cursor.fetchall():
            strategies.append({
                'strategy': row[1],
                'total_trades': row[2],
                'win_rate': row[6],
                'avg_profit_pct': row[5],
                'confidence_multiplier': row[7]
            })

        conn.close()
        return strategies

    def get_daily_performance(self, date=None) -> Dict:
        """Get performance for a specific date"""
        if not date:
            date = datetime.now().strftime('%Y-%m-%d')

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
        SELECT
            COUNT(*) as total_trades,
            SUM(CASE WHEN win = 1 THEN 1 ELSE 0 END) as winning_trades,
            SUM(profit_usd) as total_profit
        FROM trades
        WHERE DATE(created_at) = ?
        ''', (date,))

        row = cursor.fetchone()
        conn.close()

        return {
            'date': date,
            'total_trades': row[0] or 0,
            'winning_trades': row[1] or 0,
            'total_profit_usd': row[2] or 0.0,
            'target_met': (row[2] or 0.0) >= self.daily_profit_target
        }


if __name__ == "__main__":
    # Test
    learning = TradeLearningSystem()

    # Simulate a trade
    trade_id = learning.log_trade_entry({
        'symbol': 'BTC/USDT',
        'action': 'BUY',
        'entry_price': 70000,
        'quantity': 0.01,
        'leverage': 3.0,
        'confidence': 0.92,
        'reasoning': 'Bullish Engulfing + Extreme Fear + Whale BUY',
        'rsi': 35.0,
        'fear_greed': 15,
        'candle_signal': 'BULLISH',
        'strategy_used': 'OVERSOLD_REVERSAL'
    })

    print(f"\n✅ Trade Entry Logged: ID {trade_id}")

    # Simulate exit
    learning.log_trade_exit('BTC/USDT', {
        'exit_price': 71500,
        'profit_pct': 6.43,  # 3x leverage: 2.14% * 3 = 6.43%
        'profit_usd': 32.15,
        'hold_hours': 4.5,
        'exit_reason': 'Take Profit'
    })

    # Check performance
    perf = learning.get_daily_performance()
    print(f"\n📊 Today's Performance:")
    print(f"   Trades: {perf['total_trades']}")
    print(f"   Winning: {perf['winning_trades']}")
    print(f"   Profit: ${perf['total_profit_usd']:.2f}")
    print(f"   Target Met: {perf['target_met']}")
