"""
Veritabanı Yönetim Sistemi
PostgreSQL ile tüm verilerin kaydedilmesi
"""

import psycopg2
from psycopg2.extras import RealDictCursor, execute_values
from psycopg2.pool import SimpleConnectionPool
from contextlib import contextmanager
from typing import Dict, List, Optional, Any
from datetime import datetime, date
import json
import logging
import os

logger = logging.getLogger(__name__)


class DatabaseManager:
    """
    PostgreSQL veritabanı yöneticisi
    """

    def __init__(self, db_config: Optional[Dict] = None):
        """
        Args:
            db_config: Veritabanı yapılandırması
                {
                    'host': 'localhost',
                    'port': 5432,
                    'database': 'trading_db',
                    'user': 'postgres',
                    'password': 'password'
                }
        """
        if db_config is None:
            # .env'den oku
            db_url = os.getenv('DATABASE_URL')
            if db_url:
                # DATABASE_URL parse et
                self.db_config = self._parse_db_url(db_url)
            else:
                # Varsayılan default config
                self.db_config = {
                    'host': os.getenv('DB_HOST', 'localhost'),
                    'port': int(os.getenv('DB_PORT', '5432')),
                    'database': os.getenv('DB_NAME', 'trading_db'),
                    'user': os.getenv('DB_USER', 'postgres'),
                    'password': os.getenv('DB_PASSWORD', 'postgres')
                }
        else:
            self.db_config = db_config

        # Connection pool
        try:
            self.pool = SimpleConnectionPool(
                minconn=1,
                maxconn=10,
                **self.db_config
            )
            logger.info("Veritabanı bağlantı havuzu oluşturuldu")
        except Exception as e:
            logger.error(f"Veritabanı bağlantı hatası: {e}")
            self.pool = None

    def _parse_db_url(self, url: str) -> Dict:
        """DATABASE_URL'yi parse et"""
        # postgresql://user:password@host:port/database
        from urllib.parse import urlparse
        result = urlparse(url)
        return {
            'host': result.hostname,
            'port': result.port or 5432,
            'database': result.path[1:],
            'user': result.username,
            'password': result.password
        }

    @contextmanager
    def get_connection(self):
        """Bağlantı havuzundan bağlantı al"""
        if self.pool is None:
            raise Exception("Veritabanı bağlantı havuzu mevcut değil")

        conn = self.pool.getconn()
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Veritabanı hatası: {e}")
            raise
        finally:
            self.pool.putconn(conn)

    def init_database(self, schema_file: str = 'database/schema.sql'):
        """Veritabanını başlat (tabloları oluştur)"""
        try:
            with open(schema_file, 'r', encoding='utf-8') as f:
                schema_sql = f.read()

            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(schema_sql)

            logger.info("Veritabanı şeması başarıyla oluşturuldu")
            return True

        except Exception as e:
            logger.error(f"Veritabanı başlatma hatası: {e}")
            return False

    # ========== SEMBOL İŞLEMLERİ ==========

    def kaydet_sembol(self, sembol: str, base_asset: str, quote_asset: str) -> Optional[int]:
        """Sembol kaydet veya güncelle"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        INSERT INTO semboller (sembol, base_asset, quote_asset)
                        VALUES (%s, %s, %s)
                        ON CONFLICT (sembol) DO UPDATE SET
                            son_guncelleme = CURRENT_TIMESTAMP
                        RETURNING id
                    """, (sembol, base_asset, quote_asset))

                    return cur.fetchone()[0]

        except Exception as e:
            logger.error(f"Sembol kaydetme hatası: {e}")
            return None

    def guncelle_sembol_istatistikleri(
        self,
        sembol: str,
        hacim_24h: float,
        fiyat_degisim_24h: float
    ) -> bool:
        """Sembol 24h istatistiklerini güncelle"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        UPDATE semboller
                        SET hacim_24h = %s,
                            fiyat_degisim_24h = %s,
                            son_guncelleme = CURRENT_TIMESTAMP
                        WHERE sembol = %s
                    """, (hacim_24h, fiyat_degisim_24h, sembol))

            return True

        except Exception as e:
            logger.error(f"Sembol istatistik güncelleme hatası: {e}")
            return False

    def al_aktif_semboller(self, limit: Optional[int] = None) -> List[Dict]:
        """Aktif sembolleri getir (hacme göre sıralı)"""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    query = """
                        SELECT *
                        FROM semboller
                        WHERE aktif = true
                        ORDER BY hacim_24h DESC NULLS LAST
                    """
                    if limit:
                        query += f" LIMIT {limit}"

                    cur.execute(query)
                    return cur.fetchall()

        except Exception as e:
            logger.error(f"Sembol getirme hatası: {e}")
            return []

    # ========== MARKET VERİLERİ ==========

    def kaydet_market_verisi(
        self,
        sembol_id: int,
        zaman: datetime,
        acilis: float,
        yuksek: float,
        dusuk: float,
        kapanis: float,
        hacim: float,
        zaman_dilimi: str = '1h'
    ) -> bool:
        """Market verisini kaydet"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        INSERT INTO market_verileri
                        (sembol_id, zaman, acilis, yuksek, dusuk, kapanis, hacim, zaman_dilimi)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (sembol_id, zaman, zaman_dilimi) DO NOTHING
                    """, (sembol_id, zaman, acilis, yuksek, dusuk, kapanis, hacim, zaman_dilimi))

            return True

        except Exception as e:
            logger.error(f"Market verisi kaydetme hatası: {e}")
            return False

    def al_market_verileri(
        self,
        sembol_id: int,
        baslangic: Optional[datetime] = None,
        bitis: Optional[datetime] = None,
        limit: int = 200
    ) -> List[Dict]:
        """Market verilerini getir"""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    query = "SELECT * FROM market_verileri WHERE sembol_id = %s"
                    params = [sembol_id]

                    if baslangic:
                        query += " AND zaman >= %s"
                        params.append(baslangic)

                    if bitis:
                        query += " AND zaman <= %s"
                        params.append(bitis)

                    query += " ORDER BY zaman DESC LIMIT %s"
                    params.append(limit)

                    cur.execute(query, params)
                    return cur.fetchall()

        except Exception as e:
            logger.error(f"Market verisi getirme hatası: {e}")
            return []

    # ========== TEKNİK GÖSTERGELER ==========

    def kaydet_teknik_gostergeler(
        self,
        sembol_id: int,
        zaman: datetime,
        gostergeler: Dict
    ) -> bool:
        """Teknik göstergeleri kaydet"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        INSERT INTO teknik_gostergeler
                        (sembol_id, zaman, rsi, macd, macd_signal, macd_diff,
                         ema_20, ema_50, ema_200, bollinger_ust, bollinger_orta,
                         bollinger_alt, atr, atr_pct, hacim_ma)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (sembol_id, zaman) DO UPDATE SET
                            rsi = EXCLUDED.rsi,
                            macd = EXCLUDED.macd,
                            macd_signal = EXCLUDED.macd_signal,
                            macd_diff = EXCLUDED.macd_diff,
                            ema_20 = EXCLUDED.ema_20,
                            ema_50 = EXCLUDED.ema_50,
                            ema_200 = EXCLUDED.ema_200,
                            atr_pct = EXCLUDED.atr_pct
                    """, (
                        sembol_id, zaman,
                        gostergeler.get('rsi'),
                        gostergeler.get('macd'),
                        gostergeler.get('macd_signal'),
                        gostergeler.get('macd_diff'),
                        gostergeler.get('ema_20'),
                        gostergeler.get('ema_50'),
                        gostergeler.get('ema_200'),
                        gostergeler.get('bollinger_ust'),
                        gostergeler.get('bollinger_orta'),
                        gostergeler.get('bollinger_alt'),
                        gostergeler.get('atr'),
                        gostergeler.get('atr_pct'),
                        gostergeler.get('hacim_ma')
                    ))

            return True

        except Exception as e:
            logger.error(f"Teknik gösterge kaydetme hatası: {e}")
            return False

    # ========== AI SİNYALLER VE KARARLAR ==========

    def kaydet_ai_sinyal(
        self,
        sembol_id: int,
        teknik_sinyal: str,
        teknik_guven: float,
        final_sinyal: str,
        final_guven: float,
        ai_aciklama: str,
        detaylar: Optional[Dict] = None
    ) -> Optional[int]:
        """AI sinyalini kaydet"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        INSERT INTO ai_sinyaller
                        (sembol_id, teknik_sinyal, teknik_guven, final_sinyal,
                         final_guven, ai_aciklama, teknik_detay)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        RETURNING id
                    """, (
                        sembol_id, teknik_sinyal, teknik_guven,
                        final_sinyal, final_guven, ai_aciklama,
                        json.dumps(detaylar) if detaylar else None
                    ))

                    return cur.fetchone()[0]

        except Exception as e:
            logger.error(f"AI sinyal kaydetme hatası: {e}")
            return None

    def kaydet_ai_karar(
        self,
        sinyal_id: int,
        sembol_id: int,
        aksiyon: str,
        guven: float,
        guncel_fiyat: float,
        karar_nedeni: str,
        stop_loss: Optional[float] = None,
        take_profit_1: Optional[float] = None,
        pozisyon_boyutu_pct: Optional[float] = None,
        kullanilan_veriler: Optional[Dict] = None
    ) -> Optional[int]:
        """AI kararını kaydet"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        INSERT INTO ai_kararlar
                        (sinyal_id, sembol_id, aksiyon, guven, guncel_fiyat,
                         stop_loss, take_profit_1, pozisyon_boyutu_pct,
                         karar_nedeni, kullanilan_veriler)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        RETURNING id
                    """, (
                        sinyal_id, sembol_id, aksiyon, guven, guncel_fiyat,
                        stop_loss, take_profit_1, pozisyon_boyutu_pct,
                        karar_nedeni,
                        json.dumps(kullanilan_veriler) if kullanilan_veriler else None
                    ))

                    return cur.fetchone()[0]

        except Exception as e:
            logger.error(f"AI karar kaydetme hatası: {e}")
            return None

    # ========== PERFORMANS ANALİZİ ==========

    def al_gecmis_performans(
        self,
        sembol_id: Optional[int] = None,
        gun_sayisi: int = 30
    ) -> Dict:
        """Geçmiş performans verilerini al (AI'nin öğrenmesi için)"""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    # Son N günün performansı
                    query = """
                        SELECT
                            DATE(kapanma_zamani) as tarih,
                            COUNT(*) as toplam_islem,
                            AVG(CASE WHEN kazanan THEN 1.0 ELSE 0.0 END) as kazanma_orani,
                            SUM(net_kar_zarar) as gunluk_kar_zarar,
                            AVG(kar_zarar_pct) as ortalama_kar_zarar_pct
                        FROM tamamlanan_islemler
                        WHERE kapanma_zamani >= CURRENT_DATE - INTERVAL '%s days'
                    """

                    params = [gun_sayisi]

                    if sembol_id:
                        query += " AND sembol_id = %s"
                        params.append(sembol_id)

                    query += " GROUP BY DATE(kapanma_zamani) ORDER BY tarih DESC"

                    cur.execute(query, params)
                    return {
                        'gunluk_performans': cur.fetchall()
                    }

        except Exception as e:
            logger.error(f"Geçmiş performans alma hatası: {e}")
            return {}

    def al_benzer_durumlar(
        self,
        sembol_id: int,
        rsi: float,
        macd_diff: float,
        volatilite: str,
        limit: int = 10
    ) -> List[Dict]:
        """
        Benzer piyasa koşullarındaki geçmiş kararları getir
        AI'nin geçmişten öğrenmesi için
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    # Benzer teknik gösterge değerlerine sahip geçmiş kararlar
                    cur.execute("""
                        SELECT
                            k.aksiyon,
                            k.guven,
                            k.karar_nedeni,
                            t.islem_tipi,
                            t.durum,
                            COALESCE(ti.kazanan, false) as basarili
                        FROM ai_kararlar k
                        LEFT JOIN islemler t ON k.id = t.karar_id
                        LEFT JOIN tamamlanan_islemler ti ON t.id = ti.pozisyon_id
                        WHERE k.sembol_id = %s
                        AND k.volatilite_durumu = %s
                        AND ABS(k.kullanilan_veriler->>'rsi'::text - %s::text) < 10
                        ORDER BY k.zaman DESC
                        LIMIT %s
                    """, (sembol_id, volatilite, str(rsi), limit))

                    return cur.fetchall()

        except Exception as e:
            logger.error(f"Benzer durum alma hatası: {e}")
            return []

    # ========== İSTATİSTİKLER ==========

    def al_genel_istatistikler(self) -> Dict:
        """Genel sistem istatistiklerini al"""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    # Toplam istatistikler
                    cur.execute("""
                        SELECT
                            COUNT(*) as toplam_islem,
                            SUM(CASE WHEN kazanan THEN 1 ELSE 0 END) as kazanan_islem,
                            AVG(CASE WHEN kazanan THEN 1.0 ELSE 0.0 END) * 100 as kazanma_orani,
                            SUM(net_kar_zarar) as toplam_kar_zarar,
                            AVG(net_kar_zarar) as ortalama_kar_zarar,
                            MAX(net_kar_zarar) as en_yuksek_kazanc,
                            MIN(net_kar_zarar) as en_buyuk_kayip
                        FROM tamamlanan_islemler
                    """)

                    return dict(cur.fetchone())

        except Exception as e:
            logger.error(f"İstatistik alma hatası: {e}")
            return {}

    def close(self):
        """Bağlantı havuzunu kapat"""
        if self.pool:
            self.pool.closeall()
            logger.info("Veritabanı bağlantı havuzu kapatıldı")


# Singleton instance
_db_instance = None


def get_db() -> DatabaseManager:
    """Global veritabanı instance'ını al"""
    global _db_instance
    if _db_instance is None:
        _db_instance = DatabaseManager()
    return _db_instance
