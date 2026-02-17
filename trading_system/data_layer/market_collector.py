"""
Market Data Collector
Collects OHLCV, order book, funding rates from exchanges
"""

import ccxt
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging
from dataclasses import dataclass
import asyncio
import aiohttp

logger = logging.getLogger(__name__)


@dataclass
class MarketData:
    """Market data structure"""
    symbol: str
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
    source: str
    latency_ms: float
    quality_score: float


class MarketDataCollector:
    """
    Collects real-time and historical market data from exchanges
    """

    def __init__(self, config: Dict):
        self.config = config
        self.primary_exchange = self._init_exchange(config['primary_source'])
        self.backup_exchanges = [
            self._init_exchange(source) for source in config.get('backup_sources', [])
        ]
        self.max_latency_ms = config.get('max_latency_ms', 1000)
        self.reliability_threshold = config.get('reliability_threshold', 0.95)

        # Data quality tracking
        self.data_quality_scores = {}

    def _init_exchange(self, exchange_name: str):
        """Initialize exchange connection"""
        try:
            exchange_class = getattr(ccxt, exchange_name)
            return exchange_class({
                'enableRateLimit': True,
                'timeout': 10000,
            })
        except Exception as e:
            logger.error(f"Failed to initialize {exchange_name}: {e}")
            return None

    async def fetch_ohlcv(
        self,
        symbol: str,
        timeframe: str = '1h',
        limit: int = 100
    ) -> Optional[pd.DataFrame]:
        """
        Fetch OHLCV data with automatic fallback

        Args:
            symbol: Trading pair (e.g., 'BTC/USDT')
            timeframe: Candle timeframe ('1m', '5m', '1h', '1d')
            limit: Number of candles to fetch

        Returns:
            DataFrame with OHLCV data or None if failed
        """
        start_time = datetime.now()

        # Try primary exchange first
        data = await self._fetch_from_exchange(
            self.primary_exchange,
            symbol,
            timeframe,
            limit,
            source='primary'
        )

        if data is not None:
            latency = (datetime.now() - start_time).total_seconds() * 1000
            if latency <= self.max_latency_ms:
                return data
            else:
                logger.warning(f"Primary exchange latency too high: {latency}ms")

        # Fallback to backup exchanges
        for backup_exchange in self.backup_exchanges:
            data = await self._fetch_from_exchange(
                backup_exchange,
                symbol,
                timeframe,
                limit,
                source='backup'
            )
            if data is not None:
                return data

        logger.error(f"Failed to fetch OHLCV for {symbol} from all sources")
        return None

    async def _fetch_from_exchange(
        self,
        exchange,
        symbol: str,
        timeframe: str,
        limit: int,
        source: str
    ) -> Optional[pd.DataFrame]:
        """Fetch OHLCV from specific exchange"""
        if exchange is None:
            return None

        try:
            ohlcv = exchange.fetch_ohlcv(symbol, timeframe, limit=limit)

            df = pd.DataFrame(
                ohlcv,
                columns=['timestamp', 'open', 'high', 'low', 'close', 'volume']
            )
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df['source'] = source

            # Calculate quality score
            quality_score = self._calculate_quality_score(df)
            df['quality_score'] = quality_score

            logger.info(
                f"Fetched {len(df)} candles for {symbol} from {exchange.id} "
                f"(quality: {quality_score:.2f})"
            )

            return df

        except Exception as e:
            logger.error(f"Error fetching from {exchange.id}: {e}")
            return None

    def _calculate_quality_score(self, df: pd.DataFrame) -> float:
        """
        Calculate data quality score (0-1)

        Checks:
        - Missing values
        - Data completeness
        - Price consistency
        """
        if df.empty:
            return 0.0

        score = 1.0

        # Check for missing values
        missing_pct = df.isnull().sum().sum() / (len(df) * len(df.columns))
        score -= missing_pct * 0.5

        # Check for zero/negative prices
        invalid_prices = (
            (df['open'] <= 0).sum() +
            (df['high'] <= 0).sum() +
            (df['low'] <= 0).sum() +
            (df['close'] <= 0).sum()
        )
        if invalid_prices > 0:
            score -= 0.3

        # Check high >= low
        if (df['high'] < df['low']).any():
            score -= 0.2

        # Check volume
        if (df['volume'] < 0).any():
            score -= 0.1

        return max(0.0, min(1.0, score))

    async def fetch_orderbook(
        self,
        symbol: str,
        limit: int = 20
    ) -> Optional[Dict]:
        """
        Fetch order book data

        Returns:
            {
                'bids': [[price, volume], ...],
                'asks': [[price, volume], ...],
                'timestamp': datetime,
                'spread': float,
                'imbalance': float  # bid volume / ask volume
            }
        """
        try:
            orderbook = self.primary_exchange.fetch_order_book(symbol, limit)

            bids = orderbook['bids']
            asks = orderbook['asks']

            if not bids or not asks:
                logger.warning(f"Empty orderbook for {symbol}")
                return None

            best_bid = bids[0][0]
            best_ask = asks[0][0]
            spread = best_ask - best_bid

            # Calculate order book imbalance
            total_bid_volume = sum([bid[1] for bid in bids])
            total_ask_volume = sum([ask[1] for ask in asks])
            imbalance = total_bid_volume / total_ask_volume if total_ask_volume > 0 else 1.0

            return {
                'symbol': symbol,
                'bids': bids,
                'asks': asks,
                'timestamp': datetime.now(),
                'spread': spread,
                'spread_pct': (spread / best_bid) * 100,
                'imbalance': imbalance
            }

        except Exception as e:
            logger.error(f"Error fetching orderbook for {symbol}: {e}")
            return None

    async def fetch_funding_rate(self, symbol: str) -> Optional[Dict]:
        """
        Fetch futures funding rate (if applicable)

        Returns:
            {
                'symbol': str,
                'funding_rate': float,
                'next_funding_time': datetime,
                'timestamp': datetime
            }
        """
        try:
            if hasattr(self.primary_exchange, 'fetch_funding_rate'):
                funding = self.primary_exchange.fetch_funding_rate(symbol)
                return {
                    'symbol': symbol,
                    'funding_rate': funding.get('fundingRate', 0),
                    'next_funding_time': datetime.fromtimestamp(
                        funding.get('fundingTimestamp', 0) / 1000
                    ),
                    'timestamp': datetime.now()
                }
            else:
                logger.debug(f"Exchange {self.primary_exchange.id} doesn't support funding rates")
                return None

        except Exception as e:
            logger.error(f"Error fetching funding rate for {symbol}: {e}")
            return None

    async def get_latest_price(self, symbol: str) -> Optional[float]:
        """Get latest price for symbol"""
        try:
            ticker = self.primary_exchange.fetch_ticker(symbol)
            return ticker.get('last')
        except Exception as e:
            logger.error(f"Error fetching latest price for {symbol}: {e}")
            return None

    async def get_24h_stats(self, symbol: str) -> Optional[Dict]:
        """
        Get 24h trading statistics

        Returns:
            {
                'volume_24h': float,
                'high_24h': float,
                'low_24h': float,
                'change_24h_pct': float,
                'trades_count': int
            }
        """
        try:
            ticker = self.primary_exchange.fetch_ticker(symbol)

            return {
                'symbol': symbol,
                'volume_24h': ticker.get('quoteVolume', 0),
                'high_24h': ticker.get('high', 0),
                'low_24h': ticker.get('low', 0),
                'change_24h_pct': ticker.get('percentage', 0),
                'trades_count': ticker.get('info', {}).get('count', 0),
                'timestamp': datetime.now()
            }

        except Exception as e:
            logger.error(f"Error fetching 24h stats for {symbol}: {e}")
            return None

    def validate_data(self, data: pd.DataFrame) -> bool:
        """
        Validate market data quality

        Returns:
            True if data meets quality standards
        """
        if data is None or data.empty:
            return False

        quality_score = self._calculate_quality_score(data)

        if quality_score < self.config.get('min_quality_score', 0.8):
            logger.warning(f"Data quality too low: {quality_score:.2f}")
            return False

        return True


# Example usage
if __name__ == "__main__":
    import asyncio
    from dotenv import load_dotenv

    load_dotenv()

    config = {
        'primary_source': 'binance',
        'backup_sources': ['bybit'],
        'max_latency_ms': 1000,
        'reliability_threshold': 0.95
    }

    collector = MarketDataCollector(config)

    async def test():
        # Fetch OHLCV
        df = await collector.fetch_ohlcv('BTC/USDT', '1h', 100)
        print(df.head() if df is not None else "Failed to fetch OHLCV")

        # Fetch orderbook
        orderbook = await collector.fetch_orderbook('BTC/USDT')
        print(f"Orderbook spread: {orderbook['spread_pct']:.4f}%" if orderbook else "Failed")

        # Get 24h stats
        stats = await collector.get_24h_stats('BTC/USDT')
        print(f"24h change: {stats['change_24h_pct']:.2f}%" if stats else "Failed")

    asyncio.run(test())
