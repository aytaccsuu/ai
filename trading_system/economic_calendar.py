import requests
import logging
from datetime import datetime, timedelta
import json
import time
import sqlite3
import os

try:
    from db_utils import get_db_connection
except ImportError:
    def get_db_connection():
        base_dir = os.path.dirname(os.path.abspath(__file__))
        db_path = os.path.join(base_dir, "data", "trading_autonomous.db")
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        conn = sqlite3.connect(db_path, timeout=30)
        conn.row_factory = sqlite3.Row
        return conn

logger = logging.getLogger(__name__)

class EconomicCalendar:
    """Ekonomik Takvim - ForexFactory (birincil) + Investing.com (ikincil)"""

    def __init__(self):
        # ForexFactory JSON API - birincil ve güvenilir kaynak
        self.ff_url_thisweek = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"
        self.ff_url_nextweek = "https://nfs.faireconomy.media/ff_calendar_nextweek.json"
        # Investing.com URL (referans / bilgi amaçlı)
        self.investing_url = "https://tr.investing.com/economic-calendar"

        self.critical_events = [
            "FOMC", "Federal Funds Rate", "Fed Funds Rate", "CPI", "Core CPI",
            "Non-Farm", "NFP", "Unemployment Rate", "GDP", "Powell",
            "Inflation", "Interest Rate", "Faiz", "TÜFE", "İşsizlik",
            "Core PCE", "PPI", "Retail Sales"
        ]
        self.cache_duration = 3600 * 2  # 2 saat cache
        self.cached_events = []
        self.last_update = None
        self.setup_database()

    def setup_database(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS economic_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT,
                    event_date TEXT,
                    impact TEXT,
                    currency TEXT,
                    actual TEXT,
                    forecast TEXT,
                    previous TEXT,
                    source TEXT,
                    created_at TEXT,
                    UNIQUE(title, event_date)
                )
            """)
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"Takvim DB hatası: {e}")

    def fetch_calendar(self, force=False):
        """Takvimi getir - ForexFactory birincil kaynak"""
        now = datetime.now()
        if not force and self.last_update and (now - self.last_update).total_seconds() < self.cache_duration:
            if self.cached_events:
                return self.cached_events
            return self.get_stored_events()

        logger.info("📅 Ekonomik takvim güncelleniyor (ForexFactory)...")
        events = self._fetch_forexfactory()

        if not events:
            logger.warning("⚠️ ForexFactory başarısız, DB'den yükleniyor...")
            events = self.get_stored_events()

        if events:
            self.save_events_to_db(events)
            self.last_update = now
            self.cached_events = events
            logger.info(f"✅ {len(events)} ekonomik olay yüklendi")
            return events

        return []

    def _fetch_forexfactory(self):
        """ForexFactory JSON API - bu hafta + gelecek hafta"""
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/json',
        }
        all_events = []

        for url in [self.ff_url_thisweek, self.ff_url_nextweek]:
            try:
                r = requests.get(url, headers=headers, timeout=12)
                if r.status_code != 200:
                    continue
                data = r.json()

                for ev in data:
                    country = ev.get('country', '')
                    impact = ev.get('impact', '')

                    # USD, EUR, GBP - High ve Medium impact
                    if country not in ['USD', 'EUR', 'GBP', 'JPY']:
                        continue
                    if impact not in ['High', 'Medium']:
                        continue

                    # Tarihi parse et
                    raw_date = ev.get('date', '')
                    try:
                        # ForexFactory: "2026-02-15T08:30:00-05:00"
                        if 'T' in raw_date:
                            # UTC'ye çevir (EST offset kaldır)
                            from datetime import timezone
                            import re
                            # offset'i bul
                            match = re.search(r'([+-]\d{2}:\d{2})$', raw_date)
                            if match:
                                offset_str = match.group(1)
                                sign = 1 if offset_str[0] == '+' else -1
                                h, m = map(int, offset_str[1:].split(':'))
                                offset_minutes = sign * (h * 60 + m)
                                base = raw_date[:19]
                                dt = datetime.fromisoformat(base)
                                # Türkiye saatine çevir (UTC+3)
                                dt_utc = dt - timedelta(minutes=offset_minutes)
                                dt_tr = dt_utc + timedelta(hours=3)
                                date_iso = dt_tr.isoformat()
                            else:
                                date_iso = raw_date[:19]
                        else:
                            date_iso = raw_date
                    except:
                        date_iso = raw_date

                    title = ev.get('title', '')
                    all_events.append({
                        'title': title,
                        'date': date_iso,
                        'impact': impact,
                        'currency': country,
                        'actual': ev.get('actual', ''),
                        'forecast': ev.get('forecast', ''),
                        'previous': ev.get('previous', ''),
                        'source': 'ForexFactory'
                    })

            except Exception as e:
                logger.error(f"ForexFactory fetch hatası ({url}): {e}")
                continue

        # Tarihe göre sırala
        all_events.sort(key=lambda x: x.get('date', ''))
        return all_events

    def save_events_to_db(self, events):
        """Verileri DB'ye kaydet"""
        if not events:
            return
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            saved = 0
            for ev in events:
                try:
                    cursor.execute("""
                        INSERT OR REPLACE INTO economic_events
                        (title, event_date, impact, currency, actual, forecast, previous, source, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        ev['title'], ev['date'], ev['impact'], ev['currency'],
                        ev.get('actual', ''), ev.get('forecast', ''),
                        ev.get('previous', ''), ev['source'],
                        datetime.now().isoformat()
                    ))
                    saved += 1
                except Exception as row_e:
                    logger.debug(f"Row save: {row_e}")
            conn.commit()
            conn.close()
            logger.info(f"✅ {saved} ekonomik olay DB'ye kaydedildi")
        except Exception as e:
            logger.error(f"Takvim DB kayıt hatası: {e}")

    def get_stored_events(self):
        """DB'den bu hafta + gelecek haftanın olaylarını getir"""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            today = datetime.now().strftime('%Y-%m-%d')
            next_week = (datetime.now() + timedelta(days=14)).strftime('%Y-%m-%d')
            cursor.execute("""
                SELECT title, event_date as date, impact, currency,
                       actual, forecast, previous, source
                FROM economic_events
                WHERE event_date >= ? AND event_date <= ?
                ORDER BY event_date ASC
            """, (today, next_week + 'T23:59:59'))
            rows = cursor.fetchall()
            conn.close()
            return [dict(r) for r in rows]
        except:
            return []

    def get_upcoming_high_impact(self, hours=24):
        """Yaklaşan yüksek etkili olayları getir"""
        events = self.cached_events or self.get_stored_events()
        now = datetime.now()
        cutoff = now + timedelta(hours=hours)
        upcoming = []
        for ev in events:
            if ev.get('impact') != 'High':
                continue
            try:
                dt = datetime.fromisoformat(str(ev['date'])[:19])
                if now <= dt <= cutoff:
                    upcoming.append(ev)
            except:
                continue
        return upcoming

    def check_safe_mode(self) -> dict:
        """Kritik olaylara göre güvenli mod - al/sat'ı durdur"""
        events = self.fetch_calendar()
        if not events:
            return {'is_safe': True, 'reason': 'Takvim verisi yok'}

        now = datetime.now()
        for ev in events:
            if ev.get('impact') != 'High':
                continue
            try:
                dt = datetime.fromisoformat(str(ev['date'])[:19])
                diff_min = (dt - now).total_seconds() / 60

                # Olaydan 45 dk önce ve 30 dk sonra güvensiz
                if -30 < diff_min < 45:
                    return {
                        'is_safe': False,
                        'reason': f"{ev['currency']} {ev['title']} ({int(abs(diff_min))}dk)"
                    }
            except:
                continue

        return {'is_safe': True, 'reason': 'Piyasa sakin'}

    def get_summary(self):
        """Özet istatistik"""
        events = self.cached_events or self.get_stored_events()
        high = [e for e in events if e.get('impact') == 'High']
        medium = [e for e in events if e.get('impact') == 'Medium']
        return {
            'total': len(events),
            'high_impact': len(high),
            'medium_impact': len(medium),
            'source': 'ForexFactory',
            'last_update': self.last_update.isoformat() if self.last_update else None,
            'next_high': high[0] if high else None
        }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO,
                        format='%(asctime)s %(levelname)s %(message)s')
    cal = EconomicCalendar()
    events = cal.fetch_calendar(force=True)
    print(f"\nToplam olay: {len(events)}")
    print(f"Güvenli Mod: {cal.check_safe_mode()}")
    print(f"\nBu hafta High+Medium olaylar:")
    for e in events[:15]:
        print(f"  [{e['impact']:6}] {e['currency']} | {e['date'][:16]} | {e['title']}")
        if e.get('forecast'): print(f"           Beklenti: {e['forecast']} | Önceki: {e.get('previous','')}")
