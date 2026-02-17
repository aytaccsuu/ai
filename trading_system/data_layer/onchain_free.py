"""
Free On-Chain Data Collector
Uses free RPC endpoints - no paid API keys needed!
Supports: ETH, BSC, Arbitrum, Base, Solana
"""

import asyncio
import aiohttp
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class TokenTransfer:
    """Large token transfer (whale movement)"""
    tx_hash: str
    from_address: str
    to_address: str
    amount: float
    amount_usd: float
    token: str
    timestamp: datetime
    is_exchange_related: bool


@dataclass
class ExchangeFlowData:
    """Exchange inflow/outflow summary"""
    total_inflow: float
    total_outflow: float
    net_flow: float  # negative = accumulation (bullish)
    large_transfers: int
    timestamp: datetime


class FreeOnChainCollector:
    """
    On-chain data collector using FREE RPC endpoints
    No API keys required!
    """

    def __init__(self):
        # Free RPC endpoints (public nodes)
        self.rpc_endpoints = {
            'ethereum': [
                'https://eth.llamarpc.com',
                'https://rpc.ankr.com/eth',
                'https://ethereum.publicnode.com'
            ],
            'bsc': [
                'https://bsc-dataseed.binance.org',
                'https://rpc.ankr.com/bsc'
            ],
            'arbitrum': [
                'https://arb1.arbitrum.io/rpc',
                'https://rpc.ankr.com/arbitrum'
            ],
            'base': [
                'https://mainnet.base.org',
                'https://base.llamarpc.com'
            ]
        }

        # Known exchange addresses (sample - expand this list)
        self.exchange_addresses = {
            # Binance
            '0x28c6c06298d514db089934071355e5743bf21d60': 'binance_hot',
            '0x21a31ee1afc51d94c2efccaa2092ad1028285549': 'binance_cold',
            '0xdfd5293d8e347dfe59e90efd55b2956a1343963d': 'binance_hot_2',

            # Coinbase
            '0x71660c4005ba85c37ccec55d0c4493e66fe775d3': 'coinbase_1',
            '0x503828976d22510aad0201ac7ec88293211d23da': 'coinbase_2',

            # Kraken
            '0x2910543af39aba0cd09dbb2d50200b3e800a63d2': 'kraken_1',
            '0x0a869d79a7052c7f1b55a8ebabbea3420f0d1e13': 'kraken_2',

            # Bitfinex
            '0x1151314c646ce4e0efd76d1af4760ae66a9fe30f': 'bitfinex_1',
            '0x742d35cc6634c0532925a3b844bc454e4438f44e': 'bitfinex_2'
        }

        # Stablecoin contracts (USDT, USDC, etc.)
        self.stablecoin_addresses = {
            '0xdac17f958d2ee523a2206206994597c13d831ec7': 'USDT',
            '0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48': 'USDC',
            '0x6b175474e89094c44da98b954eedeac495271d0f': 'DAI',
            '0x4fabb145d64652a948d72533023f6e7a623c7c53': 'BUSD'
        }

        # Whale threshold (1M+ USDT)
        self.whale_threshold_usd = 1000000

    async def _rpc_call(self, chain: str, method: str, params: list) -> Optional[Dict]:
        """Make RPC call to blockchain node"""
        endpoints = self.rpc_endpoints.get(chain, [])

        for endpoint in endpoints:
            try:
                payload = {
                    "jsonrpc": "2.0",
                    "method": method,
                    "params": params,
                    "id": 1
                }

                async with aiohttp.ClientSession() as session:
                    async with session.post(
                        endpoint,
                        json=payload,
                        timeout=aiohttp.ClientTimeout(total=10)
                    ) as response:
                        if response.status == 200:
                            data = await response.json()
                            return data.get('result')
                        else:
                            logger.warning(f"RPC error from {endpoint}: {response.status}")

            except Exception as e:
                logger.debug(f"RPC call failed for {endpoint}: {e}")
                continue

        logger.warning(f"All RPC endpoints failed for {chain}")
        return None

    async def get_latest_block(self, chain: str = 'ethereum') -> Optional[int]:
        """Get latest block number"""
        result = await self._rpc_call(chain, 'eth_blockNumber', [])

        if result:
            return int(result, 16)
        return None

    async def get_block_transactions(
        self,
        chain: str,
        block_number: int
    ) -> List[Dict]:
        """Get all transactions in a block"""
        block_hex = hex(block_number)

        result = await self._rpc_call(
            chain,
            'eth_getBlockByNumber',
            [block_hex, True]
        )

        if result and 'transactions' in result:
            return result['transactions']

        return []

    async def scan_recent_whale_transfers(
        self,
        chain: str = 'ethereum',
        blocks_back: int = 10
    ) -> List[TokenTransfer]:
        """
        Scan recent blocks for large token transfers
        """
        whale_transfers = []

        try:
            # Get latest block
            latest_block = await self.get_latest_block(chain)

            if not latest_block:
                logger.error(f"Could not get latest block for {chain}")
                return []

            logger.info(f"Scanning blocks {latest_block - blocks_back} to {latest_block}")

            # Scan recent blocks
            for block_num in range(latest_block - blocks_back, latest_block + 1):
                txs = await self.get_block_transactions(chain, block_num)

                for tx in txs:
                    # Check if it's a token transfer (has 'input' data)
                    if tx.get('input', '0x') != '0x' and len(tx.get('input', '')) > 10:
                        # Check if value is significant
                        value = int(tx.get('value', '0x0'), 16)

                        if value > 0:
                            value_eth = value / 1e18

                            # Whale threshold in ETH (adjust based on chain)
                            if value_eth > 10:  # 10+ ETH transfers
                                from_addr = tx.get('from', '').lower()
                                to_addr = tx.get('to', '').lower()

                                # Check if exchange related
                                is_exchange = (
                                    from_addr in self.exchange_addresses or
                                    to_addr in self.exchange_addresses
                                )

                                # Estimate USD value (rough estimate)
                                eth_price = 2500  # Placeholder - would fetch real price
                                value_usd = value_eth * eth_price

                                if value_usd >= self.whale_threshold_usd:
                                    transfer = TokenTransfer(
                                        tx_hash=tx.get('hash', ''),
                                        from_address=from_addr[:10] + '...',
                                        to_address=to_addr[:10] + '...',
                                        amount=value_eth,
                                        amount_usd=value_usd,
                                        token='ETH',
                                        timestamp=datetime.now(),
                                        is_exchange_related=is_exchange
                                    )

                                    whale_transfers.append(transfer)
                                    logger.info(
                                        f"Whale transfer found: {value_usd:,.0f} USD "
                                        f"({'Exchange' if is_exchange else 'Wallet'})"
                                    )

            return whale_transfers

        except Exception as e:
            logger.error(f"Error scanning whale transfers: {e}")
            return []

    async def analyze_exchange_flows(
        self,
        transfers: List[TokenTransfer]
    ) -> ExchangeFlowData:
        """Analyze exchange inflow/outflow from transfers"""
        total_inflow = 0
        total_outflow = 0
        large_count = 0

        for transfer in transfers:
            if transfer.is_exchange_related:
                # Check direction
                from_is_exchange = transfer.from_address in str(self.exchange_addresses.keys())
                to_is_exchange = transfer.to_address in str(self.exchange_addresses.keys())

                if to_is_exchange:
                    total_inflow += transfer.amount_usd
                    large_count += 1

                if from_is_exchange:
                    total_outflow += transfer.amount_usd
                    large_count += 1

        net_flow = total_inflow - total_outflow

        return ExchangeFlowData(
            total_inflow=total_inflow,
            total_outflow=total_outflow,
            net_flow=net_flow,
            large_transfers=large_count,
            timestamp=datetime.now()
        )

    def interpret_flows(self, flow_data: ExchangeFlowData) -> Dict:
        """
        Interpret exchange flows for trading signals

        Negative net flow = More outflow = Accumulation = BULLISH
        Positive net flow = More inflow = Distribution = BEARISH
        """
        if flow_data.net_flow < -1000000:  # 1M+ USD outflow
            signal = 'BULLISH'
            confidence = min(abs(flow_data.net_flow) / 10000000, 0.8)
            interpretation = "Strong accumulation - large outflows from exchanges"

        elif flow_data.net_flow > 1000000:  # 1M+ USD inflow
            signal = 'BEARISH'
            confidence = min(flow_data.net_flow / 10000000, 0.8)
            interpretation = "Distribution phase - large inflows to exchanges"

        else:
            signal = 'NEUTRAL'
            confidence = 0.3
            interpretation = "Balanced flows - no clear signal"

        return {
            'signal': signal,
            'confidence': confidence,
            'interpretation': interpretation,
            'net_flow_usd': flow_data.net_flow,
            'inflow': flow_data.total_inflow,
            'outflow': flow_data.total_outflow,
            'large_transfers': flow_data.large_transfers
        }

    async def get_gas_prices(self, chain: str = 'ethereum') -> Optional[Dict]:
        """Get current gas prices (indicator of network activity)"""
        result = await self._rpc_call(chain, 'eth_gasPrice', [])

        if result:
            gas_wei = int(result, 16)
            gas_gwei = gas_wei / 1e9

            # Interpret gas prices
            if gas_gwei > 100:
                activity = 'HIGH'
                interpretation = "High network activity - strong interest"
            elif gas_gwei > 50:
                activity = 'MEDIUM'
                interpretation = "Normal network activity"
            else:
                activity = 'LOW'
                interpretation = "Low network activity - weak interest"

            return {
                'gas_gwei': gas_gwei,
                'activity_level': activity,
                'interpretation': interpretation
            }

        return None


# Example usage
if __name__ == "__main__":
    async def test():
        collector = FreeOnChainCollector()

        # Test 1: Get latest block
        print("Test 1: Latest Block")
        print("-" * 60)
        latest = await collector.get_latest_block('ethereum')
        print(f"Latest Ethereum block: {latest:,}")
        print()

        # Test 2: Gas prices
        print("Test 2: Gas Prices")
        print("-" * 60)
        gas = await collector.get_gas_prices('ethereum')
        if gas:
            print(f"Current gas: {gas['gas_gwei']:.2f} Gwei")
            print(f"Activity: {gas['activity_level']}")
            print(f"Interpretation: {gas['interpretation']}")
        print()

        # Test 3: Whale transfers (takes time)
        print("Test 3: Whale Transfers (scanning 5 blocks...)")
        print("-" * 60)
        transfers = await collector.scan_recent_whale_transfers('ethereum', blocks_back=5)
        print(f"Found {len(transfers)} whale transfers")

        for transfer in transfers[:3]:  # Show first 3
            print(f"  ${transfer.amount_usd:,.0f} - "
                  f"{'Exchange' if transfer.is_exchange_related else 'Wallet'}")

        if transfers:
            # Analyze flows
            flows = await collector.analyze_exchange_flows(transfers)
            analysis = collector.interpret_flows(flows)

            print(f"\nExchange Flow Analysis:")
            print(f"  Signal: {analysis['signal']}")
            print(f"  Confidence: {analysis['confidence']:.2f}")
            print(f"  Net Flow: ${analysis['net_flow_usd']:,.0f}")
            print(f"  Interpretation: {analysis['interpretation']}")

    asyncio.run(test())
