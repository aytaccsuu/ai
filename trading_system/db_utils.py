import sqlite3
import time
import logging
import random
import os

logger = logging.getLogger("DBUtils")

def get_db_connection(db_path=None, timeout=300):
    """
    Veritabanı bağlantısı al (Gelişmiş kilit yönetimi ve Exponential Backoff ile)
    """
    if db_path is None:
        # Absolutize path relative to script directory
        base_dir = os.path.dirname(os.path.abspath(__file__))
        db_path = os.path.join(base_dir, "data", "trading_autonomous.db")
    
    # Ensure directory exists
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    
    max_retries = 10
    base_delay = 1.0
    
    for attempt in range(max_retries):
        try:
            conn = sqlite3.connect(db_path, timeout=timeout)
            
            # Concurrency ve Performans ayarları
            conn.execute("PRAGMA journal_mode=WAL") # Write-Ahead Logging
            conn.execute("PRAGMA synchronous=NORMAL") # Performans için güvenli esneklik
            conn.execute("PRAGMA busy_timeout=30000") # 30 saniye boyunca denemeye devam et
            
            # Row factory ile sözlük yapısı desteği
            conn.row_factory = sqlite3.Row
            return conn
            
        except sqlite3.OperationalError as e:
            if "locked" in str(e).lower():
                delay = min(30, base_delay * (2 ** attempt)) + random.uniform(0, 1)
                logger.warning(f"⏳ Veritabanı kilitli, bekleniyor... ({attempt+1}/{max_retries}) - {delay:.2f}s sonra tekrar denenecek.")
                time.sleep(delay)
            else:
                logger.error(f"❌ Kritik DB Hatası: {e}")
                raise e
        except Exception as e:
            logger.error(f"❌ Beklenmeyen DB Hatası: {e}")
            raise e
            
    raise sqlite3.OperationalError(f"Veritabanı {max_retries} deneme ve toplam uzun süre sonunda açılamadı.")

def execute_query(query, params=(), is_select=False, db_path="data/trading_autonomous.db"):
    """Sorgu çalıştır ve güvenli bir şekilde kapat"""
    conn = None
    try:
        conn = get_db_connection(db_path)
        cursor = conn.cursor()
        cursor.execute(query, params)
        if is_select:
            return cursor.fetchall()
        conn.commit()
    except Exception as e:
        logger.error(f"Sorgu hatası: {e}")
        # Select değilse rollback dene
        if conn and not is_select:
            try:
                conn.rollback()
            except:
                pass
        raise e
    finally:
        if conn:
            try:
                conn.close()
            except:
                pass
