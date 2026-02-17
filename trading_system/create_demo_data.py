#!/usr/bin/env python3
"""
Demo veri oluşturucu - AI test için
"""

import sqlite3
from datetime import datetime, timedelta
import random

def create_demo_data():
    """Demo trading verileri oluştur"""
    conn = sqlite3.connect('data/trading.db')
    cursor = conn.cursor()
    
    print("📊 Demo veri oluşturuluyor...")
    
    # 1. Signals tablosuna demo veriler
    print("\n1. Sinyal verileri oluşturuluyor...")
    base_price = 84000
    for i in range(30):
        timestamp = (datetime.now() - timedelta(days=30-i)).isoformat()
        price = base_price + random.uniform(-2000, 2000)
        
        cursor.execute("""
            INSERT INTO signals (symbol, signal_type, signal, confidence, price, timestamp)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            'BTCUSDT',
            'AI_ANALYSIS',
            random.choice(['BUY', 'SELL', 'HOLD']),
            random.uniform(0.6, 0.95),
            price,
            timestamp
        ))
    
    print(f"   ✅ 30 adet sinyal oluşturuldu")
    
    # 2. Trades tablosuna demo veriler
    print("\n2. İşlem verileri oluşturuluyor...")
    for i in range(20):
        entry_price = 84000 + random.uniform(-1000, 1000)
        exit_price = entry_price + random.uniform(-500, 1000)
        pnl = (exit_price - entry_price) * 0.01
        
        cursor.execute("""
            INSERT INTO trades (
                order_id, symbol, side, quantity, entry_price, exit_price,
                status, pnl, pnl_percent, created_at, closed_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            f'DEMO_{i+1}',
            'BTCUSDT',
            random.choice(['BUY', 'SELL']),
            0.01,
            entry_price,
            exit_price,
            'CLOSED',
            pnl,
            (pnl / entry_price * 100),
            (datetime.now() - timedelta(days=random.randint(1, 30))).isoformat(),
            (datetime.now() - timedelta(days=random.randint(0, 29))).isoformat()
        ))
    
    print(f"   ✅ 20 adet işlem oluşturuldu")
    
    # 3. Performance metrics
    print("\n3. Performans metrikleri oluşturuluyor...")
    for i in range(7):
        cursor.execute("""
            INSERT INTO performance_metrics (
                timestamp, balance, total_pnl, daily_pnl,
                open_positions, total_trades, win_rate
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            (datetime.now() - timedelta(days=7-i)).isoformat(),
            10000 + random.uniform(-500, 1000),
            random.uniform(-200, 500),
            random.uniform(-50, 100),
            random.randint(0, 3),
            random.randint(15, 25),
            random.uniform(0.5, 0.7)
        ))
    
    print(f"   ✅ 7 günlük performans verisi oluşturuldu")
    
    conn.commit()
    conn.close()
    
    print("\n✅ Demo veri oluşturma tamamlandı!")
    print("\nŞimdi AI strateji motorunu test edebilirsiniz:")
    print("  python ai_strategy_engine.py")


if __name__ == "__main__":
    create_demo_data()
