"""
Signal Logger - Tüm sinyal kararlarını kayıt altına alır
"""
import sqlite3
import json
import os
from datetime import datetime
from typing import Dict, List, Optional

class SignalLogger:
    """Logs all generated signals with their component breakdown."""

    def __init__(self, db_path: str = None):
        self.db_path = db_path or os.path.join(
            os.path.dirname(__file__), "..", "data", "signals.db"
        )
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._init_db()

    def _init_db(self):
        with self._get_conn() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS signals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    signal_id TEXT UNIQUE,
                    timestamp TEXT,
                    symbol TEXT,
                    timeframe TEXT,

                    -- Final signal
                    final_signal TEXT,
                    final_confidence REAL,
                    validated INTEGER DEFAULT 0,
                    executed INTEGER DEFAULT 0,
                    execution_reason TEXT,

                    -- Component signals (JSON)
                    technical_signals TEXT,
                    ai_signal TEXT,
                    news_signal TEXT,
                    onchain_signal TEXT,
                    volume_signal TEXT,

                    -- Market context
                    price REAL,
                    market_regime TEXT,
                    btc_dominance REAL,
                    fear_greed_index REAL,

                    -- Outcome tracking
                    outcome TEXT,
                    outcome_pnl_pct REAL,
                    outcome_recorded_at TEXT,

                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                );
                CREATE INDEX IF NOT EXISTS idx_signals_symbol ON signals(symbol);
                CREATE INDEX IF NOT EXISTS idx_signals_timestamp ON signals(timestamp);
                CREATE INDEX IF NOT EXISTS idx_signals_executed ON signals(executed);
            """)

    def log_signal(self, signal_data: Dict) -> str:
        """Log a signal decision."""
        signal_id = signal_data.get("signal_id") or (
            f"{signal_data.get('symbol','UNK')}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S_%f')[:20]}"
        )

        with self._get_conn() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO signals (
                    signal_id, timestamp, symbol, timeframe,
                    final_signal, final_confidence, validated,
                    technical_signals, ai_signal, news_signal, onchain_signal, volume_signal,
                    price, market_regime, btc_dominance, fear_greed_index
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                signal_id,
                signal_data.get("timestamp", datetime.utcnow().isoformat()),
                signal_data.get("symbol"),
                signal_data.get("timeframe", "1h"),
                signal_data.get("signal"),
                signal_data.get("confidence"),
                int(signal_data.get("validated", False)),
                json.dumps(signal_data.get("technical_signals", {})),
                json.dumps(signal_data.get("ai_signal", {})),
                json.dumps(signal_data.get("news_signal", {})),
                json.dumps(signal_data.get("onchain_signal", {})),
                json.dumps(signal_data.get("volume_signal", {})),
                signal_data.get("price"),
                signal_data.get("market_regime"),
                signal_data.get("btc_dominance"),
                signal_data.get("fear_greed_index"),
            ))

        return signal_id

    def mark_executed(self, signal_id: str, reason: str = ""):
        """Mark a signal as executed (trade opened)."""
        with self._get_conn() as conn:
            conn.execute(
                "UPDATE signals SET executed=1, execution_reason=? WHERE signal_id=?",
                (reason, signal_id)
            )

    def record_outcome(self, signal_id: str, outcome: str, pnl_pct: float):
        """Record the outcome of an executed signal."""
        with self._get_conn() as conn:
            conn.execute("""
                UPDATE signals SET
                    outcome=?, outcome_pnl_pct=?, outcome_recorded_at=?
                WHERE signal_id=?
            """, (outcome, pnl_pct, datetime.utcnow().isoformat(), signal_id))

    def get_signal_accuracy(self, symbol: str = None, days: int = 30) -> Dict:
        """Get signal accuracy statistics."""
        with self._get_conn() as conn:
            query = """
                SELECT final_signal, outcome, outcome_pnl_pct
                FROM signals
                WHERE executed=1 AND outcome IS NOT NULL
            """
            params = []
            if symbol:
                query += " AND symbol=?"
                params.append(symbol)

            rows = conn.execute(query, params).fetchall()

        if not rows:
            return {"accuracy": 0, "total": 0}

        total = len(rows)
        correct = sum(1 for r in rows if r[2] and r[2] > 0)

        return {
            "total": total,
            "correct": correct,
            "accuracy": round(correct / total, 4) if total else 0,
            "avg_pnl_pct": round(
                sum(r[2] for r in rows if r[2] is not None) / total, 4
            ) if total else 0,
        }

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
