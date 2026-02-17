#!/usr/bin/env python3
"""
Trade Execution Logger - Detailed logging of all trades with full analytics
"""

import json
import sqlite3
from datetime import datetime
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TradeExecutionLogger:
    """Comprehensive trade logging system"""
    
    def __init__(self, db_path='data/trading.db'):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize trade logging tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Extended trades table with full analytics
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS trade_executions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                coin TEXT NOT NULL,
                strategy TEXT NOT NULL,
                action TEXT NOT NULL,
                entry_price REAL NOT NULL,
                exit_price REAL,
                quantity REAL NOT NULL,
                position_size REAL NOT NULL,
                entry_time TEXT NOT NULL,
                exit_time TEXT,
                duration_minutes INTEGER,
                pnl REAL DEFAULT 0,
                pnl_percent REAL DEFAULT 0,
                roi REAL DEFAULT 0,
                status TEXT DEFAULT 'OPEN',
                notes TEXT,
                confidence REAL DEFAULT 0.5
            )
        ''')
        
        # Strategy performance metrics
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS strategy_performance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                strategy TEXT NOT NULL,
                total_trades INTEGER DEFAULT 0,
                winning_trades INTEGER DEFAULT 0,
                losing_trades INTEGER DEFAULT 0,
                win_rate REAL DEFAULT 0,
                total_pnl REAL DEFAULT 0,
                avg_pnl REAL DEFAULT 0,
                max_pnl REAL,
                min_pnl REAL,
                roi REAL DEFAULT 0,
                sharpe_ratio REAL,
                max_drawdown REAL
            )
        ''')
        
        # Coin performance summary
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS coin_performance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                coin TEXT NOT NULL,
                current_price REAL NOT NULL,
                total_trades INTEGER DEFAULT 0,
                trades_won INTEGER DEFAULT 0,
                trades_lost INTEGER DEFAULT 0,
                total_pnl REAL DEFAULT 0,
                roi REAL DEFAULT 0,
                win_rate REAL DEFAULT 0
            )
        ''')
        
        conn.commit()
        conn.close()
        logger.info("✅ Trade execution logger database initialized")
    
    def log_trade_execution(self, coin, strategy, action, entry_price, quantity, confidence=0.5, notes=''):
        """Log a new trade execution"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        timestamp = datetime.now().isoformat()
        entry_time = datetime.now().isoformat()
        position_size = entry_price * quantity
        
        cursor.execute('''
            INSERT INTO trade_executions 
            (timestamp, coin, strategy, action, entry_price, quantity, position_size, entry_time, status, confidence, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (timestamp, coin, strategy, action, entry_price, quantity, position_size, entry_time, 'OPEN', confidence, notes))
        
        conn.commit()
        trade_id = cursor.lastrowid
        conn.close()
        
        logger.info(f"✅ Trade logged: {coin} {action} {quantity} @ ${entry_price} ({strategy})")
        return trade_id
    
    def close_trade(self, trade_id, exit_price):
        """Close a trade and calculate PnL"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get trade details
        cursor.execute('SELECT * FROM trade_executions WHERE id = ?', (trade_id,))
        trade = cursor.fetchone()
        
        if not trade:
            conn.close()
            return None
        
        entry_price = trade[5]  # entry_price column
        quantity = trade[8]     # quantity column
        entry_time = datetime.fromisoformat(trade[10])
        
        # Calculate metrics
        exit_time = datetime.now().isoformat()
        duration_minutes = int((datetime.now() - entry_time).total_seconds() / 60)
        
        pnl = (exit_price - entry_price) * quantity
        pnl_percent = ((exit_price - entry_price) / entry_price) * 100
        roi = (pnl / (entry_price * quantity)) * 100
        
        # Update trade
        cursor.execute('''
            UPDATE trade_executions 
            SET exit_price = ?, exit_time = ?, duration_minutes = ?, 
                pnl = ?, pnl_percent = ?, roi = ?, status = ?
            WHERE id = ?
        ''', (exit_price, exit_time, duration_minutes, pnl, pnl_percent, roi, 'CLOSED', trade_id))
        
        conn.commit()
        conn.close()
        
        is_win = pnl > 0
        emoji = "✅" if is_win else "❌"
        logger.info(f"{emoji} Trade closed: PnL: ${pnl:+.2f} ({pnl_percent:+.2f}%) ROI: {roi:+.2f}%")
        
        return {
            'trade_id': trade_id,
            'pnl': pnl,
            'pnl_percent': pnl_percent,
            'roi': roi,
            'is_win': is_win,
            'duration_minutes': duration_minutes
        }
    
    def update_strategy_performance(self, strategy):
        """Update performance metrics for a strategy"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get all trades for strategy
        cursor.execute('''
            SELECT * FROM trade_executions WHERE strategy = ? AND status = 'CLOSED'
        ''', (strategy,))
        
        trades = cursor.fetchall()
        
        if not trades:
            conn.close()
            return None
        
        total_trades = len(trades)
        winning_trades = sum(1 for t in trades if t[13] > 0)  # pnl > 0
        losing_trades = total_trades - winning_trades
        
        pnls = [t[13] for t in trades]
        total_pnl = sum(pnls)
        avg_pnl = total_pnl / total_trades
        max_pnl = max(pnls)
        min_pnl = min(pnls)
        
        win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
        roi = (total_pnl / sum(t[9] for t in trades)) * 100 if trades else 0
        
        # Calculate Sharpe ratio (simplified)
        variance = sum((pnl - avg_pnl) ** 2 for pnl in pnls) / total_trades
        std_dev = variance ** 0.5
        sharpe_ratio = (avg_pnl / std_dev) if std_dev > 0 else 0
        
        # Calculate max drawdown
        cum_pnl = 0
        running_max = 0
        max_dd = 0
        for pnl in pnls:
            cum_pnl += pnl
            running_max = max(running_max, cum_pnl)
            dd = running_max - cum_pnl
            max_dd = max(max_dd, dd)
        
        timestamp = datetime.now().isoformat()
        
        cursor.execute('''
            INSERT INTO strategy_performance 
            (timestamp, strategy, total_trades, winning_trades, losing_trades, win_rate, 
             total_pnl, avg_pnl, max_pnl, min_pnl, roi, sharpe_ratio, max_drawdown)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (timestamp, strategy, total_trades, winning_trades, losing_trades, win_rate,
              total_pnl, avg_pnl, max_pnl, min_pnl, roi, sharpe_ratio, max_dd))
        
        conn.commit()
        conn.close()
        
        logger.info(f"📊 Strategy {strategy}: {total_trades} trades, {win_rate:.1f}% WR, {roi:+.2f}% ROI")
        
        return {
            'strategy': strategy,
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'win_rate': win_rate,
            'total_pnl': total_pnl,
            'avg_pnl': avg_pnl,
            'roi': roi,
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_dd
        }
    
    def update_coin_performance(self, coin):
        """Update performance summary for a coin"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get all closed trades for coin
        cursor.execute('''
            SELECT * FROM trade_executions WHERE coin = ? AND status = 'CLOSED'
        ''', (coin,))
        
        trades = cursor.fetchall()
        
        if not trades:
            conn.close()
            return None
        
        total_trades = len(trades)
        trades_won = sum(1 for t in trades if t[13] > 0)  # pnl > 0
        trades_lost = total_trades - trades_won
        
        total_pnl = sum(t[13] for t in trades)
        total_position_size = sum(t[9] for t in trades)
        roi = (total_pnl / total_position_size * 100) if total_position_size > 0 else 0
        win_rate = (trades_won / total_trades * 100) if total_trades > 0 else 0
        
        # Get current price (from latest entry)
        cursor.execute('''
            SELECT entry_price FROM trade_executions WHERE coin = ? 
            ORDER BY timestamp DESC LIMIT 1
        ''', (coin,))
        row = cursor.fetchone()
        current_price = row[0] if row else 0
        
        timestamp = datetime.now().isoformat()
        
        cursor.execute('''
            INSERT INTO coin_performance 
            (timestamp, coin, current_price, total_trades, trades_won, trades_lost, total_pnl, roi, win_rate)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (timestamp, coin, current_price, total_trades, trades_won, trades_lost, total_pnl, roi, win_rate))
        
        conn.commit()
        conn.close()
        
        logger.info(f"🏆 {coin}: {total_trades} trades, {win_rate:.1f}% WR, ${total_pnl:+.2f} PnL")
        
        return {
            'coin': coin,
            'current_price': current_price,
            'total_trades': total_trades,
            'trades_won': trades_won,
            'trades_lost': trades_lost,
            'total_pnl': total_pnl,
            'roi': roi,
            'win_rate': win_rate
        }
    
    def get_strategy_stats(self, strategy):
        """Get latest statistics for a strategy"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM strategy_performance WHERE strategy = ?
            ORDER BY timestamp DESC LIMIT 1
        ''', (strategy,))
        
        row = cursor.fetchone()
        conn.close()
        
        return dict(row) if row else None
    
    def get_coin_stats(self, coin):
        """Get latest statistics for a coin"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM coin_performance WHERE coin = ?
            ORDER BY timestamp DESC LIMIT 1
        ''', (coin,))
        
        row = cursor.fetchone()
        conn.close()
        
        return dict(row) if row else None
    
    def get_all_trades(self, limit=50):
        """Get recent trades"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM trade_executions 
            ORDER BY timestamp DESC LIMIT ?
        ''', (limit,))
        
        trades = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        return trades
    
    def get_best_strategy(self):
        """Get best performing strategy"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT strategy, win_rate, roi, total_pnl
            FROM strategy_performance
            WHERE status = 'CLOSED'
            ORDER BY win_rate DESC, roi DESC
            LIMIT 1
        ''')
        
        row = cursor.fetchone()
        conn.close()
        
        return dict(row) if row else None

if __name__ == '__main__':
    logger = TradeExecutionLogger()
    logger.init_database()
    print("✅ Trade execution logger initialized")
