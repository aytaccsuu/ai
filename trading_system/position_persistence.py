"""
Position Persistence Module
Handles saving and loading open positions to/from database
"""

from db_utils import get_db_connection
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


def persist_open_positions(positions_data):
    """
    Save open positions to database
    positions_data: list of position dictionaries
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        for pos in positions_data:
            symbol = pos.get('symbol', '')

            # Check if position already exists in DB
            cursor.execute("""
                SELECT id FROM trades
                WHERE symbol = ? AND UPPER(status) = 'OPEN'
                LIMIT 1
            """, (symbol,))

            existing = cursor.fetchone()

            if existing:
                # Update existing position
                cursor.execute("""
                    UPDATE trades SET
                        side = ?,
                        entry_price = ?,
                        quantity = ?,
                        leverage = ?,
                        size_usd = ?,
                        stop_loss = ?,
                        take_profit = ?,
                        updated_at = ?
                    WHERE id = ?
                """, (
                    pos.get('side', 'BUY'),
                    pos.get('entry_price', 0),
                    pos.get('quantity', 0),
                    pos.get('leverage', 1),
                    pos.get('position_size_usd', 0),
                    pos.get('stop_loss', 0),
                    pos.get('take_profit', 0),
                    datetime.now().isoformat(),
                    existing[0]
                ))
                logger.debug(f"Updated position for {symbol}")
            else:
                # Insert new position
                cursor.execute("""
                    INSERT INTO trades (
                        symbol, side, entry_price, quantity, leverage,
                        size_usd, stop_loss, take_profit, status,
                        created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'OPEN', ?, ?)
                """, (
                    symbol,
                    pos.get('side', 'BUY'),
                    pos.get('entry_price', 0),
                    pos.get('quantity', 0),
                    pos.get('leverage', 1),
                    pos.get('position_size_usd', 0),
                    pos.get('stop_loss', 0),
                    pos.get('take_profit', 0),
                    datetime.now().isoformat(),
                    datetime.now().isoformat()
                ))
                logger.info(f"Persisted new position for {symbol}")

        conn.commit()
        conn.close()
        return True

    except Exception as e:
        logger.error(f"Error persisting positions: {e}")
        return False


def load_open_positions_from_db():
    """
    Load open positions from database
    Returns: list of position dictionaries
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT symbol, side, entry_price, quantity, leverage,
                   size_usd, stop_loss, take_profit, created_at
            FROM trades
            WHERE UPPER(status) = 'OPEN'
            ORDER BY created_at DESC
        """)

        positions = []
        for row in cursor.fetchall():
            positions.append({
                'symbol': row[0],
                'side': row[1],
                'entry_price': float(row[2] or 0),
                'quantity': float(row[3] or 0),
                'leverage': int(row[4] or 1),
                'size_usd': float(row[5] or 0),
                'stop_loss': float(row[6] or 0),
                'take_profit': float(row[7] or 0),
                'entry_time': row[8]
            })

        conn.close()
        logger.info(f"Loaded {len(positions)} open positions from DB")
        return positions

    except Exception as e:
        logger.error(f"Error loading positions from DB: {e}")
        return []
