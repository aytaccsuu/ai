"""
Test Binance-style chart generation
"""
from chart_analyzer import ChartAnalyzer
import ccxt
from datetime import datetime

# Initialize
analyzer = ChartAnalyzer()
exchange = ccxt.binance()

# Fetch real data for BTC
print("Fetching BTC data from Binance...")
ohlcv = exchange.fetch_ohlcv('BTC/USDT', '1h', limit=200)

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

# Create Binance-style chart
print("Creating Binance-style chart...")
result = analyzer.analyze_chart_with_ai(
    symbol='BTC_USDT',
    ohlcv_data=ohlcv_data,
    indicators={}
)

print(f"\n✅ Chart created: {result['chart_path']}")
print(f"Current Price: ${result['current_price']:,.2f}")
print(f"Support Levels: {[f'${s:,.2f}' for s in result['support_levels']]}")
print(f"Resistance Levels: {[f'${r:,.2f}' for r in result['resistance_levels']]}")
