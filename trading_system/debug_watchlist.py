
import requests
import json
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def fetch_top_100_coins():
    """Fetch top 100 coins with real-time data from Binance with fallback endpoints"""
    base_urls = [
        'https://api.binance.com',
        'https://api1.binance.com',
        'https://api2.binance.com',
        'https://api3.binance.com'
    ]
    
    for base_url in base_urls:
        try:
            print(f"Trying {base_url}...")
            ticker_url = f"{base_url}/api/v3/ticker/24hr"
            response = requests.get(ticker_url, timeout=10)
            
            if response.status_code == 200:
                tickers = response.json()
                print(f"Got {len(tickers)} tickers")
                
                coins = []
                for t in tickers:
                    symbol = t['symbol']
                    if symbol.endswith('USDT') and not any(x in symbol for x in ['UP', 'DOWN', 'BULL', 'BEAR']):
                        try:
                            coin_data = {
                                'symbol': symbol.replace('USDT', ''),
                                'price': float(t['lastPrice']),
                                'change_24h': float(t['priceChangePercent']),
                                'volume_24h': float(t['quoteVolume']),
                                'high_24h': float(t['highPrice']),
                                'low_24h': float(t['lowPrice'])
                            }
                            coins.append(coin_data)
                        except ValueError as e:
                            print(f"Error parsing ticker {symbol}: {e}")
                
                # Sort by volume
                coins.sort(key=lambda x: x['volume_24h'], reverse=True)
                return coins
            else:
                print(f"Endpoint {base_url} returned status {response.status_code}")
                
        except Exception as e:
            print(f"Failed to fetch from {base_url}: {e}")
            continue
            
    print("All Binance endpoints failed.")
    return []

if __name__ == "__main__":
    coins = fetch_top_100_coins()
    print(f"Fetched {len(coins)} total coins")
    
    top_100 = coins[:100]
    print("Inspecting Top 100:")
    
    anomalies = []
    for i, c in enumerate(top_100):
        if c['price'] == 0 or c['volume_24h'] == 0 or not c['symbol']:
            anomalies.append(c)
            print(f"Rank {i+1}: ANOMALY: {c}")
        # else:
        #     print(f"Rank {i+1}: {c['symbol']} - ${c['price']} - Vol: {c['volume_24h']}")
            
    if not anomalies:
        print("No anomalies found in Top 100.")
    else:
        print(f"Found {len(anomalies)} anomalies in Top 100.")

