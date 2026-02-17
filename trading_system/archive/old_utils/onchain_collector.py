"""
On-Chain Data Collector
Collects blockchain data: whale transactions, exchange flows, network activity
"""

import requests
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging
from dataclasses import dataclass
import asyncio
import aiohttp
import os

logger = logging.getLogger(__name__)


@dataclass
class WhaleTransaction:
    """Whale transaction structure"""
    tx_hash: str
    from_address: str
    to_address: str
    amount: float
    amount_usd: float
    timestamp: datetime
    is_exchange_inflow: bool
    is_exchange_outflow: bool
    symbol: str


@dataclass
class ExchangeFlow:
    """Exchange flow data"""
    exchange: str
    symbol: str
    inflow: float
    outflow: float
    net_flow: float  # negative = outflow > inflow (bullish)
    timestamp: datetime


@dataclass
class NetworkMetrics:
    """Network activity metrics"""
    symbol: str
    active_addresses: int
    transaction_count: int
    average_fee: float
    hash_rate: Optional[float]  # For PoW chains
    timestamp: datetime


class OnChainCollector:
    """
    Collects on-chain data from multiple blockchain analytics sources
    """

    def __init__(self, config: Dict):
        self.config = config
        self.glassnode_api_key = os.getenv('GLASSNODE_API_KEY')
        self.whale_threshold_usd = config.get('whale_threshold_usd', 1000000)

        # Known exchange addresses (simplified - in production use a comprehensive list)
        self.exchange_addresses = {
            'binance': ['0x...', '0x...'],  # Add real addresses
            'coinbase': ['0x...', '0x...'],
            'kraken': ['0x...', '0x...'],
            'huobi': ['0x...', '0x...']
        }

    async def fetch_whale_transactions(
        self,
        symbol: str,
        lookback_hours: int = 24,
        min_amount_usd: Optional[float] = None
    ) -> List[WhaleTransaction]:
        """
        Fetch large transactions (whale movements)

        Args:
            symbol: Cryptocurrency symbol (e.g., 'BTC', 'ETH')
            lookback_hours: Time window to fetch
            min_amount_usd: Minimum transaction amount in USD

        Returns:
            List of WhaleTransaction objects
        """
        min_amount = min_amount_usd or self.whale_threshold_usd

        try:
            # In production, use real blockchain API
            # Example: Glassnode, Nansen, Whale Alert API
            whale_txs = await self._fetch_from_whale_alert(symbol, lookback_hours, min_amount)

            logger.info(f"Found {len(whale_txs)} whale transactions for {symbol}")
            return whale_txs

        except Exception as e:
            logger.error(f"Error fetching whale transactions: {e}")
            return []

    async def _fetch_from_whale_alert(
        self,
        symbol: str,
        lookback_hours: int,
        min_amount_usd: float
    ) -> List[WhaleTransaction]:
        """
        Fetch from Whale Alert API (or similar)
        NOTE: This is a placeholder - implement with real API
        """
        # Placeholder implementation
        # In production, replace with actual API call
        return []

    async def fetch_exchange_flows(
        self,
        symbol: str,
        timeframe_hours: int = 24
    ) -> Dict[str, ExchangeFlow]:
        """
        Fetch exchange inflow/outflow data

        Returns:
            Dictionary of exchange flows by exchange name
            {
                'binance': ExchangeFlow(...),
                'coinbase': ExchangeFlow(...),
                ...
            }
        """
        try:
            flows = {}

            # Fetch from Glassnode if available
            if self.glassnode_api_key:
                flows = await self._fetch_flows_from_glassnode(symbol, timeframe_hours)

            logger.info(f"Fetched exchange flows for {len(flows)} exchanges")
            return flows

        except Exception as e:
            logger.error(f"Error fetching exchange flows: {e}")
            return {}

    async def _fetch_flows_from_glassnode(
        self,
        symbol: str,
        timeframe_hours: int
    ) -> Dict[str, ExchangeFlow]:
        """
        Fetch exchange flows from Glassnode

        Endpoint: /v1/metrics/transactions/transfers_volume_exchanges_net
        """
        flows = {}

        try:
            # Example Glassnode API call
            url = f"https://api.glassnode.com/v1/metrics/transactions/transfers_volume_exchanges_net"
            params = {
                'a': symbol.upper(),
                'api_key': self.glassnode_api_key,
                'i': '24h',  # 24 hour interval
                's': int((datetime.now() - timedelta(hours=timeframe_hours)).timestamp())
            }

            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()

                        # Parse response
                        if data:
                            latest = data[-1]  # Get latest data point
                            net_flow = latest['v']

                            flows['all_exchanges'] = ExchangeFlow(
                                exchange='all_exchanges',
                                symbol=symbol,
                                inflow=0,  # Not provided separately
                                outflow=0,
                                net_flow=net_flow,
                                timestamp=datetime.fromtimestamp(latest['t'])
                            )
                    else:
                        logger.warning(f"Glassnode API error: {response.status}")

        except Exception as e:
            logger.error(f"Error fetching from Glassnode: {e}")

        return flows

    async def fetch_network_metrics(self, symbol: str) -> Optional[NetworkMetrics]:
        """
        Fetch network activity metrics

        Returns:
            NetworkMetrics object with current network statistics
        """
        try:
            if self.glassnode_api_key:
                metrics = await self._fetch_network_from_glassnode(symbol)
                return metrics
            else:
                logger.warning("No API key for on-chain data providers")
                return None

        except Exception as e:
            logger.error(f"Error fetching network metrics: {e}")
            return None

    async def _fetch_network_from_glassnode(self, symbol: str) -> Optional[NetworkMetrics]:
        """Fetch network metrics from Glassnode"""
        try:
            # Fetch active addresses
            active_addresses = await self._fetch_glassnode_metric(
                'addresses/active_count',
                symbol
            )

            # Fetch transaction count
            tx_count = await self._fetch_glassnode_metric(
                'transactions/count',
                symbol
            )

            # Fetch average fees
            avg_fee = await self._fetch_glassnode_metric(
                'fees/volume_mean',
                symbol
            )

            # Fetch hash rate (for PoW chains)
            hash_rate = None
            if symbol.upper() in ['BTC', 'ETH', 'LTC']:
                hash_rate = await self._fetch_glassnode_metric(
                    'mining/hash_rate_mean',
                    symbol
                )

            return NetworkMetrics(
                symbol=symbol,
                active_addresses=int(active_addresses or 0),
                transaction_count=int(tx_count or 0),
                average_fee=float(avg_fee or 0),
                hash_rate=hash_rate,
                timestamp=datetime.now()
            )

        except Exception as e:
            logger.error(f"Error fetching network metrics from Glassnode: {e}")
            return None

    async def _fetch_glassnode_metric(
        self,
        metric_path: str,
        symbol: str
    ) -> Optional[float]:
        """Generic Glassnode metric fetcher"""
        try:
            url = f"https://api.glassnode.com/v1/metrics/{metric_path}"
            params = {
                'a': symbol.upper(),
                'api_key': self.glassnode_api_key,
                'i': '24h'
            }

            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        if data:
                            return data[-1]['v']  # Latest value
                    else:
                        logger.debug(f"Glassnode metric {metric_path} error: {response.status}")

        except Exception as e:
            logger.debug(f"Error fetching Glassnode metric {metric_path}: {e}")

        return None

    def analyze_exchange_flows(self, flows: Dict[str, ExchangeFlow]) -> Dict:
        """
        Analyze exchange flows and generate signals

        Returns:
            {
                'signal': 'BULLISH' | 'BEARISH' | 'NEUTRAL',
                'confidence': float,
                'total_net_flow': float,
                'interpretation': str
            }
        """
        if not flows:
            return {
                'signal': 'NEUTRAL',
                'confidence': 0.0,
                'total_net_flow': 0.0,
                'interpretation': 'No flow data available'
            }

        # Calculate total net flow
        total_net_flow = sum(flow.net_flow for flow in flows.values())

        # Interpretation:
        # Negative net flow = More outflow than inflow = Accumulation = BULLISH
        # Positive net flow = More inflow than outflow = Distribution = BEARISH

        if total_net_flow < -10000:  # Significant outflow
            signal = 'BULLISH'
            confidence = min(abs(total_net_flow) / 100000, 0.8)
            interpretation = "Large exchange outflows detected - accumulation phase"

        elif total_net_flow > 10000:  # Significant inflow
            signal = 'BEARISH'
            confidence = min(total_net_flow / 100000, 0.8)
            interpretation = "Large exchange inflows detected - distribution phase"

        else:
            signal = 'NEUTRAL'
            confidence = 0.3
            interpretation = "Balanced exchange flows - no clear signal"

        return {
            'signal': signal,
            'confidence': confidence,
            'total_net_flow': total_net_flow,
            'interpretation': interpretation
        }

    def analyze_whale_activity(self, whale_txs: List[WhaleTransaction]) -> Dict:
        """
        Analyze whale transactions and generate signals

        Returns:
            {
                'signal': 'BULLISH' | 'BEARISH' | 'NEUTRAL',
                'confidence': float,
                'whale_count': int,
                'total_amount_usd': float,
                'interpretation': str
            }
        """
        if not whale_txs:
            return {
                'signal': 'NEUTRAL',
                'confidence': 0.0,
                'whale_count': 0,
                'total_amount_usd': 0.0,
                'interpretation': 'No whale activity detected'
            }

        # Count exchange flows
        exchange_inflows = sum(1 for tx in whale_txs if tx.is_exchange_inflow)
        exchange_outflows = sum(1 for tx in whale_txs if tx.is_exchange_outflow)

        total_amount = sum(tx.amount_usd for tx in whale_txs)

        # More outflows = bullish (whales accumulating)
        # More inflows = bearish (whales selling)

        if exchange_outflows > exchange_inflows * 1.5:
            signal = 'BULLISH'
            confidence = 0.6
            interpretation = f"Whales moving {exchange_outflows} large transfers off exchanges - accumulation"

        elif exchange_inflows > exchange_outflows * 1.5:
            signal = 'BEARISH'
            confidence = 0.6
            interpretation = f"Whales moving {exchange_inflows} large transfers to exchanges - distribution"

        else:
            signal = 'NEUTRAL'
            confidence = 0.3
            interpretation = "Whale activity is balanced"

        return {
            'signal': signal,
            'confidence': confidence,
            'whale_count': len(whale_txs),
            'total_amount_usd': total_amount,
            'exchange_inflows': exchange_inflows,
            'exchange_outflows': exchange_outflows,
            'interpretation': interpretation
        }

    def analyze_network_health(self, metrics: NetworkMetrics) -> Dict:
        """
        Analyze network health and activity

        Returns:
            {
                'health_score': float (0-1),
                'is_healthy': bool,
                'interpretation': str
            }
        """
        if not metrics:
            return {
                'health_score': 0.0,
                'is_healthy': False,
                'interpretation': 'No network data available'
            }

        health_score = 0.5  # Base score

        # Active addresses (more = better)
        if metrics.active_addresses > 500000:
            health_score += 0.2
        elif metrics.active_addresses < 100000:
            health_score -= 0.2

        # Transaction count (more = better)
        if metrics.transaction_count > 200000:
            health_score += 0.2
        elif metrics.transaction_count < 50000:
            health_score -= 0.2

        # Hash rate (higher = more secure)
        if metrics.hash_rate and metrics.hash_rate > 0:
            health_score += 0.1

        health_score = max(0.0, min(1.0, health_score))

        is_healthy = health_score >= 0.6

        interpretation = f"Network health score: {health_score:.2f} - "
        if is_healthy:
            interpretation += "Strong network activity"
        else:
            interpretation += "Weak network activity"

        return {
            'health_score': health_score,
            'is_healthy': is_healthy,
            'interpretation': interpretation,
            'active_addresses': metrics.active_addresses,
            'transaction_count': metrics.transaction_count
        }


# Example usage
if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv()

    config = {
        'whale_threshold_usd': 1000000
    }

    collector = OnChainCollector(config)

    async def test():
        # Fetch exchange flows
        flows = await collector.fetch_exchange_flows('BTC', 24)
        if flows:
            analysis = collector.analyze_exchange_flows(flows)
            print(f"Exchange flow signal: {analysis['signal']}")
            print(f"Interpretation: {analysis['interpretation']}")

        # Fetch network metrics
        metrics = await collector.fetch_network_metrics('BTC')
        if metrics:
            health = collector.analyze_network_health(metrics)
            print(f"\nNetwork health: {health['health_score']:.2f}")
            print(f"Active addresses: {health['active_addresses']}")

    asyncio.run(test())
