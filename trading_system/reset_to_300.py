"""300 USD test bakiyesine sifirla"""
import json, os, sqlite3
from datetime import datetime

# JSON state sifirla
stats = {
    "balance_usd": 300.0,
    "initial_capital": 300.0,
    "portfolio_value": 300.0,
    "open_positions": [],
    "ai_decisions": [],
    "recent_trades": [],
    "monitoring_list": [],
    "stats": {
        "cycles_completed": 0,
        "coins_analyzed": 0,
        "buy_signals": 0,
        "sell_signals": 0,
        "total_trades": 0,
        "winning_trades": 0,
        "losing_trades": 0,
        "best_trade_pct": 0.0,
        "worst_trade_pct": 0.0,
        "total_pnl_usd": 0.0,
        "initial_balance": 300.0,
        "current_balance": 300.0
    },
    "performance": {"total_pnl_usd": 0.0},
    "active_ai_engine": "local",
    "last_updated": datetime.now().isoformat()
}

os.makedirs("logs", exist_ok=True)
with open("logs/autonomous_stats.json", "w", encoding="utf-8") as f:
    json.dump(stats, f, indent=2, ensure_ascii=False)

# DB temizle
for db_path in ["data/trading_autonomous.db", "data/trading.db"]:
    try:
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        cur.execute("DELETE FROM active_positions")
        try:
            cur.execute("UPDATE trades SET status='closed' WHERE UPPER(status)='OPEN'")
        except:
            pass
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"  {db_path}: {e}")

# Cooldown temizle
if os.path.exists("data/cooldowns.json"):
    os.remove("data/cooldowns.json")

# Monitoring temizle
if os.path.exists("logs/monitoring_state.json"):
    with open("logs/monitoring_state.json", "w") as f:
        json.dump({"watch": {}, "ignore": {}}, f)

print("=== 300$ TEST MODU HAZIR ===")
print(f"  Bakiye   : $300.00")
print(f"  Sermaye  : $300.00")
print(f"  Acik Pos : 0")
print(f"  Cooldowns: temizlendi")
print()
print("Baslatmak icin:")
print("  Bot     : python main_full_autonomous.py")
print("  Dashboard: python professional_dashboard_v2.py")
print("  Hepsi   : .\\start_test_300.ps1")
