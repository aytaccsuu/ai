from ai_engine.groq_decision_engine import GroqDecisionEngine
import logging
import json
import sys

# Configure logging to see all details
logging.basicConfig(level=logging.INFO, stream=sys.stdout)
logger = logging.getLogger("DebugDecision")

def test_decision():
    print("="*50)
    print("🧪 TESTING GROQ DECISION ENGINE")
    print("="*50)

    try:
        engine = GroqDecisionEngine()
        print("✅ Engine Initialized")
    except Exception as e:
        print(f"❌ Engine Init Failed: {e}")
        return

    # Dummy Data representing a "Good" setup to tempt the AI
    # Double Bottom, RSI oversold but turning up, Support nearby
    symbol = "BTC/USDT"
    price = 42000.0
    
    indicators = {
        'rsi': 35.0, # Oversold
        'sma_20': 43000.0,
        'sma_50': 44000.0,
        'price_change_24h_pct': -5.0,
        'patterns': {
            'score': 65,
            'bullish': ['Double Bottom', 'Bullish Divergence'],
            'bearish': [],
            'neutral': []
        },
        'market_sentiment': {
            'fear_greed': {'value': 20, 'turkish_class': 'Extreme Fear', 'score': -80, 'advice': 'BUY opportunity'},
            'btc_dominance': 55.0
        },
        'whale_activity': {
            'has_whale_activity': True,
            'signal': 'BUY',
            'score': 85,
            'reason': 'Large accumulation detected'
        },
        'chart_analysis': {
            'support_levels': [41500.0, 40000.0],
            'resistance_levels': [43500.0, 45000.0]
        }
    }

    portfolio = {
        'balance_usd': 1000.0,
        'open_positions': 0,
        'max_positions': 5
    }

    print("\n🔍 Requesting Analysis...")
    decision = engine.make_trading_decision(
        symbol=symbol,
        current_price=price,
        indicators=indicators,
        market_context={},
        portfolio_state=portfolio
    )

    print("\n📝 DECISION OUTPUT:")
    if decision:
        print(json.dumps(decision, indent=2))
        
        print("\n🧐 ANALYSIS:")
        print(f"Action: {decision.get('action')}")
        print(f"Confidence: {decision.get('confidence')}")
        print(f"Reasoning: {decision.get('reasoning')}")
    else:
        print("❌ No decision returned (None)")

if __name__ == "__main__":
    test_decision()
