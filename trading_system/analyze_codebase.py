"""
Codebase Analyzer - Tüm sistem yapısını analiz eder
"""

import os
import sqlite3
import json
from pathlib import Path
from datetime import datetime
import sys

def analyze_files():
    """Dosya yapısını analiz et"""
    print("\n" + "="*80)
    print("📁 DOSYA YAPISI ANALİZİ")
    print("="*80)

    py_files = list(Path('.').glob('*.py'))
    print(f"\n✅ Python dosyası: {len(py_files)}")

    # En büyük dosyalar
    large_files = []
    for f in py_files:
        size = f.stat().st_size
        lines = len(f.read_text(encoding='utf-8', errors='ignore').splitlines())
        if lines > 500:
            large_files.append((f.name, lines, size))

    large_files.sort(key=lambda x: x[1], reverse=True)

    print("\n⚠️  Büyük dosyalar (>500 satır):")
    for name, lines, size in large_files[:10]:
        print(f"   {name:40} {lines:6} satır  {size//1024:6} KB")

def analyze_database():
    """Veritabanını analiz et"""
    print("\n" + "="*80)
    print("🗄️  VERİTABANI ANALİZİ")
    print("="*80)

    db_path = 'data/trading.db'
    if not os.path.exists(db_path):
        print("\n❌ Veritabanı bulunamadı!")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Tabloları listele
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = cursor.fetchall()

    print(f"\n✅ Toplam {len(tables)} tablo bulundu:")

    for (table_name,) in tables:
        cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
        count = cursor.fetchone()[0]
        print(f"   {table_name:30} {count:10} kayıt")

    # Kritik kontroller
    print("\n🔍 KRİTİK KONTROLLER:")

    # Açık pozisyonlar var mı?
    cursor.execute("SELECT COUNT(*) FROM trades WHERE LOWER(status) = 'open'")
    open_trades = cursor.fetchone()[0]
    if open_trades > 0:
        print(f"   ⚠️  {open_trades} açık pozisyon bulundu")
    else:
        print("   ✅ Açık pozisyon yok")

    # Son trade ne zaman?
    try:
        cursor.execute("SELECT MAX(timestamp) FROM trades")
        last_trade = cursor.fetchone()[0]
        if last_trade:
            print(f"   ℹ️  Son trade: {last_trade}")
        else:
            print("   ⚠️  Hiç trade kaydı yok")
    except:
        print("   ❌ trades tablosu bulunamadı")

    # Dashboard event tabloları var mı?
    dashboard_tables = [t for (t,) in tables if 'dashboard' in t.lower()]
    if dashboard_tables:
        print(f"   ✅ Dashboard tabloları mevcut: {', '.join(dashboard_tables)}")
    else:
        print("   ❌ Dashboard log tabloları YOK - veri kaybı riski!")

    conn.close()

def analyze_json_files():
    """JSON dosyalarını analiz et"""
    print("\n" + "="*80)
    print("📄 JSON DOSYALARI ANALİZİ")
    print("="*80)

    json_files = [
        'logs/autonomous_stats.json',
        'logs/monitoring_state.json'
    ]

    for json_file in json_files:
        if os.path.exists(json_file):
            try:
                with open(json_file, 'r') as f:
                    data = json.load(f)

                # Dosya boyutu
                size = os.path.getsize(json_file)

                # Son güncelleme
                mtime = datetime.fromtimestamp(os.path.getmtime(json_file))
                time_diff = (datetime.now() - mtime).total_seconds()

                print(f"\n✅ {json_file}")
                print(f"   Boyut: {size//1024} KB")
                print(f"   Son güncelleme: {mtime.strftime('%Y-%m-%d %H:%M:%S')} ({int(time_diff)}s önce)")

                # İçerik analizi
                if 'autonomous_stats' in json_file:
                    keys = list(data.keys())
                    print(f"   Veriler: {', '.join(keys[:10])}")

                    if 'open_positions' in data:
                        pos_count = len(data['open_positions'])
                        if pos_count > 0:
                            print(f"   ⚠️  {pos_count} açık pozisyon (JSON'da)")
                        else:
                            print(f"   ✅ Açık pozisyon yok")

                    if 'news' in data:
                        news_count = len(data.get('news', []))
                        if news_count > 0:
                            print(f"   ✅ {news_count} haber bulundu")
                        else:
                            print(f"   ⚠️  Haber verisi boş!")

                    if 'macro_data' in data:
                        macro_keys = list(data.get('macro_data', {}).keys())
                        if macro_keys:
                            print(f"   ✅ Macro veriler: {', '.join(macro_keys[:5])}")
                        else:
                            print(f"   ⚠️  Macro verisi boş!")

            except Exception as e:
                print(f"\n❌ {json_file} okunamadı: {e}")
        else:
            print(f"\n❌ {json_file} bulunamadı")

def analyze_imports():
    """Import bağımlılıklarını analiz et"""
    print("\n" + "="*80)
    print("📦 BAĞIMLILIK ANALİZİ")
    print("="*80)

    dashboard_file = 'professional_dashboard_v2.py'
    if not os.path.exists(dashboard_file):
        print(f"\n❌ {dashboard_file} bulunamadı")
        return

    with open(dashboard_file, 'r', encoding='utf-8') as f:
        content = f.read()

    # Import'ları bul
    import_lines = [line.strip() for line in content.split('\n')
                    if line.strip().startswith(('import ', 'from '))]

    print(f"\n✅ Toplam {len(import_lines)} import bulundu")

    # Local imports
    local_imports = [line for line in import_lines
                     if not any(x in line for x in ['flask', 'requests', 'sqlite3', 'json', 'os', 'sys', 'time', 'datetime', 'threading'])]

    print(f"\n📌 Lokal modüller ({len(local_imports)}):")
    for imp in local_imports[:15]:
        print(f"   {imp}")

    # db_logger import var mı?
    if 'dashboard_db_logger' in content:
        print("\n✅ dashboard_db_logger import edilmiş")
    else:
        print("\n⚠️  dashboard_db_logger import edilmemiş - entegrasyon gerekli!")

def analyze_config():
    """Konfigürasyon dosyalarını analiz et"""
    print("\n" + "="*80)
    print("⚙️  KONFİGÜRASYON ANALİZİ")
    print("="*80)

    env_file = 'config/.env'
    if os.path.exists(env_file):
        with open(env_file, 'r') as f:
            lines = f.readlines()

        print(f"\n✅ .env dosyası bulundu ({len(lines)} satır)")

        # API key'leri kontrol et
        keys_to_check = ['BINANCE_API_KEY', 'CRYPTOPANIC_API_KEY', 'NEWSAPI_KEY', 'GROQ_API_KEY']

        for key in keys_to_check:
            found = any(key in line for line in lines)
            if found:
                # Değer var mı kontrol et
                for line in lines:
                    if key in line and '=' in line:
                        value = line.split('=')[1].strip()
                        if value and value not in ['', '""', "''", 'YOUR_KEY_HERE']:
                            print(f"   ✅ {key:30} ayarlanmış")
                        else:
                            print(f"   ⚠️  {key:30} BOŞ!")
                        break
            else:
                print(f"   ❌ {key:30} bulunamadı")
    else:
        print("\n❌ config/.env bulunamadı!")

def generate_report():
    """Detaylı rapor oluştur"""
    print("\n" + "="*80)
    print("🎯 ÖZET VE ÖNERİLER")
    print("="*80)

    issues = []

    # JSON kontrolü
    if not os.path.exists('logs/autonomous_stats.json'):
        issues.append("❌ KRİTİK: autonomous_stats.json bulunamadı - main bot çalışmıyor olabilir")

    # DB kontrolü
    db_path = 'data/trading.db'
    if os.path.exists(db_path):
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Dashboard tabloları
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%dashboard%'")
        dashboard_tables = cursor.fetchall()

        if not dashboard_tables:
            issues.append("⚠️  ÖNEMLİ: Dashboard log tabloları yok - veri kaybı riski")

        # Açık pozisyonlar
        try:
            cursor.execute("SELECT COUNT(*) FROM trades WHERE LOWER(status) = 'open'")
            open_count = cursor.fetchone()[0]
            if open_count > 0:
                issues.append(f"⚠️  DİKKAT: {open_count} açık pozisyon var - dikkatli olun!")
        except:
            pass

        conn.close()
    else:
        issues.append("❌ KRİTİK: trading.db bulunamadı!")

    # dashboard_db_logger kontrolü
    if not os.path.exists('dashboard_db_logger.py'):
        issues.append("⚠️  dashboard_db_logger.py bulunamadı - oluşturulması gerekli")
    else:
        with open('professional_dashboard_v2.py', 'r', encoding='utf-8') as f:
            if 'dashboard_db_logger' not in f.read():
                issues.append("⚠️  dashboard_db_logger import edilmemiş - entegrasyon yapılmalı")

    if issues:
        print("\n🚨 TESPİT EDİLEN SORUNLAR:")
        for issue in issues:
            print(f"   {issue}")
    else:
        print("\n✅ Kritik sorun tespit edilmedi!")

    print("\n📋 ÖNERİLER:")
    print("   1. Dashboard DB Logger'ı entegre edin (CODEBASE_ANALYSIS.md'ye bakın)")
    print("   2. Açık pozisyonları veritabanına kaydedin")
    print("   3. Crash recovery mekanizması ekleyin")
    print("   4. API error handling'i iyileştirin")
    print("   5. Modüler yapıya geçmeyi planlayın")

def main():
    """Ana analiz fonksiyonu"""
    print("\n" + "="*80)
    print("🔍 TRADING SYSTEM CODEBASE ANALYZER")
    print("="*80)
    print(f"⏰ Analiz Zamanı: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    try:
        analyze_files()
        analyze_database()
        analyze_json_files()
        analyze_imports()
        analyze_config()
        generate_report()

        print("\n" + "="*80)
        print("✅ Analiz tamamlandı!")
        print("📄 Detaylı rapor: CODEBASE_ANALYSIS.md")
        print("="*80 + "\n")

    except Exception as e:
        print(f"\n❌ Analiz hatası: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0

if __name__ == "__main__":
    sys.exit(main())
