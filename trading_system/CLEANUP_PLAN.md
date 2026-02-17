# CLEANUP PLAN - Trading System

## ✅ DOSYALAR TUTULACAK (En Güncel/Doğru Versiyonlar)

### Ana Sistem
- **`main_full_autonomous.py`** ✅ EN GÜNCEL - Local AI ile tam otonom sistem
- `test_full_system.py` - Test dosyası

### AI Engines
- **`ai_engine/local_decision_engine.py`** ✅ - Çalışan local AI
- **`ai_engine/claude_decision_engine.py`** ✅ - Claude API (opsiyonel)
- `ai_engine/decision_model.py` - Model tanımları
- `ai_engine/__init__.py`

### Data Layer
- **`data_layer/market_collector.py`** ✅ - Market verileri
- `data_layer/news_collector.py` - Haber toplama
- `data_layer/onchain_free.py` - On-chain veri (ücretsiz)
- `data_layer/data_validator.py` - Veri doğrulama
- `data_layer/__init__.py`

### Risk & Trading
- **`risk_engine/risk_gatekeeper.py`** ✅ - Risk yönetimi
- **`paper_trading/virtual_exchange.py`** ✅ - Paper trading
- `risk_engine/__init__.py`
- `paper_trading/__init__.py`

### Signal Layer
- **`signal_layer/technical_engine.py`** ✅ - Teknik analiz
- `signal_layer/signal_fusion.py` - Sinyal birleştirme
- `signal_layer/__init__.py`

### Database
- **`database/db_manager.py`** ✅ - Database yönetimi
- `database/__init__.py`

### Core
- **`core/multi_symbol_scanner.py`** ✅ - Multi-coin scanner
- `core/__init__.py`

### Monitoring (1 tane yeterli)
- **`turkish_dashboard.py`** ✅ - En güncel Türkçe dashboard
- `monitoring/alert_system.py` - Alert sistemi

### Documentation
- **`KULLANIM_KILAVUZU.md`** ✅
- **`TEST_RESULTS.md`** ✅
- `README.md`
- `database/schema.sql`

### Config
- `config/.env`
- `config/risk_rules.yaml`
- `config/system_limits.yaml`

---

## 🗑️ SİLİNECEK DOSYALAR (Eski/Duplikat)

### Eski Main Dosyalar
- ❌ `main_autonomous_ai.py` - Eski versiyon
- ❌ `main_autonomous.py` - Eski versiyon
- ❌ `main_full.py` - Eski versiyon
- ❌ `main.py` - İlk versiyon

### Eski Test Dosyaları
- ❌ `test_autonomous_quick.py` - Duplikat
- ❌ `test_ai_quick.py` - Duplikat
- ❌ `test_simple_multi_scan.py` - Duplikat
- ❌ `test_multi_symbol_live.py` - Duplikat
- ❌ `test_sistem_tam.py` - Duplikat
- ❌ `test_comprehensive.py` - Eski
- ❌ `test_live.py` - Eski
- ❌ `test_basic.py` - Eski
- ❌ `test_dashboard.py` - Eski

### Integration Dosyaları (Hepsi eski)
- ❌ `launch_system.py`
- ❌ `integrate_final.py`
- ❌ `integrate_database.py`
- ❌ `integrate_v3.py`
- ❌ `integrate_v2.py`
- ❌ `integrate_telegram.py`

### Eski Dashboard Dosyaları
- ❌ `advanced_dashboard.py` - Eski
- ❌ `start_dashboard.py` - Eski
- ❌ `run_with_dashboard.py` - Duplikat
- ❌ `start_system_with_dashboard.py` - Duplikat
- ❌ `start_turkish_system.py` - Duplikat
- ❌ `monitoring/dashboard.py` - Eski
- ❌ `monitoring/dashboard_enhanced.py` - Eski
- ❌ `monitoring/dashboard_old.py` - Çok eski

### Utility (Gereksiz)
- ❌ `fix_indentation.py` - Temp dosya
- ❌ `generate_mock_data.py` - Temp dosya
- ❌ `analyze_structure.py` - Sadece analiz için
- ❌ `binance_integration.py` - Duplikat
- ❌ `multi_coin_analyzer.py` - Duplikat
- ❌ `start_complete_system.py` - Eski
- ❌ `get_telegram_chat_id.py` - Utility
- ❌ `update_env.py` - Temp
- ❌ `start_full_system.py` - Duplikat
- ❌ `WHAT_IS_RUNNING.py` - Debug dosyası
- ❌ `SYSTEM_STATUS.py` - Debug dosyası
- ❌ `trade_logger.py` - Duplikat
- ❌ `live_trading_system.py` - Eski
- ❌ `start_live.py` - Eski
- ❌ `continuous_analysis.py` - Duplikat
- ❌ `verify_database.py` - Utility
- ❌ `load_historical_to_db.py` - Utility
- ❌ `load_onchain_to_db.py` - Utility
- ❌ `fetch_onchain_data.py` - Duplikat
- ❌ `download_historical_data.py` - Utility

### Data Layer (Kullanılmayan)
- ❌ `data_layer/database.py` - Duplikat (db_manager var)
- ❌ `data_layer/onchain_collector.py` - Duplikat (onchain_free var)

---

## 📊 ÖZET

**Şu An:** 74 dosya
**Tutulacak:** ~30 dosya
**Silinecek:** ~44 dosya
**Tasarruf:** %60 temizlik

---

## ✅ SONUÇ - TEMİZ YAPIDA KALACAK DOSYALAR

```
trading_system/
├── main_full_autonomous.py          ← ANA SİSTEM
├── test_full_system.py              ← TEST
├── turkish_dashboard.py             ← DASHBOARD
├── KULLANIM_KILAVUZU.md
├── TEST_RESULTS.md
├── README.md
│
├── config/
│   ├── .env
│   ├── risk_rules.yaml
│   └── system_limits.yaml
│
├── ai_engine/
│   ├── local_decision_engine.py     ← LOCAL AI
│   ├── claude_decision_engine.py    ← CLAUDE (opsiyonel)
│   ├── decision_model.py
│   └── __init__.py
│
├── data_layer/
│   ├── market_collector.py
│   ├── news_collector.py
│   ├── onchain_free.py
│   ├── data_validator.py
│   └── __init__.py
│
├── signal_layer/
│   ├── technical_engine.py
│   ├── signal_fusion.py
│   └── __init__.py
│
├── risk_engine/
│   ├── risk_gatekeeper.py
│   └── __init__.py
│
├── paper_trading/
│   ├── virtual_exchange.py
│   └── __init__.py
│
├── database/
│   ├── db_manager.py
│   ├── schema.sql
│   └── __init__.py
│
├── core/
│   ├── multi_symbol_scanner.py
│   └── __init__.py
│
├── monitoring/
│   ├── alert_system.py
│   └── __init__.py
│
└── logs/
    ├── full_autonomous.log
    └── autonomous_stats.json
```

**30 dosya + config/schema = SADE VE TEMİZ! ✅**
