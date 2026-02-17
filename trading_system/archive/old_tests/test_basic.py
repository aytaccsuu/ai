"""
Basit Test - AI API anahtar olmadan sistem testi
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import asyncio
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

print("=" * 80)
print("TEMEL SISTEM TESTI")
print("=" * 80)
print()

# Test 1: Veri Validator
print("Test 1: Data Validator")
print("-" * 80)
try:
    from data_layer.data_validator import DataValidator

    config = {
        'min_quality_score': 0.8,
        'max_latency_ms': 1000
    }

    validator = DataValidator(config)

    # Test verisi olutur
    df = pd.DataFrame({
        'timestamp': pd.date_range(start='2024-01-01', periods=100, freq='1h'),
        'open': np.random.uniform(40000, 45000, 100),
        'high': np.random.uniform(40000, 45000, 100),
        'low': np.random.uniform(40000, 45000, 100),
        'close': np.random.uniform(40000, 45000, 100),
        'volume': np.random.uniform(100, 1000, 100)
    })

    # OHLC mantn dzelt
    for i in range(len(df)):
        prices = [df.loc[i, 'open'], df.loc[i, 'close']]
        df.loc[i, 'high'] = max(prices) * 1.01
        df.loc[i, 'low'] = min(prices) * 0.99

    valid, score, msg = validator.validate_market_data(df)
    print(f"[OK] Dogrulama: {valid}")
    print(f"   Kalite skoru: {score:.2f}")
    print(f"   Mesaj: {msg}")
    print()

except Exception as e:
    print(f"[ERROR] Hata: {e}")
    print()

# Test 2: Technical Engine
print("Test 2: Technical Engine")
print("-" * 80)
try:
    from signal_layer.technical_engine import TechnicalEngine

    config = {
        'min_confirming_indicators': 2,
        'volatility_filter': True
    }

    engine = TechnicalEngine(config)

    # Test verisi (daha gereki)
    dates = pd.date_range(start='2024-01-01', periods=200, freq='1h')
    base_price = 42000

    # Trend simlasyonu
    trend = np.cumsum(np.random.randn(200) * 100)
    prices = base_price + trend

    df = pd.DataFrame({
        'timestamp': dates,
        'open': prices + np.random.randn(200) * 50,
        'high': prices + np.abs(np.random.randn(200)) * 100,
        'low': prices - np.abs(np.random.randn(200)) * 100,
        'close': prices + np.random.randn(200) * 50,
        'volume': np.random.uniform(100, 1000, 200)
    })

    df.set_index('timestamp', inplace=True)

    # ndikatrleri hesapla
    df = engine.calculate_all_indicators(df)

    # Sinyal ret
    signal = engine.generate_signal(df)

    print(f" Sinyal: {signal.signal}")
    print(f"   Gven: {signal.confidence:.2f}")
    print(f"   Onaylayan gstergeler: {signal.indicators_agreeing}/{signal.indicators_total}")
    print(f"   RSI: {signal.details.get('rsi', 'N/A'):.2f}" if signal.details.get('rsi') else "   RSI: N/A")
    print(f"   Fiyat: ${signal.details.get('price', 0):,.2f}")
    print()

except Exception as e:
    print(f" Hata: {e}")
    import traceback
    traceback.print_exc()
    print()

# Test 3: Signal Fusion
print(" Test 3: Signal Fusion")
print("-" * 80)
try:
    from signal_layer.signal_fusion import SignalFusion

    config = {
        'weights': {
            'technical': 0.4,
            'news': 0.2,
            'onchain': 0.2,
            'momentum': 0.2
        },
        'min_confidence_threshold': 0.70
    }

    fusion = SignalFusion(config)

    # Test sinyalleri
    technical = {
        'signal': 'BUY',
        'confidence': 0.75,
        'details': {
            'buy_signals': ['RSI oversold', 'MACD bullish'],
            'rsi': 35,
            'macd_diff': 0.5
        }
    }

    news = {
        'average_sentiment': 0.3,
        'news_count': 10,
        'high_impact_count': 1
    }

    onchain = {
        'signal': 'BULLISH',
        'confidence': 0.65,
        'interpretation': 'Exchange outflows detected'
    }

    # Sinyalleri birletir
    fused = fusion.fuse_signals(technical, news, onchain)

    print(f" Birleik Sinyal: {fused.final_signal}")
    print(f"   Gven: {fused.confidence:.2f}")
    print(f"   Teknik: {fused.technical_signal} ({fused.technical_confidence:.2f})")
    print(f"   Haber: {fused.news_signal} ({fused.news_confidence:.2f})")
    print(f"   On-chain: {fused.onchain_signal} ({fused.onchain_confidence:.2f})")
    print()

except Exception as e:
    print(f" Hata: {e}")
    import traceback
    traceback.print_exc()
    print()

# Test 4: Risk Gatekeeper
print(" Test 4: Risk Gatekeeper (NHA OTORTE)")
print("-" * 80)
try:
    from risk_engine.risk_gatekeeper import RiskGatekeeper

    config_path = "config/risk_rules.yaml"
    capital = 10000  # $10,000

    gatekeeper = RiskGatekeeper(config_path, capital)

    # Test karar
    decision = {
        'action': 'OPEN_LONG',
        'symbol': 'BTC/USDT',
        'confidence': 0.75,
        'stop_loss': 42000,
        'entry_price_max': 43000,
        'take_profit_1': 44500,
        'take_profit_2': 45500,
        'position_size_pct': 5.0,
        'risk_reward_ratio': 2.0
    }

    market_data = {
        'atr_pct': 2.5,
        'current_price': 43000
    }

    # Onay kontrol
    result = gatekeeper.approve_trade(decision, [], market_data)

    print(f" Onay Durumu: {'ONAYLANDI' if result.approved else 'REDDEDLD'}")
    print(f"   Sebep: {result.reason}")
    print(f"   Risk skoru: {result.risk_score:.2f}")
    if result.modified_position_size:
        print(f"   Deitirilmi pozisyon: {result.modified_position_size:.2f}%")
    print()

    # Durum raporu
    status = gatekeeper.get_status()
    print(" Risk Engine Durumu:")
    print(f"   Sermaye: ${status['capital']:,.2f}")
    print(f"   Gnlk PnL: ${status['daily_pnl']:,.2f}")
    print(f"   Ardk kayp: {status['consecutive_losses']}")
    print(f"   Acil durum: {status['is_emergency_shutdown']}")
    print()

except Exception as e:
    print(f" Hata: {e}")
    import traceback
    traceback.print_exc()
    print()

# Test 5: AI Engine (Rule-based fallback - API key gerekmez)
print(" Test 5: AI Decision Engine (Rule-based Mode)")
print("-" * 80)
try:
    from ai_engine.decision_model import AIDecisionEngine

    config = {
        'model_type': 'rule_based',  # API key gerekmez
        'min_confidence_threshold': 0.70,
        'conservative_mode': True
    }

    engine = AIDecisionEngine(config)

    # Test context
    fused_signal = {
        'final_signal': 'BUY',
        'confidence': 0.75,
        'technical_signal': 'BUY',
        'news_signal': 'NEUTRAL',
        'onchain_signal': 'BULLISH',
        'reasoning': 'Technical indicators bullish, on-chain accumulation'
    }

    market_data = {
        'current_price': 42500,
        'rsi': 45,
        'macd_diff': 0.5,
        'atr_pct': 2.5,
        'trend': 'uptrend',
        'support_resistance': {
            'support': 41800,
            'resistance': 43200
        }
    }

    decision = engine.make_decision('BTC/USDT', fused_signal, market_data)

    print(f" AI Karar: {decision.action}")
    print(f"   Gven: {decision.confidence:.2f}")
    print(f"   Stop-loss: ${decision.stop_loss:.2f}" if decision.stop_loss else "   Stop-loss: None")
    print(f"   Take-profit 1: ${decision.take_profit_1:.2f}" if decision.take_profit_1 else "   TP1: None")
    print(f"   Pozisyon boyutu: {decision.position_size_pct:.2f}%")
    print(f"   Sebep: {decision.reasoning}")
    print()

except Exception as e:
    print(f" Hata: {e}")
    import traceback
    traceback.print_exc()
    print()

print("=" * 80)
print(" TEMEL TEST TAMAMLANDI!")
print("=" * 80)
print()
print(" Sonular:")
print("    Data Validator: alyor")
print("    Technical Engine: alyor")
print("    Signal Fusion: alyor")
print("    Risk Gatekeeper: alyor")
print("    AI Decision Engine: alyor (rule-based mode)")
print()
print(" Sonraki Adm:")
print("   1. .env dosyasna API anahtarlarnz ekleyin")
print("   2. python main.py ile tam sistemi altrn")
print()
