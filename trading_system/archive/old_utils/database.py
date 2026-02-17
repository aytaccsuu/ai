"""
Database Layer - Trade History and System Metrics
Stores all trades, signals, and performance metrics
"""

import sqlite3
import logging
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import asdict
import json
from pathlib import Path

logger = logging.getLogger(__name__)


class TradeDatabase:
    """SQLite database for trade history"""

    def __init__(self, db_path: str = "data/trading.db"):
        """
        Initialize database

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = None
        self.init_database()

    def init_database(self):
        """Create database tables if they don't exist"""
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        cursor = self.conn.cursor()

        # Trades table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id TEXT UNIQUE NOT NULL,
                symbol TEXT NOT NULL,
                side TEXT NOT NULL,
                quantity REAL NOT NULL,
                entry_price REAL NOT NULL,
                exit_price REAL,
                stop_loss REAL,
                take_profit REAL,
                status TEXT DEFAULT 'OPEN',
                pnl REAL,
                pnl_percent REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                closed_at TIMESTAMP,
                notes TEXT
            )
        """)

        # Signals table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS signals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                signal_type TEXT NOT NULL,
                signal TEXT NOT NULL,
                confidence REAL NOT NULL,
                price REAL NOT NULL,
                reasoning TEXT,
                technical_score REAL,
                sentiment_score REAL,
                onchain_score REAL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                was_profitable BOOLEAN
            )
        """)

        # Risk alerts table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS risk_alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                risk_type TEXT NOT NULL,
                risk_score REAL NOT NULL,
                message TEXT,
                action_taken TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Performance metrics table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS performance_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                balance REAL NOT NULL,
                total_pnl REAL NOT NULL,
                daily_pnl REAL NOT NULL,
                open_positions INTEGER NOT NULL,
                total_trades INTEGER NOT NULL,
                win_rate REAL NOT NULL,
                max_drawdown REAL,
                sharpe_ratio REAL,
                sortino_ratio REAL
            )
        """)

        # System events table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS system_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                message TEXT,
                severity TEXT,
                details TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        self.conn.commit()
        logger.info(f"✅ Database initialized at {self.db_path}")

    def add_trade(
        self,
        order_id: str,
        symbol: str,
        side: str,
        quantity: float,
        entry_price: float,
        stop_loss: Optional[float] = None,
        take_profit: Optional[float] = None,
        notes: str = None
    ) -> int:
        """Add a new trade record"""
        cursor = self.conn.cursor()

        try:
            cursor.execute("""
                INSERT INTO trades (
                    order_id, symbol, side, quantity, entry_price,
                    stop_loss, take_profit, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (order_id, symbol, side, quantity, entry_price, stop_loss, take_profit, notes))

            self.conn.commit()
            trade_id = cursor.lastrowid
            logger.info(f"✅ Trade recorded: {order_id}")
            return trade_id

        except Exception as e:
            logger.error(f"❌ Failed to record trade: {e}")
            return None

    def close_trade(
        self,
        order_id: str,
        exit_price: float,
        pnl: float,
        pnl_percent: float,
        notes: str = None
    ) -> bool:
        """Close an open trade"""
        cursor = self.conn.cursor()

        try:
            cursor.execute("""
                UPDATE trades
                SET status = 'CLOSED', exit_price = ?, pnl = ?, pnl_percent = ?,
                    closed_at = CURRENT_TIMESTAMP, notes = ?
                WHERE order_id = ?
            """, (exit_price, pnl, pnl_percent, notes, order_id))

            self.conn.commit()
            logger.info(f"✅ Trade closed: {order_id} (PnL: ${pnl:,.2f})")
            return True

        except Exception as e:
            logger.error(f"❌ Failed to close trade: {e}")
            return False

    def add_signal(
        self,
        symbol: str,
        signal_type: str,
        signal: str,
        confidence: float,
        price: float,
        reasoning: str,
        technical_score: float,
        sentiment_score: float,
        onchain_score: float
    ) -> int:
        """Record a trading signal"""
        cursor = self.conn.cursor()

        try:
            cursor.execute("""
                INSERT INTO signals (
                    symbol, signal_type, signal, confidence, price, reasoning,
                    technical_score, sentiment_score, onchain_score
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (symbol, signal_type, signal, confidence, price, reasoning,
                  technical_score, sentiment_score, onchain_score))

            self.conn.commit()
            signal_id = cursor.lastrowid
            logger.debug(f"Signal recorded: {symbol} {signal}")
            return signal_id

        except Exception as e:
            logger.error(f"❌ Failed to record signal: {e}")
            return None

    def add_risk_alert(
        self,
        symbol: str,
        risk_type: str,
        risk_score: float,
        message: str,
        action_taken: str
    ) -> int:
        """Record a risk alert"""
        cursor = self.conn.cursor()

        try:
            cursor.execute("""
                INSERT INTO risk_alerts (
                    symbol, risk_type, risk_score, message, action_taken
                ) VALUES (?, ?, ?, ?, ?)
            """, (symbol, risk_type, risk_score, message, action_taken))

            self.conn.commit()
            alert_id = cursor.lastrowid
            logger.warning(f"Risk alert recorded: {symbol} {risk_type}")
            return alert_id

        except Exception as e:
            logger.error(f"❌ Failed to record risk alert: {e}")
            return None

    def add_performance_metrics(
        self,
        balance: float,
        total_pnl: float,
        daily_pnl: float,
        open_positions: int,
        total_trades: int,
        win_rate: float,
        max_drawdown: float = None,
        sharpe_ratio: float = None,
        sortino_ratio: float = None
    ) -> int:
        """Record performance metrics"""
        cursor = self.conn.cursor()

        try:
            cursor.execute("""
                INSERT INTO performance_metrics (
                    balance, total_pnl, daily_pnl, open_positions,
                    total_trades, win_rate, max_drawdown, sharpe_ratio, sortino_ratio
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (balance, total_pnl, daily_pnl, open_positions, total_trades,
                  win_rate, max_drawdown, sharpe_ratio, sortino_ratio))

            self.conn.commit()
            metric_id = cursor.lastrowid
            return metric_id

        except Exception as e:
            logger.error(f"❌ Failed to record metrics: {e}")
            return None

    def add_system_event(
        self,
        event_type: str,
        message: str,
        severity: str = "INFO",
        details: Dict = None
    ) -> int:
        """Record system event"""
        cursor = self.conn.cursor()

        try:
            details_json = json.dumps(details) if details else None
            cursor.execute("""
                INSERT INTO system_events (
                    event_type, message, severity, details
                ) VALUES (?, ?, ?, ?)
            """, (event_type, message, severity, details_json))

            self.conn.commit()
            event_id = cursor.lastrowid
            return event_id

        except Exception as e:
            logger.error(f"❌ Failed to record system event: {e}")
            return None

    def get_open_trades(self, symbol: Optional[str] = None) -> List[Dict]:
        """Get all open trades"""
        cursor = self.conn.cursor()

        try:
            if symbol:
                cursor.execute(
                    "SELECT * FROM trades WHERE status = 'OPEN' AND symbol = ? ORDER BY created_at DESC",
                    (symbol,)
                )
            else:
                cursor.execute(
                    "SELECT * FROM trades WHERE status = 'OPEN' ORDER BY created_at DESC"
                )

            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"❌ Failed to get open trades: {e}")
            return []

    def get_closed_trades(self, symbol: Optional[str] = None, limit: int = 100) -> List[Dict]:
        """Get closed trades"""
        cursor = self.conn.cursor()

        try:
            if symbol:
                cursor.execute("""
                    SELECT * FROM trades
                    WHERE status = 'CLOSED' AND symbol = ?
                    ORDER BY closed_at DESC
                    LIMIT ?
                """, (symbol, limit))
            else:
                cursor.execute("""
                    SELECT * FROM trades
                    WHERE status = 'CLOSED'
                    ORDER BY closed_at DESC
                    LIMIT ?
                """, (limit,))

            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"❌ Failed to get closed trades: {e}")
            return []

    def get_signal_history(self, symbol: str, limit: int = 50) -> List[Dict]:
        """Get signal history for a symbol"""
        cursor = self.conn.cursor()

        try:
            cursor.execute("""
                SELECT * FROM signals
                WHERE symbol = ?
                ORDER BY timestamp DESC
                LIMIT ?
            """, (symbol, limit))

            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"❌ Failed to get signal history: {e}")
            return []

    def get_performance_summary(self) -> Dict:
        """Get overall performance summary"""
        cursor = self.conn.cursor()

        try:
            # Latest metrics
            cursor.execute("""
                SELECT * FROM performance_metrics
                ORDER BY timestamp DESC
                LIMIT 1
            """)

            latest = cursor.fetchone()

            # Trade statistics
            cursor.execute("""
                SELECT
                    COUNT(*) as total_trades,
                    COUNT(CASE WHEN pnl > 0 THEN 1 END) as winning_trades,
                    AVG(pnl) as avg_pnl,
                    MAX(pnl) as max_pnl,
                    MIN(pnl) as min_pnl,
                    SUM(pnl) as total_pnl
                FROM trades
                WHERE status = 'CLOSED'
            """)

            stats = cursor.fetchone()

            return {
                "latest_metrics": dict(latest) if latest else None,
                "trade_stats": dict(stats) if stats else None
            }

        except Exception as e:
            logger.error(f"❌ Failed to get performance summary: {e}")
            return {}

    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            logger.info("✅ Database connection closed")
