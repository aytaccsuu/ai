"""
Canli Veri Testi - Gercek API'lerle sistem testi
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import asyncio
from dotenv import load_dotenv

# Load API keys
load_dotenv('config/.env')

print("=" * 80)
print("CANLI VERI TESTI - Gercek API'lerle")
print("=" * 80)
print()

async def test_market_data():
    """Test 1: Binance'ten gercek market verisi cek"""
    print("Test 1: Market Data Collection (Binance)")
    print("-" * 80)

    try:
        from data_layer.market_collector import MarketDataCollector

        config = {
            'primary_source': 'binance',
            'backup_sources': ['bybit'],
            'max_latency_ms': 1000,
            'reliability_threshold': 0.95
        }

        collector = MarketDataCollector(config)

        # BTC/USDT verisi cek
        print("BTC/USDT verisi cekiliyor...")
        df = await collector.fetch_ohlcv('BTC/USDT', '1h', 100)

        if df is not None:
            latest = df.iloc[-1]
            print(f"[OK] Veri cekildi!")
            print(f"   Sembol: BTC/USDT")
            print(f"   Son fiyat: ${latest['close']:,.2f}")
            print(f"   24h Yuksek: ${df['high'].tail(24).max():,.2f}")
            print(f"   24h Dusuk: ${df['low'].tail(24).min():,.2f}")
            print(f"   Hacim: {latest['volume']:,.2f}")
            print(f"   Veri sayisi: {len(df)} candle")

            # Order book
            orderbook = await collector.fetch_orderbook('BTC/USDT', 10)
            if orderbook:
                print(f"   Spread: %{orderbook['spread_pct']:.3f}")
                print(f"   Order Imbalance: {orderbook['imbalance']:.2f}")

            # 24h stats
            stats = await collector.get_24h_stats('BTC/USDT')
            if stats:
                print(f"   24h Degisim: %{stats['change_24h_pct']:.2f}")
                print(f"   24h Hacim: ${stats['volume_24h']:,.0f}")

            print()
            return df
        else:
            print("[ERROR] Veri cekilemedi")
            print()
            return None

    except Exception as e:
        print(f"[ERROR] Hata: {e}")
        import traceback
        traceback.print_exc()
        print()
        return None


async def test_news_data():
    """Test 2: Haber ve sentiment analizi"""
    print("Test 2: News & Sentiment Analysis")
    print("-" * 80)

    try:
        from data_layer.news_collector import NewsCollector

        config = {
            'trust_score_threshold': 0.7
        }

        collector = NewsCollector(config)

        # BTC haberleri cek
        print("BTC haberleri cekiliyor...")
        news_items = await collector.fetch_latest_news(['BTC'], lookback_hours=24)

        if news_items:
            print(f"[OK] {len(news_items)} haber bulundu!")

            # Ilk 3 haberi goster
            for i, item in enumerate(news_items[:3], 1):
                print(f"\n   Haber {i}:")
                print(f"   Baslik: {item.title[:80]}...")
                print(f"   Kaynak: {item.source}")
                print(f"   Sentiment: {item.sentiment_score:.2f}")
                print(f"   Etki Skoru: {item.impact_score:.2f}")
                print(f"   Guven Skoru: {item.trust_score:.2f}")
                print(f"   Yuksek Etki: {'Evet' if item.is_high_impact else 'Hayir'}")

            # Genel sentiment
            sentiment = await collector.get_aggregated_sentiment('BTC', 24)
            print(f"\n   Genel Sentiment: {sentiment['average_sentiment']:.2f}")
            print(f"   Pozitif Haberler: {sentiment['positive_count']}")
            print(f"   Negatif Haberler: {sentiment['negative_count']}")
            print(f"   Yuksek Etkili: {sentiment['high_impact_count']}")
            print()

            return sentiment
        else:
            print("[WARNING] Haber bulunamadi")
            print()
            return None

    except Exception as e:
        print(f"[ERROR] Hata: {e}")
        import traceback
        traceback.print_exc()
        print()
        return None


async def test_full_cycle():
    """Test 3: Tam trading cycle"""
    print("Test 3: Tam Trading Cycle")
    print("-" * 80)

    try:
        from data_layer.market_collector import MarketDataCollector
        from data_layer.news_collector import NewsCollector
        from data_layer.data_validator import DataValidator
        from signal_layer.technical_engine import TechnicalEngine
        from signal_layer.signal_fusion import SignalFusion
        from ai_engine.decision_model import AIDecisionEngine
        from risk_engine.risk_gatekeeper import RiskGatekeeper

        symbol = 'BTC/USDT'

        # 1. Market data
        print("1. Market verisi cekiliyor...")
        market_collector = MarketDataCollector({
            'primary_source': 'binance',
            'max_latency_ms': 1000
        })

        df = await market_collector.fetch_ohlcv(symbol, '1h', 200)
        if df is None:
            print("[ERROR] Market verisi cekilemedi")
            return

        # Validate
        validator = DataValidator({'min_quality_score': 0.8})
        valid, score, msg = validator.validate_market_data(df)
        print(f"   Veri kalitesi: {score:.2f} - {msg}")

        if not valid:
            print("[ERROR] Veri kalitesi dusuk")
            return

        # 2. Technical signals
        print("2. Teknik analiz yapiliyor...")
        tech_engine = TechnicalEngine({
            'min_confirming_indicators': 2,
            'volatility_filter': True
        })

        tech_signal = tech_engine.generate_signal(df)
        print(f"   Teknik Sinyal: {tech_signal.signal}")
        print(f"   Guven: {tech_signal.confidence:.2f}")
        print(f"   Gostergeler: {tech_signal.indicators_agreeing}/{tech_signal.indicators_total}")

        # 3. News sentiment
        print("3. Haber analizi yapiliyor...")
        news_collector = NewsCollector({'trust_score_threshold': 0.7})
        news_sentiment = await news_collector.get_aggregated_sentiment('BTC', 24)
        print(f"   Haber Sentiment: {news_sentiment['average_sentiment']:.2f}")
        print(f"   Haber Sayisi: {news_sentiment['news_count']}")

        # 4. Signal fusion
        print("4. Sinyaller birlestiriliyor...")
        fusion = SignalFusion({
            'weights': {'technical': 0.4, 'news': 0.2, 'onchain': 0.2, 'momentum': 0.2},
            'min_confidence_threshold': 0.70
        })

        fused = fusion.fuse_signals(
            tech_signal.__dict__,
            news_sentiment,
            None  # On-chain yok simdilik
        )

        print(f"   Birlesik Sinyal: {fused.final_signal}")
        print(f"   Guven: {fused.confidence:.2f}")

        # 5. AI decision
        print("5. AI karar veriyor...")
        ai_engine = AIDecisionEngine({
            'model_type': 'rule_based',
            'min_confidence_threshold': 0.70
        })

        latest = df.iloc[-1]
        market_data = {
            'current_price': float(latest['close']),
            'rsi': float(latest.get('rsi', 50)),
            'macd_diff': float(latest.get('macd_diff', 0)),
            'atr_pct': float(latest.get('atr_pct', 2)),
            'volatility': 'high' if latest.get('atr_pct', 0) > 5 else 'normal'
        }

        decision = ai_engine.make_decision(symbol, fused.__dict__, market_data, [])

        print(f"   AI Karar: {decision.action}")
        print(f"   Guven: {decision.confidence:.2f}")
        if decision.stop_loss:
            print(f"   Stop-loss: ${decision.stop_loss:,.2f}")
            print(f"   Take-profit 1: ${decision.take_profit_1:,.2f}")
        print(f"   Sebep: {decision.reasoning}")

        # 6. Risk check
        print("6. Risk kontrol yapiliyor...")
        risk_gatekeeper = RiskGatekeeper('config/risk_rules.yaml', 10000)

        if decision.action != 'HOLD':
            result = risk_gatekeeper.approve_trade(
                decision.__dict__,
                [],
                market_data
            )

            if result.approved:
                print(f"   [ONAYLANDI] {result.reason}")
                print(f"   Pozisyon boyutu: {result.modified_position_size:.2f}%")
                print(f"   Risk skoru: {result.risk_score:.2f}")
            else:
                print(f"   [REDDEDILDI] {result.reason}")
        else:
            print(f"   [HOLD] Islem yok")

        print()
        print("=" * 80)
        print("[OK] TAM CYCLE BASARILI!")
        print("=" * 80)

    except Exception as e:
        print(f"[ERROR] Hata: {e}")
        import traceback
        traceback.print_exc()


async def main():
    print("API anahtarlari yuklendi, testler basliyor...\n")

    # Test 1: Market data
    df = await test_market_data()

    # Test 2: News data
    if df is not None:
        await test_news_data()

    # Test 3: Full cycle
    if df is not None:
        await test_full_cycle()

    print("\nTum testler tamamlandi!")


if __name__ == "__main__":
    asyncio.run(main())
