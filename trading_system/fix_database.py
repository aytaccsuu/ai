import sqlite3

# Database bağlantısı
conn = sqlite3.connect('data/trading_autonomous.db')
cursor = conn.cursor()

# Trades tablosunu sil ve yeniden oluştur
print("📋 Trades tablosu yeniden oluşturuluyor...")

cursor.execute("DROP TABLE IF EXISTS trades")

cursor.execute("""
CREATE TABLE IF NOT EXISTS trades (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol TEXT NOT NULL,
    side TEXT NOT NULL,
    entry_price REAL,
    quantity REAL,
    leverage INTEGER DEFAULT 10,
    timestamp TEXT,
    status TEXT DEFAULT 'open',
    exit_price REAL,
    pnl REAL DEFAULT 0,
    pnl_percent REAL DEFAULT 0,
    stop_loss REAL,
    take_profit REAL,
    ai_decision TEXT,
    ai_confidence REAL,
    ai_reason TEXT,
    whale_signal TEXT,
    order_id TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

conn.commit()

conn.commit()

# Active Positions tablosunu sil ve yeniden oluştur
print("📋 Active Positions tablosu yeniden oluşturuluyor...")
cursor.execute("DROP TABLE IF EXISTS active_positions")

cursor.execute("""
    CREATE TABLE IF NOT EXISTS active_positions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        symbol TEXT NOT NULL,
        side TEXT NOT NULL,
        leverage INTEGER DEFAULT 10,
        entry_price REAL NOT NULL,
        quantity REAL NOT NULL,
        current_price REAL,
        unrealized_pnl REAL,
        stop_loss REAL,
        take_profit REAL,
        ai_confidence REAL,
        ai_reasoning TEXT,
        opened_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
""")
conn.commit()

# Şemayı göster (Trades)
cursor.execute("PRAGMA table_info(trades)")
columns = cursor.fetchall()
print("\n✅ Trades tablosu oluşturuldu!")
print(f"\nToplam {len(columns)} kolon:")
for col in columns:
    print(f"  - {col[1]} ({col[2]})")

# Şemayı göster (Active Positions)
cursor.execute("PRAGMA table_info(active_positions)")
columns = cursor.fetchall()
print("\n✅ Active Positions tablosu oluşturuldu!")
print(f"\nToplam {len(columns)} kolon:")
for col in columns:
    print(f"  - {col[1]} ({col[2]})")

conn.close()
print("\n✅ Database şeması tamamen güncellendi!")
