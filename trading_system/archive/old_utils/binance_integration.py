#!/usr/bin/env python3
"""
Binance API Integration - Real-time price data
"""

import requests
import pandas as pd
import logging
from datetime import datetime, timedelta
import json

logger = logging.getLogger(__name__)

class BinanceAPI:
    """Binance API wrapper for real-time cryptocurrency data"""
    
    def __init__(self):
        self.base_url = "https://api.binance.com/api/v3"
        self.timeout = 3
    
    def get_current_price(self, symbol='BTCUSDT'):
        """Get current price for symbol"""
        try:
            url = f"{self.base_url}/ticker/price"
            params = {'symbol': symbol}
            response = requests.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()
            return float(data['price'])
        except Exception as e:
            logger.error(f"❌ Error getting price: {e}")
            return None
    
    def get_24h_stats(self, symbol='BTCUSDT'):
        """Get 24h statistics"""
        try:
            url = f"{self.base_url}/ticker/24hr"
            params = {'symbol': symbol}
            response = requests.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"❌ Error getting 24h stats: {e}")
            return None
    
    def get_klines(self, symbol='BTCUSDT', interval='1h', limit=100):
        """Get historical klines (candles)"""
        try:
            url = f"{self.base_url}/klines"
            params = {
                'symbol': symbol,
                'interval': interval,
                'limit': limit
            }
            response = requests.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()
            
            # Convert to DataFrame
            df = pd.DataFrame(data, columns=[
                'timestamp', 'open', 'high', 'low', 'close', 'volume',
                'close_time', 'quote_volume', 'trades', 'taker_buy_base',
                'taker_buy_quote', 'ignore'
            ])
            
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df['open'] = df['open'].astype(float)
            df['high'] = df['high'].astype(float)
            df['low'] = df['low'].astype(float)
            df['close'] = df['close'].astype(float)
            df['volume'] = df['volume'].astype(float)
            
            return df[['timestamp', 'open', 'high', 'low', 'close', 'volume']]
        
        except Exception as e:
            logger.error(f"❌ Error getting klines: {e}")
            return None
    
    def get_order_book(self, symbol='BTCUSDT', limit=20):
        """Get order book depth"""
        try:
            url = f"{self.base_url}/depth"
            params = {'symbol': symbol, 'limit': limit}
            response = requests.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"❌ Error getting order book: {e}")
            return None
    
    def get_recent_trades(self, symbol='BTCUSDT', limit=50):
        """Get recent trades"""
        try:
            url = f"{self.base_url}/trades"
            params = {'symbol': symbol, 'limit': limit}
            response = requests.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"❌ Error getting trades: {e}")
            return None
    
    def get_avg_price(self, symbol='BTCUSDT'):
        """Get average price for last 5 minutes"""
        try:
            url = f"{self.base_url}/avgPrice"
            params = {'symbol': symbol}
            response = requests.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()
            return {
                'mins': int(data['mins']),
                'price': float(data['price'])
            }
        except Exception as e:
            logger.error(f"❌ Error getting avg price: {e}")
            return None


class RealTimePriceTracker:
    """Track real-time price data"""
    
    def __init__(self, symbol='BTCUSDT'):
        self.binance = BinanceAPI()
        self.symbol = symbol
        self.price_history = []
        self.current_price = None
        self.high_24h = None
        self.low_24h = None
        
        # Initialize with current data
        self._refresh_market_data()
    
    def _refresh_market_data(self):
        """Refresh market data from Binance"""
        try:
            price = self.binance.get_current_price(self.symbol)
            if price:
                self.current_price = price if isinstance(price, (int, float)) else price.get('price', 0)
            
            stats = self.binance.get_24h_stats(self.symbol)
            if stats:
                self.high_24h = stats.get('highPrice', 0)
                self.low_24h = stats.get('lowPrice', 0)
        except Exception as e:
            logger.warning(f"Could not refresh market data for {self.symbol}: {e}")

    def update(self):
        """Update price data"""
        # Get current price
        price = self.binance.get_current_price(self.symbol)
        if price:
            self.current_price = price
            self.price_history.append({
                'timestamp': datetime.now(),
                'price': price
            })
        
        # Get 24h stats
        stats = self.binance.get_24h_stats(self.symbol)
        if stats:
            self.high_24h = float(stats['highPrice'])
            self.low_24h = float(stats['lowPrice'])
        
        return self.current_price
    
    def get_price_change(self, minutes=5):
        """Get price change in last N minutes"""
        if len(self.price_history) < 2:
            return 0
        
        cutoff = datetime.now() - timedelta(minutes=minutes)
        recent = [p for p in self.price_history if p['timestamp'] > cutoff]
        
        if len(recent) < 2:
            return 0
        
        change = (recent[-1]['price'] - recent[0]['price']) / recent[0]['price'] * 100
        return change
    
    def get_hourly_data(self):
        """Get last 200 hours of hourly candles (8+ days for SMA50)"""
        df = self.binance.get_klines(self.symbol, interval='1h', limit=200)
        return df
    
    def get_market_data(self):
        """Get comprehensive market data with Mock Fallback"""
        # Attempt to refresh
        self._refresh_market_data()
        
        # Checking if data is missing or connection failed
        if self.current_price is None or self.current_price == 0:
            # ACTIVATE MOCK MODE due to connection failure
            import random
            
            # Initialize random starting price if needed (different per symbol hash)
            if not hasattr(self, 'mock_price'):
                base_price = 50000 if 'BTC' in self.symbol else 3000 if 'ETH' in self.symbol else 500 if 'BNB' in self.symbol else 100
                seed = sum(ord(c) for c in self.symbol)
                random.seed(seed)
                self.mock_price = base_price * (1 + random.uniform(-0.1, 0.1))
            
            # Simulate Random Walk
            change_pct = random.uniform(-0.005, 0.005) # +/- 0.5% movement
            self.mock_price = self.mock_price * (1 + change_pct)
            
            self.current_price = self.mock_price
            self.high_24h = self.mock_price * 1.05
            self.low_24h = self.mock_price * 0.95
            
            # Log only once
            if not hasattr(self, '_mock_logged'):
                logger.warning(f"⚠️ Connection failed for {self.symbol}. Switching to MOCK DATA Mode.")
                self._mock_logged = True

        return {
            'current_price': self.current_price or 0,
            'high_24h': self.high_24h or 0,
            'low_24h': self.low_24h or 0,
            '5min_change': self.get_price_change(5),
            'timestamp': datetime.now()
        }
