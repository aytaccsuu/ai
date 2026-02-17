"""
Test macro data sources
"""

import logging
logging.basicConfig(level=logging.INFO)

print("="*80)
print("TESTING MACRO DATA SOURCES")
print("="*80)

# Test 1: Macro Analyzer (DXY, VIX, etc.)
print("\n1. Testing Macro Analyzer...")
try:
    from macro_analyzer import MacroAnalyzer
    macro = MacroAnalyzer()
    macro_data = macro.get_macro_data()
    print(f"[OK] Macro data fetched: {len(macro_data)} items")
    for key, val in macro_data.items():
        if key != 'timestamp':
            print(f"  - {key}: {val}")
except Exception as e:
    print(f"[ERROR] Macro analyzer error: {e}")

# Test 2: Market Sentiment (Fear & Greed)
print("\n2. Testing Market Sentiment...")
try:
    from market_sentiment import MarketSentiment
    sentiment = MarketSentiment()
    fg = sentiment.get_fear_greed_index()
    if fg:
        print(f"[OK] Fear & Greed: {fg['value']}/100 - {fg['turkish_class']}")

    btc_dom = sentiment.get_btc_dominance()
    if btc_dom:
        print(f"[OK] BTC Dominance: {btc_dom['btc']}%")
except Exception as e:
    print(f"[ERROR] Market sentiment error: {e}")

# Test 3: Whale Tracker
print("\n3. Testing Whale Tracker...")
try:
    from whale_tracker import WhaleTracker
    whale = WhaleTracker()
    whale_data = whale.analyze_whale_activity()
    if whale_data:
        print(f"[OK] Whale sentiment: {whale_data['whale_sentiment']}")
        print(f"  Buy pressure: ${whale_data['buy_pressure_usd']:,.0f}")
        print(f"  Sell pressure: ${whale_data['sell_pressure_usd']:,.0f}")
except Exception as e:
    print(f"[ERROR] Whale tracker error: {e}")

# Test 4: News
print("\n4. Testing News Fetcher...")
try:
    from professional_dashboard_v2 import fetch_crypto_news
    news = fetch_crypto_news()
    if news:
        print(f"[OK] News fetched: {len(news)} items")
        for i, n in enumerate(news[:3], 1):
            print(f"  {i}. {n['title'][:60]}...")
    else:
        print("[ERROR] No news fetched")
except Exception as e:
    print(f"[ERROR] News fetcher error: {e}")

print("\n" + "="*80)
print("TEST COMPLETED")
print("="*80)
