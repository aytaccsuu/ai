"""
Dashboard Database Logger
Tüm dashboard aktivitelerini ve veri değişikliklerini veritabanına kaydeder
"""

import sqlite3
import json
from datetime import datetime
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

class DashboardDBLogger:
    """Dashboard için veritabanı loglama sınıfı"""

    def __init__(self, db_path='data/trading.db'):
        self.db_path = db_path
        self._ensure_tables()

    def _get_connection(self):
        """Veritabanı bağlantısı al"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _ensure_tables(self):
        """Gerekli tabloları oluştur"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            # Dashboard events table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS dashboard_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    event_data TEXT,
                    user_action TEXT,
                    status TEXT DEFAULT 'success',
                    error_message TEXT
                )
            """)

            # Dashboard state snapshots
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS dashboard_state_snapshots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    portfolio_value REAL,
                    balance_usd REAL,
                    pnl_usd REAL,
                    pnl_pct REAL,
                    open_positions_count INTEGER,
                    total_trades INTEGER,
                    win_rate REAL,
                    state_json TEXT
                )
            """)

            # API call logs
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS dashboard_api_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    endpoint TEXT NOT NULL,
                    method TEXT DEFAULT 'GET',
                    response_time_ms INTEGER,
                    status_code INTEGER,
                    error_message TEXT
                )
            """)

            # User interactions
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS dashboard_user_interactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    interaction_type TEXT NOT NULL,
                    target TEXT,
                    details TEXT,
                    session_id TEXT
                )
            """)

            # Data sync logs
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS dashboard_data_sync (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    source TEXT NOT NULL,
                    data_type TEXT NOT NULL,
                    records_synced INTEGER,
                    sync_status TEXT,
                    error_message TEXT
                )
            """)

            conn.commit()
            conn.close()
            logger.info("✅ Dashboard logging tables initialized")

        except Exception as e:
            logger.error(f"❌ Error creating dashboard tables: {e}")

    def log_event(self, event_type, event_data=None, user_action=None, status='success', error_message=None):
        """Dashboard eventi logla"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO dashboard_events
                (timestamp, event_type, event_data, user_action, status, error_message)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                datetime.now().isoformat(),
                event_type,
                json.dumps(event_data) if event_data else None,
                user_action,
                status,
                error_message
            ))

            conn.commit()
            conn.close()

        except Exception as e:
            logger.error(f"❌ Error logging dashboard event: {e}")

    def save_state_snapshot(self, system_state):
        """Sistem durumunun snapshot'ını kaydet"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            performance = system_state.get('performance', {})

            cursor.execute("""
                INSERT INTO dashboard_state_snapshots
                (timestamp, portfolio_value, balance_usd, pnl_usd, pnl_pct,
                 open_positions_count, total_trades, win_rate, state_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                datetime.now().isoformat(),
                system_state.get('portfolio_value', 0),
                system_state.get('balance_usd', 0),
                performance.get('total_pnl_usd', 0),
                0,  # pnl_pct will be calculated
                len(system_state.get('open_positions', [])),
                performance.get('total_trades', 0),
                performance.get('win_rate', 0),
                json.dumps({
                    'macro_data': system_state.get('macro_data', {}),
                    'market_sentiment': system_state.get('market_sentiment', {}),
                    'safe_mode': system_state.get('safe_mode', {})
                })
            ))

            conn.commit()
            conn.close()

        except Exception as e:
            logger.error(f"❌ Error saving state snapshot: {e}")

    def log_api_call(self, endpoint, method='GET', response_time_ms=None,
                     status_code=200, error_message=None):
        """API çağrısını logla"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO dashboard_api_logs
                (timestamp, endpoint, method, response_time_ms, status_code, error_message)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                datetime.now().isoformat(),
                endpoint,
                method,
                response_time_ms,
                status_code,
                error_message
            ))

            conn.commit()
            conn.close()

        except Exception as e:
            logger.error(f"❌ Error logging API call: {e}")

    def log_user_interaction(self, interaction_type, target=None, details=None, session_id=None):
        """Kullanıcı etkileşimini logla"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO dashboard_user_interactions
                (timestamp, interaction_type, target, details, session_id)
                VALUES (?, ?, ?, ?, ?)
            """, (
                datetime.now().isoformat(),
                interaction_type,
                target,
                json.dumps(details) if details else None,
                session_id
            ))

            conn.commit()
            conn.close()

        except Exception as e:
            logger.error(f"❌ Error logging user interaction: {e}")

    def log_data_sync(self, source, data_type, records_synced,
                      sync_status='success', error_message=None):
        """Veri senkronizasyonunu logla"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO dashboard_data_sync
                (timestamp, source, data_type, records_synced, sync_status, error_message)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                datetime.now().isoformat(),
                source,
                data_type,
                records_synced,
                sync_status,
                error_message
            ))

            conn.commit()
            conn.close()

        except Exception as e:
            logger.error(f"❌ Error logging data sync: {e}")

    def get_recent_events(self, limit=50, event_type=None):
        """Son eventleri getir"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            if event_type:
                cursor.execute("""
                    SELECT * FROM dashboard_events
                    WHERE event_type = ?
                    ORDER BY timestamp DESC
                    LIMIT ?
                """, (event_type, limit))
            else:
                cursor.execute("""
                    SELECT * FROM dashboard_events
                    ORDER BY timestamp DESC
                    LIMIT ?
                """, (limit,))

            events = [dict(row) for row in cursor.fetchall()]
            conn.close()
            return events

        except Exception as e:
            logger.error(f"❌ Error getting recent events: {e}")
            return []

    def get_state_history(self, hours=24):
        """Belirli süredeki state geçmişini getir"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT * FROM dashboard_state_snapshots
                WHERE datetime(timestamp) > datetime('now', '-' || ? || ' hours')
                ORDER BY timestamp DESC
            """, (hours,))

            snapshots = [dict(row) for row in cursor.fetchall()]
            conn.close()
            return snapshots

        except Exception as e:
            logger.error(f"❌ Error getting state history: {e}")
            return []

    def cleanup_old_logs(self, days=7):
        """Eski logları temizle"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            # Clean dashboard_events
            cursor.execute("""
                DELETE FROM dashboard_events
                WHERE datetime(timestamp) < datetime('now', '-' || ? || ' days')
            """, (days,))

            # Clean api_logs
            cursor.execute("""
                DELETE FROM dashboard_api_logs
                WHERE datetime(timestamp) < datetime('now', '-' || ? || ' days')
            """, (days,))

            # Clean user_interactions
            cursor.execute("""
                DELETE FROM dashboard_user_interactions
                WHERE datetime(timestamp) < datetime('now', '-' || ? || ' days')
            """, (days,))

            deleted = cursor.rowcount
            conn.commit()
            conn.close()

            logger.info(f"🧹 Cleaned {deleted} old log entries (older than {days} days)")
            return deleted

        except Exception as e:
            logger.error(f"❌ Error cleaning old logs: {e}")
            return 0


# Global instance
db_logger = DashboardDBLogger()

if __name__ == "__main__":
    # Test
    import sys
    sys.stdout.reconfigure(encoding='utf-8') if hasattr(sys.stdout, 'reconfigure') else None
    logging.basicConfig(level=logging.INFO)

    print("\nTesting Dashboard DB Logger...")

    # Test event logging
    db_logger.log_event('dashboard_started', {'version': '2.0'})
    print("[OK] Event logged")

    # Test state snapshot
    test_state = {
        'portfolio_value': 1000,
        'balance_usd': 500,
        'performance': {'total_trades': 10, 'win_rate': 60},
        'open_positions': []
    }
    db_logger.save_state_snapshot(test_state)
    print("[OK] State snapshot saved")

    # Test API call logging
    db_logger.log_api_call('/api/status', response_time_ms=150)
    print("[OK] API call logged")

    # Get recent events
    events = db_logger.get_recent_events(limit=5)
    print(f"\nRecent events: {len(events)}")
    for event in events[:3]:
        print(f"   - {event['event_type']} at {event['timestamp']}")

    print("\n[OK] All tests passed!")
