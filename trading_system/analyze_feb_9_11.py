
import sqlite3
import json
import os
from datetime import datetime

db_path = "data/trading_autonomous.db"
conn = sqlite3.connect(db_path)
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

print("--- 9-11 ŞUBAT VERİ ANALİZİ ---")

# 1. 9-11 Şubat arası tüm işlemler (Open ve Closed)
cursor.execute("""
    SELECT id, symbol, status, created_at, entry_price, exit_price, pnl, pnl_percent 
    FROM trades 
    WHERE created_at >= '2026-02-09'
    ORDER BY created_at DESC
""")
rows = [dict(r) for r in cursor.fetchall()]

print(f"9 Şubat'tan itibaren bulunan toplam işlem: {len(rows)}")

open_trades = [r for r in rows if r['status'].lower() == 'open' or (r['exit_price'] is None or r['exit_price'] == 0)]
closed_trades = [r for r in rows if r not in open_trades]

print(f"\nAçık Pozisyonlar ({len(open_trades)}):")
for p in open_trades:
    print(f"  - {p['symbol']} | Giriş: {p['entry_price']} | Tarih: {p['created_at']}")

print(f"\nKapalı İşlemler ({len(closed_trades)}):")
for t in closed_trades[:10]: # Son 10'u göster
    print(f"  - {t['symbol']} | PnL: {t['pnl']} | Tarih: {t['created_at']}")

# 2. 9 Şubat öncesi verileri temizleme planı için sayı
cursor.execute("SELECT COUNT(*) FROM trades WHERE created_at < '2026-02-09'")
old_count = cursor.fetchone()[0]
print(f"\n9 Şubat öncesi (Göz ardı edilecek) işlem sayısı: {old_count}")

conn.close()
