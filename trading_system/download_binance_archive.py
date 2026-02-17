import ccxt
import pandas as pd
import sqlite3
import time
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ArchiveDownloader")

def download_binance_history():
    exchange = ccxt.binance()
    conn = sqlite3.connect('data/trading.db')
    
    # Tabloyu oluştur
    conn.execute('''CREATE TABLE IF NOT EXISTS historical_prices 
                   (symbol TEXT, timestamp DATETIME, open REAL, high REAL, low REAL, close REAL, volume REAL, 
                   PRIMARY KEY(symbol, timestamp))''')

    # En yüksek hacimli coinleri al
    markets = exchange.load_markets()
    symbols = [s for s in markets if s.endswith('/USDT') and markets[s]['active']][:100]
    
    logger.info(f"🚀 {len(symbols)} coin için geçmiş veriler indiriliyor...")

    for symbol in symbols:
        try:
            db_symbol = symbol.replace('/', '')
            logger.info(f"📥 {symbol} indiriliyor...")
            
            # Son 2 yılın verisini gün bazında çek (Agresif öğrenme için yeterli)
            # Daha fazlası için '1d' yerine '1h' veya limit arttırılabilir
            since = exchange.parse8601('2022-01-01T00:00:00Z')
            all_ohlcv = []
            
            while since < exchange.milliseconds():
                ohlcv = exchange.fetch_ohlcv(symbol, '1d', since, limit=1000)
                if not ohlcv: break
                all_ohlcv.extend(ohlcv)
                since = ohlcv[-1][0] + 86400000 # Bir sonraki gün
                time.sleep(exchange.rateLimit / 1000)
            
            df = pd.DataFrame(all_ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df['symbol'] = db_symbol
            
            df.to_sql('historical_prices', conn, if_exists='append', index=False)
            logger.info(f"✅ {symbol} tamamlandı. {len(df)} bar eklendi.")
            
        except Exception as e:
            logger.error(f"❌ {symbol} hatası: {e}")
            continue

    conn.close()
    logger.info("🎯 Tüm arşiv verileri veritabanına işlendi.")

if __name__ == "__main__":
    download_binance_history()
