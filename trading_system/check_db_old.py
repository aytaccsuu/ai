import sqlite3

conn = sqlite3.connect('data/trading_autonomous.db')
cursor = conn.cursor()

# Toplam ve açık pozisyonlar
cursor.execute("SELECT COUNT(*) FROM trades")
total = cursor.fetchone()[0]

cursor.execute("SELECT COUNT(*) FROM trades WHERE status='open'")
open_count = cursor.fetchone()[0]

print(f"📊 Database İstatistikleri:")
print(f"  Toplam kayıt: {total}")
print(f"  Açık pozisyon: {open_count}")

# İlk 5 pozisyon
cursor.execute("""
    SELECT symbol, side, entry_price, ai_confidence, ai_reason, status, created_at
    FROM trades 
    ORDER BY created_at DESC
    LIMIT 5
""")

print(f"\n📋 Son 5 Kayıt:")
for row in cursor.fetchall():
    print(f"  {row[0]} {row[1]} @ ${row[2]:.4f} ({row[3]}%) - {row[5]} - {row[6]}")
    print(f"     Neden: {row[4][:50]}...")

conn.close()
