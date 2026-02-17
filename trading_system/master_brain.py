import time
import logging
from datetime import datetime
import sys
import io
import os
from db_utils import get_db_connection

# Modüllerden sınıfları içe aktar (Single Process Architecture)
from binance_live_trader import BinanceLiveTrader
from news_analyzer import GlobalNewsAnalyzer

# Logs klasörünü oluştur
if not os.path.exists('logs'):
    os.makedirs('logs')

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("MasterBrain")

try:
    from telegram_notifier import TelegramNotifier
except:
    TelegramNotifier = None

class MasterBrain:
    def __init__(self):
        self.cycle_count = 0
        self.notifier = TelegramNotifier() if TelegramNotifier else None
        
        # Alt sistemleri başlat (Tek bir işlem içinde)
        logger.info("🔧 Alt sistemler başlatılıyor...")
        # Veritabanı yolunu açıkça belirtiyoruz
        self.db_path = "data/trading_autonomous.db"
        
        self.news_analyzer = GlobalNewsAnalyzer() # db_utils varsayılanı kullanır
        self.trader = BinanceLiveTrader(db_path=self.db_path, initial_balance=1000)
        
    def init_database(self):
        """Tüm tabloların varlığından emin ol"""
        logger.info("🗄️ Veritabanı tabloları kontrol ediliyor...")
        try:
            conn = get_db_connection(self.db_path)
            cursor = conn.cursor()
            
            # System Events
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS system_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT,
                    message TEXT,
                    severity TEXT,
                    created_at TIMESTAMP
                )
            """)
            
            # Diğer tablolar (LiveTrader zaten kendi setup'ını yapıyor ama garanti olsun)
            self.trader.setup_database()
            
            conn.commit()
            conn.close()
            logger.info("✅ Veritabanı hazır.")
        except Exception as e:
            logger.error(f"❌ DB Hatası: {e}")

    def start_autonomous_loop(self):
        logger.info("🧠 MASTER BRAIN AKTİF - Single Process Modu")
        self.init_database()
        
        if self.notifier:
            self.notifier.send_message("🧠 *Master Brain* başlatıldı! (Single Process + Cloud/Local Hybrid AI)")

        while True:
            self.cycle_count += 1
            logger.info(f"\n{'='*20} DÖNGÜ #{self.cycle_count} {'='*20}")
            
            try:
                # 1. Haber Analizi
                logger.info("📰 Haber Analizi Çalıştırılıyor...")
                self.news_analyzer.run_cycle()
                
                time.sleep(1)
                
                # 2. Canlı Trading
                logger.info("📈 Trading Döngüsü Çalıştırılıyor...")
                self.trader.run_cycle()
                
            except Exception as e:
                logger.error(f"⚠️ Döngü Hatası: {e}")
                if self.notifier:
                    self.notifier.send_error_notification(f"Döngü hatası: {e}")
            
            logger.info("⏳ Bir sonraki döngü için 30 saniye bekleniyor...")
            time.sleep(30)

if __name__ == "__main__":
    if sys.platform == "win32":
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
        
    brain = MasterBrain()
    brain.start_autonomous_loop()
