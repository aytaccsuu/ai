"""
Codebase Analyzer - Tm sistem yapsn analiz eder
"""

import os
import sqlite3
import json
from pathlib import Path
from datetime import datetime
import sys

def analyze_files():
    """Dosya yapsn analiz et"""
    print("\n" + "="*80)
    print("Å DOSYA YAPISI ANALZ")
    print("="*80)

    py_files = list(Path('.').glob('*.py'))
    print(f"\n Python dosyas: {len(py_files)}")

    # En byk dosyalar
    large_files = []
    for f in py_files:
        size = f.stat().st_size
        lines = len(f.read_text(encoding='utf-8', errors='ignore').splitlines())
        if lines > 500:
            large_files.append((f.name, lines, size))

    large_files.sort(key=lambda x: x[1], reverse=True)

    print("\n  Byk dosyalar (>500 satr):")
    for name, lines, size in large_files[:10]:
        print(f"   {name:40} {lines:6} satr  {size//1024:6} KB")

def analyze_database():
    """Veritabann analiz et"""
    print("\n" + "="*80)
    print("Ñ  VERTABANI ANALZ")
    print("="*80)

    db_path = 'data/trading.db'
    if not os.path.exists(db_path):
        print("\n Veritaban bulunamad!")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Tablolar listele
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = cursor.fetchall()

    print(f"\n Toplam {len(tables)} tablo bulundu:")

    for (table_name,) in tables:
        cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
        count = cursor.fetchone()[0]
        print(f"   {table_name:30} {count:10} kayt")

    # Kritik kontroller
    print("\nç KRTK KONTROLLER:")

    # Ak pozisyonlar var m?
    cursor.execute("SELECT COUNT(*) FROM trades WHERE LOWER(status) = 'open'")
    open_trades = cursor.fetchone()[0]
    if open_trades > 0:
        print(f"     {open_trades} ak pozisyon bulundu")
    else:
        print("    Ak pozisyon yok")

    # Son trade ne zaman?
    try:
        cursor.execute("SELECT MAX(timestamp) FROM trades")
        last_trade = cursor.fetchone()[0]
        if last_trade:
            print(f"     Son trade: {last_trade}")
        else:
            print("     Hi trade kayd yok")
    except:
        print("    trades tablosu bulunamad")

    # Dashboard event tablolar var m?
    dashboard_tables = [t for (t,) in tables if 'dashboard' in t.lower()]
    if dashboard_tables:
        print(f"    Dashboard tablolar mevcut: {', '.join(dashboard_tables)}")
    else:
        print("    Dashboard log tablolar YOK - veri kayb riski!")

    conn.close()

def analyze_json_files():
    """JSON dosyalarn analiz et"""
    print("\n" + "="*80)
    print("Ñ JSON DOSYALARI ANALZ")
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

                # Son gncelleme
                mtime = datetime.fromtimestamp(os.path.getmtime(json_file))
                time_diff = (datetime.now() - mtime).total_seconds()

                print(f"\n {json_file}")
                print(f"   Boyut: {size//1024} KB")
                print(f"   Son gncelleme: {mtime.strftime('%Y-%m-%d %H:%M:%S')} ({int(time_diff)}s nce)")

                # erik analizi
                if 'autonomous_stats' in json_file:
                    keys = list(data.keys())
                    print(f"   Veriler: {', '.join(keys[:10])}")

                    if 'open_positions' in data:
                        pos_count = len(data['open_positions'])
                        if pos_count > 0:
                            print(f"     {pos_count} ak pozisyon (JSON'da)")
                        else:
                            print(f"    Ak pozisyon yok")

                    if 'news' in data:
                        news_count = len(data.get('news', []))
                        if news_count > 0:
                            print(f"    {news_count} haber bulundu")
                        else:
                            print(f"     Haber verisi bo!")

                    if 'macro_data' in data:
                        macro_keys = list(data.get('macro_data', {}).keys())
                        if macro_keys:
                            print(f"    Macro veriler: {', '.join(macro_keys[:5])}")
                        else:
                            print(f"     Macro verisi bo!")

            except Exception as e:
                print(f"\n {json_file} okunamad: {e}")
        else:
            print(f"\n {json_file} bulunamad")

def analyze_imports():
    """Import bamllklarn analiz et"""
    print("\n" + "="*80)
    print("¶ BAIMLILIK ANALZ")
    print("="*80)

    dashboard_file = 'professional_dashboard_v2.py'
    if not os.path.exists(dashboard_file):
        print(f"\n {dashboard_file} bulunamad")
        return

    with open(dashboard_file, 'r', encoding='utf-8') as f:
        content = f.read()

    # Import'lar bul
    import_lines = [line.strip() for line in content.split('\n')
                    if line.strip().startswith(('import ', 'from '))]

    print(f"\n Toplam {len(import_lines)} import bulundu")

    # Local imports
    local_imports = [line for line in import_lines
                     if not any(x in line for x in ['flask', 'requests', 'sqlite3', 'json', 'os', 'sys', 'time', 'datetime', 'threading'])]

    print(f"\nå Lokal modller ({len(local_imports)}):")
    for imp in local_imports[:15]:
        print(f"   {imp}")

    # db_logger import var m?
    if 'dashboard_db_logger' in content:
        print("\n dashboard_db_logger import edilmi")
    else:
        print("\n  dashboard_db_logger import edilmemi - entegrasyon gerekli!")

def analyze_config():
    """Konfigrasyon dosyalarn analiz et"""
    print("\n" + "="*80)
    print("  KONFGRASYON ANALZ")
    print("="*80)

    env_file = 'config/.env'
    if os.path.exists(env_file):
        with open(env_file, 'r') as f:
            lines = f.readlines()

        print(f"\n .env dosyas bulundu ({len(lines)} satr)")

        # API key'leri kontrol et
        keys_to_check = ['BINANCE_API_KEY', 'CRYPTOPANIC_API_KEY', 'NEWSAPI_KEY', 'GROQ_API_KEY']

        for key in keys_to_check:
            found = any(key in line for line in lines)
            if found:
                # Deer var m kontrol et
                for line in lines:
                    if key in line and '=' in line:
                        value = line.split('=')[1].strip()
                        if value and value not in ['', '""', "''", 'YOUR_KEY_HERE']:
                            print(f"    {key:30} ayarlanm")
                        else:
                            print(f"     {key:30} BO!")
                        break
            else:
                print(f"    {key:30} bulunamad")
    else:
        print("\n config/.env bulunamad!")

def generate_report():
    """Detayl rapor olutur"""
    print("\n" + "="*80)
    print("Ø ZET VE NERLER")
    print("="*80)

    issues = []

    # JSON kontrol
    if not os.path.exists('logs/autonomous_stats.json'):
        issues.append(" KRTK: autonomous_stats.json bulunamad - main bot almyor olabilir")

    # DB kontrol
    db_path = 'data/trading.db'
    if os.path.exists(db_path):
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Dashboard tablolar
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%dashboard%'")
        dashboard_tables = cursor.fetchall()

        if not dashboard_tables:
            issues.append("  NEML: Dashboard log tablolar yok - veri kayb riski")

        # Ak pozisyonlar
        try:
            cursor.execute("SELECT COUNT(*) FROM trades WHERE LOWER(status) = 'open'")
            open_count = cursor.fetchone()[0]
            if open_count > 0:
                issues.append(f"  DKKAT: {open_count} ak pozisyon var - dikkatli olun!")
        except:
            pass

        conn.close()
    else:
        issues.append(" KRTK: trading.db bulunamad!")

    # dashboard_db_logger kontrol
    if not os.path.exists('dashboard_db_logger.py'):
        issues.append("  dashboard_db_logger.py bulunamad - oluturulmas gerekli")
    else:
        with open('professional_dashboard_v2.py', 'r', encoding='utf-8') as f:
            if 'dashboard_db_logger' not in f.read():
                issues.append("  dashboard_db_logger import edilmemi - entegrasyon yaplmal")

    if issues:
        print("\n® TESPT EDLEN SORUNLAR:")
        for issue in issues:
            print(f"   {issue}")
    else:
        print("\n Kritik sorun tespit edilmedi!")

    print("\nã NERLER:")
    print("   1. Dashboard DB Logger' entegre edin (CODEBASE_ANALYSIS.md'ye bakn)")
    print("   2. Ak pozisyonlar veritabanna kaydedin")
    print("   3. Crash recovery mekanizmas ekleyin")
    print("   4. API error handling'i iyiletirin")
    print("   5. Modler yapya gemeyi planlayn")

def main():
    """Ana analiz fonksiyonu"""
    print("\n" + "="*80)
    print("ç TRADING SYSTEM CODEBASE ANALYZER")
    print("="*80)
    print(f" Analiz Zaman: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    try:
        analyze_files()
        analyze_database()
        analyze_json_files()
        analyze_imports()
        analyze_config()
        generate_report()

        print("\n" + "="*80)
        print(" Analiz tamamland!")
        print("Ñ Detayl rapor: CODEBASE_ANALYSIS.md")
        print("="*80 + "\n")

    except Exception as e:
        print(f"\n Analiz hatas: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0

if __name__ == "__main__":
    sys.exit(main())
