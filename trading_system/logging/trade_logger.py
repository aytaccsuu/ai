"""
Comprehensive Trade Logger
Hata #30: Trade logging eksik/yetersiz - analiz için yeterli veri kaydedilmiyor
"""
import sqlite3
import json
import os
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)


class TradeLogger:
    """
    Comprehensive trade logging with:
    - Full trade lifecycle tracking
    - Signal breakdown logging
    - Performance attribution
    - Exportable reports
    """

    def __init__(self, db_path: str = None):
        self.db_path = db_path or os.path.join(
            os.path.dirname(__file__), "..", "data", "trades.db"
        )
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._init_db()

    def _init_db(self):
        """Initialize database schema."""
        with self._get_conn() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trade_id TEXT UNIQUE,
                    symbol TEXT NOT NULL,
                    side TEXT NOT NULL,
                    status TEXT DEFAULT 'OPEN',

                    -- Entry details
                    entry_time TEXT,
                    entry_price REAL,
                    entry_size_usd REAL,
                    entry_size_qty REAL,
                    leverage REAL DEFAULT 1.0,

                    -- Exit details
                    exit_time TEXT,
                    exit_price REAL,
                    exit_reason TEXT,

                    -- P&L
                    gross_pnl_usd REAL,
                    net_pnl_usd REAL,
                    pnl_pct REAL,
                    fees_usd REAL,
                    slippage_usd REAL,

                    -- Risk management
                    stop_loss REAL,
                    take_profit REAL,
                    initial_risk_usd REAL,
                    risk_reward_ratio REAL,
                    max_adverse_excursion REAL,
                    max_favorable_excursion REAL,

                    -- Signal data
                    signal_source TEXT,
                    signal_confidence REAL,
                    calibrated_confidence REAL,
                    ai_reasoning TEXT,
                    signal_breakdown TEXT,    -- JSON

                    -- Market context
                    market_regime TEXT,
                    btc_trend TEXT,
                    volume_ratio REAL,
                    atr_at_entry REAL,
                    rsi_at_entry REAL,

                    -- Metadata
                    paper_trade INTEGER DEFAULT 1,
                    tags TEXT,
                    notes TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                );

                CREATE INDEX IF NOT EXISTS idx_trades_symbol ON trades(symbol);
                CREATE INDEX IF NOT EXISTS idx_trades_status ON trades(status);
                CREATE INDEX IF NOT EXISTS idx_trades_entry_time ON trades(entry_time);

                CREATE TABLE IF NOT EXISTS trade_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trade_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    event_time TEXT,
                    price REAL,
                    data TEXT,    -- JSON
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                );

                CREATE INDEX IF NOT EXISTS idx_events_trade_id ON trade_events(trade_id);
            """)

    def log_entry(self, trade: Dict) -> str:
        """Log trade entry. Returns trade_id."""
        trade_id = trade.get("trade_id") or self._generate_trade_id(trade)

        with self._get_conn() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO trades (
                    trade_id, symbol, side, status,
                    entry_time, entry_price, entry_size_usd, entry_size_qty, leverage,
                    stop_loss, take_profit, initial_risk_usd, risk_reward_ratio,
                    signal_source, signal_confidence, calibrated_confidence,
                    ai_reasoning, signal_breakdown,
                    market_regime, btc_trend, volume_ratio, atr_at_entry, rsi_at_entry,
                    paper_trade, tags
                ) VALUES (?, ?, ?, 'OPEN', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                trade_id,
                trade.get("symbol"),
                trade.get("side", "LONG"),
                trade.get("entry_time", datetime.utcnow().isoformat()),
                trade.get("entry_price"),
                trade.get("entry_size_usd"),
                trade.get("entry_size_qty"),
                trade.get("leverage", 1.0),
                trade.get("stop_loss"),
                trade.get("take_profit"),
                trade.get("initial_risk_usd"),
                trade.get("risk_reward_ratio"),
                trade.get("signal_source"),
                trade.get("signal_confidence"),
                trade.get("calibrated_confidence"),
                trade.get("ai_reasoning"),
                json.dumps(trade.get("signal_breakdown", {})),
                trade.get("market_regime"),
                trade.get("btc_trend"),
                trade.get("volume_ratio"),
                trade.get("atr_at_entry"),
                trade.get("rsi_at_entry"),
                int(trade.get("paper_trade", True)),
                json.dumps(trade.get("tags", [])),
            ))

        self._log_event(trade_id, "ENTRY", trade.get("entry_price"), trade)
        logger.info(f"Trade logged: {trade_id} ({trade.get('symbol')} {trade.get('side')})")
        return trade_id

    def log_exit(self, trade_id: str, exit_data: Dict):
        """Log trade exit with P&L calculation."""
        exit_price = exit_data.get("exit_price")
        exit_time = exit_data.get("exit_time", datetime.utcnow().isoformat())
        exit_reason = exit_data.get("exit_reason", "manual")

        with self._get_conn() as conn:
            # Get entry data
            row = conn.execute(
                "SELECT entry_price, entry_size_usd, side, leverage FROM trades WHERE trade_id=?",
                (trade_id,)
            ).fetchone()

            if not row:
                logger.warning(f"Trade not found for exit: {trade_id}")
                return

            entry_price, size_usd, side, leverage = row

            # Calculate P&L
            if side == "LONG":
                pnl_pct = (exit_price - entry_price) / entry_price * 100 * leverage
            else:
                pnl_pct = (entry_price - exit_price) / entry_price * 100 * leverage

            gross_pnl = size_usd * (pnl_pct / 100)
            fees = exit_data.get("fees_usd", size_usd * 0.001)
            slippage = exit_data.get("slippage_usd", 0)
            net_pnl = gross_pnl - fees - slippage

            conn.execute("""
                UPDATE trades SET
                    status='CLOSED',
                    exit_time=?, exit_price=?, exit_reason=?,
                    gross_pnl_usd=?, net_pnl_usd=?, pnl_pct=?,
                    fees_usd=?, slippage_usd=?,
                    max_adverse_excursion=?, max_favorable_excursion=?,
                    updated_at=?
                WHERE trade_id=?
            """, (
                exit_time, exit_price, exit_reason,
                round(gross_pnl, 4), round(net_pnl, 4), round(pnl_pct, 4),
                round(fees, 4), round(slippage, 4),
                exit_data.get("max_adverse_excursion"),
                exit_data.get("max_favorable_excursion"),
                datetime.utcnow().isoformat(),
                trade_id,
            ))

        self._log_event(trade_id, "EXIT", exit_price, exit_data)
        logger.info(
            f"Trade closed: {trade_id} | PnL={pnl_pct:+.2f}% | "
            f"Net=${net_pnl:+.2f} | Reason={exit_reason}"
        )

    def log_partial_exit(self, trade_id: str, partial_data: Dict):
        """Log a partial exit (tiered exit)."""
        self._log_event(trade_id, "PARTIAL_EXIT", partial_data.get("price"), partial_data)

    def log_stop_update(self, trade_id: str, new_stop: float):
        """Log trailing stop update."""
        self._log_event(trade_id, "STOP_UPDATE", new_stop, {"new_stop": new_stop})
        with self._get_conn() as conn:
            conn.execute(
                "UPDATE trades SET stop_loss=?, updated_at=? WHERE trade_id=?",
                (new_stop, datetime.utcnow().isoformat(), trade_id)
            )

    def get_trade(self, trade_id: str) -> Optional[Dict]:
        """Get a single trade by ID."""
        with self._get_conn() as conn:
            row = conn.execute(
                "SELECT * FROM trades WHERE trade_id=?", (trade_id,)
            ).fetchone()
            return dict(row) if row else None

    def get_recent_trades(self, limit: int = 50, symbol: str = None) -> List[Dict]:
        """Get recent trades."""
        with self._get_conn() as conn:
            if symbol:
                rows = conn.execute(
                    "SELECT * FROM trades WHERE symbol=? ORDER BY entry_time DESC LIMIT ?",
                    (symbol, limit)
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM trades ORDER BY entry_time DESC LIMIT ?",
                    (limit,)
                ).fetchall()
            return [dict(r) for r in rows]

    def get_performance_summary(self, days: int = 30) -> Dict:
        """Get performance summary for the last N days."""
        since = (datetime.utcnow()
                 .replace(hour=0, minute=0, second=0)
                 .isoformat())

        with self._get_conn() as conn:
            rows = conn.execute("""
                SELECT symbol, side, pnl_pct, net_pnl_usd, exit_reason, signal_confidence
                FROM trades
                WHERE status='CLOSED' AND entry_time >= ?
                ORDER BY entry_time DESC
            """, (since,)).fetchall()

        if not rows:
            return {"total_trades": 0, "win_rate": 0, "total_pnl": 0}

        trades = [dict(r) for r in rows]
        wins = [t for t in trades if t["net_pnl_usd"] > 0]
        losses = [t for t in trades if t["net_pnl_usd"] <= 0]

        return {
            "total_trades": len(trades),
            "wins": len(wins),
            "losses": len(losses),
            "win_rate": round(len(wins) / len(trades), 4) if trades else 0,
            "total_pnl_usd": round(sum(t["net_pnl_usd"] or 0 for t in trades), 2),
            "avg_win_usd": round(sum(t["net_pnl_usd"] for t in wins) / len(wins), 2) if wins else 0,
            "avg_loss_usd": round(sum(t["net_pnl_usd"] for t in losses) / len(losses), 2) if losses else 0,
            "profit_factor": (
                abs(sum(t["net_pnl_usd"] for t in wins) /
                    sum(t["net_pnl_usd"] for t in losses))
                if losses and sum(t["net_pnl_usd"] for t in losses) != 0 else 999
            ),
        }

    def _log_event(self, trade_id: str, event_type: str, price: Any, data: Dict):
        with self._get_conn() as conn:
            conn.execute("""
                INSERT INTO trade_events (trade_id, event_type, event_time, price, data)
                VALUES (?, ?, ?, ?, ?)
            """, (
                trade_id, event_type, datetime.utcnow().isoformat(),
                price, json.dumps({k: v for k, v in data.items() if isinstance(v, (str, int, float, bool, type(None)))})
            ))

    def _generate_trade_id(self, trade: Dict) -> str:
        symbol = trade.get("symbol", "UNK").replace("USDT", "")
        side = trade.get("side", "L")[0]
        ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        return f"{symbol}_{side}_{ts}"

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
