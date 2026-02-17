"""
Tüm 100 coin için Binance-style grafikler oluştur
"""
from chart_analyzer import ChartAnalyzer
import ccxt
import time
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize
analyzer = ChartAnalyzer()
exchange = ccxt.binance()

# Top 100 coins to track
print("Fetching top 100 USDT pairs from Binance...")
markets = exchange.load_markets()
usdt_pairs = [symbol for symbol in markets.keys() 
              if symbol.endswith('/USDT') 
              and not any(x in symbol for x in ['UP/', 'DOWN/', 'BULL/', 'BEAR/'])]

# Sort by volume and get top 100
tickers = exchange.fetch_tickers()
usdt_tickers = [(symbol, tickers[symbol]['quoteVolume']) 
                for symbol in usdt_pairs if symbol in tickers]
usdt_tickers.sort(key=lambda x: x[1] if x[1] else 0, reverse=True)
top_100 = [symbol for symbol, _ in usdt_tickers[:100]]

print(f"\n🚀 Generating Binance-style charts for {len(top_100)} coins...\n")

success_count = 0
error_count = 0

for i, symbol in enumerate(top_100, 1):
    try:
        print(f"[{i}/{len(top_100)}] Processing {symbol}...", end=' ')
        
        # Fetch OHLCV data (200 candles, 1 hour timeframe)
        ohlcv = exchange.fetch_ohlcv(symbol, '1h', limit=200)
        
        # Convert to our format
        ohlcv_data = []
        for candle in ohlcv:
            ohlcv_data.append({
                'timestamp': candle[0],
                'open': candle[1],
                'high': candle[2],
                'low': candle[3],
                'close': candle[4],
                'volume': candle[5]
            })
        
        # Create chart
        result = analyzer.analyze_chart_with_ai(
            symbol=symbol.replace('/', '_'),
            ohlcv_data=ohlcv_data,
            indicators={}
        )
        
        print(f"✅ ${result['current_price']:,.2f}")
        success_count += 1
        
        # Rate limiting - Binance allows ~1200 requests/minute
        if i % 10 == 0:
            time.sleep(0.5)
            
    except Exception as e:
        print(f"❌ Error: {str(e)[:50]}")
        error_count += 1
        time.sleep(1)  # Wait longer on error

print(f"\n{'='*60}")
print(f"✅ Successfully created: {success_count} charts")
print(f"❌ Failed: {error_count} charts")
print(f"📊 Total: {success_count + error_count} coins processed")
print(f"{'='*60}")
print(f"\n🎉 All charts are now in Binance style!")
print(f"📂 Location: static/charts/")
