"""
OTONOM TRADING SISTEMI - TAM OTOMATIK
2-3 hafta kesintisiz çalışacak, tüm kararları AI alacak
Paper trading ile gerçek para kullanmadan
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import asyncio
import ccxt
from dotenv import load_dotenv
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging
from dataclasses import dataclass
import json
import os

# Load environment
load_dotenv('config/.env')

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/autonomous_trading.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


@dataclass
class TradingConfig:
    """Trading configuration"""
    initial_capital_usd: float = 10000.0
    max_positions: int = 3
    max_daily_loss_pct: float = 2.0
    max_position_size_pct: float = 10.0
    scan_interval_seconds: int = 300  # 5 minutes
    high_priority_coins: int = 50
    run_duration_days: int = 21  # 3 weeks


class AutonomousTradingSystem:
    """
    Fully autonomous trading system
    - Scans all Binance coins
    - AI makes all decisions
    - Paper trading (no real money)
    - Runs for 2-3 weeks continuously
    - Saves all data to database
    """

    def __init__(self, config: TradingConfig):
        self.config = config
        self.start_time = datetime.now()
        self.end_time = self.start_time + timedelta(days=config.run_duration_days)

        # Virtual portfolio
        self.virtual_balance_usd = config.initial_capital_usd
        self.virtual_positions: Dict = {}
        self.completed_trades: List[Dict] = []

        # Statistics
        self.stats = {
            'total_trades': 0,
            'winning_trades': 0,
            'losing_trades': 0,
            'total_pnl_usd': 0.0,
            'total_pnl_pct': 0.0,
            'max_drawdown_pct': 0.0,
            'coins_analyzed': 0,
            'ai_decisions_made': 0
        }

        # Initialize components
        self.exchange = None
        self.coins_to_monitor: List[str] = []

    async def initialize(self):
        """Initialize system"""
        logger.info("="*80)
        logger.info("AUTONOMOUS TRADING SYSTEM - INITIALIZING")
        logger.info("="*80)
        logger.info(f"Start Time: {self.start_time}")
        logger.info(f"End Time: {self.end_time}")
        logger.info(f"Duration: {self.config.run_duration_days} days")
        logger.info(f"Initial Capital: ${self.config.initial_capital_usd:,.2f}")
        logger.info("="*80)

        # Initialize Binance
        self.exchange = ccxt.binance({
            'apiKey': os.getenv('BINANCE_API_KEY'),
            'secret': os.getenv('BINANCE_API_SECRET'),
            'enableRateLimit': True,
            'options': {'defaultType': 'spot'}
        })

        # Load markets
        logger.info("Loading Binance markets...")
        markets = self.exchange.load_markets()

        # Get USDT spot pairs
        usdt_pairs = [
            symbol for symbol, market in markets.items()
            if (market['quote'] == 'USDT' and
                market['active'] and
                market['spot'] and
                'UP' not in symbol and 'DOWN' not in symbol and
                'BULL' not in symbol and 'BEAR' not in symbol)
        ]

        # Get volume data and sort
        logger.info("Fetching 24h volume data...")
        tickers = self.exchange.fetch_tickers()

        sorted_pairs = sorted(
            usdt_pairs,
            key=lambda s: tickers.get(s, {}).get('quoteVolume', 0),
            reverse=True
        )

        # Filter by minimum volume
        self.coins_to_monitor = [
            s for s in sorted_pairs
            if tickers.get(s, {}).get('quoteVolume', 0) > 500000
        ]

        logger.info(f"[OK] Found {len(self.coins_to_monitor)} coins to monitor")
        logger.info(f"[OK] Top 10: {', '.join(self.coins_to_monitor[:10])}")
        logger.info("="*80)

    async def analyze_coin(self, symbol: str) -> Optional[Dict]:
        """
        Analyze a single coin and make trading decision

        Returns:
            {
                'symbol': str,
                'action': 'BUY'/'SELL'/'HOLD',
                'confidence': float,
                'price': float,
                'reasoning': str,
                'indicators': dict
            }
        """
        try:
            # Fetch OHLCV data
            ohlcv = self.exchange.fetch_ohlcv(symbol, timeframe='1h', limit=100)

            if not ohlcv or len(ohlcv) < 50:
                return None

            # Calculate simple indicators
            closes = [candle[4] for candle in ohlcv]
            current_price = closes[-1]

            # Simple moving averages
            sma_20 = sum(closes[-20:]) / 20
            sma_50 = sum(closes[-50:]) / 50

            # RSI calculation (simple)
            changes = [closes[i] - closes[i-1] for i in range(1, len(closes))]
            gains = [c if c > 0 else 0 for c in changes[-14:]]
            losses = [abs(c) if c < 0 else 0 for c in changes[-14:]]
            avg_gain = sum(gains) / 14
            avg_loss = sum(losses) / 14
            rs = avg_gain / avg_loss if avg_loss > 0 else 100
            rsi = 100 - (100 / (1 + rs))

            # Price change
            price_change_pct = ((current_price - closes[-24]) / closes[-24]) * 100

            # AI Decision Logic (simplified for now)
            action = 'HOLD'
            confidence = 0.0
            reasoning = ""

            # BUY signals
            if (sma_20 > sma_50 and  # Uptrend
                rsi < 30 and  # Oversold
                price_change_pct > -5):  # Not crashing
                action = 'BUY'
                confidence = min(0.75, (30 - rsi) / 30 * 0.75)
                reasoning = f"UPTREND + OVERSOLD: SMA20({sma_20:.2f}) > SMA50({sma_50:.2f}), RSI({rsi:.1f}) < 30"

            # SELL signals (if we have position)
            elif symbol in self.virtual_positions:
                position = self.virtual_positions[symbol]
                profit_pct = ((current_price - position['entry_price']) / position['entry_price']) * 100

                if (profit_pct > 3 or  # Take profit at 3%
                    profit_pct < -2 or  # Stop loss at -2%
                    rsi > 70):  # Overbought
                    action = 'SELL'
                    confidence = 0.8
                    reasoning = f"EXIT: Profit {profit_pct:.2f}%, RSI {rsi:.1f}"

            # Strong HOLD signals
            elif 40 < rsi < 60 and abs(price_change_pct) < 2:
                action = 'HOLD'
                confidence = 0.6
                reasoning = f"NEUTRAL: RSI {rsi:.1f}, Price stable"

            return {
                'symbol': symbol,
                'action': action,
                'confidence': confidence,
                'price': current_price,
                'reasoning': reasoning,
                'indicators': {
                    'sma_20': sma_20,
                    'sma_50': sma_50,
                    'rsi': rsi,
                    'price_change_24h_pct': price_change_pct
                },
                'timestamp': datetime.now().isoformat()
            }

        except Exception as e:
            logger.error(f"Error analyzing {symbol}: {e}")
            return None

    async def execute_trade(self, decision: Dict) -> bool:
        """
        Execute trade (PAPER TRADING - NO REAL MONEY)
        """
        symbol = decision['symbol']
        action = decision['action']
        price = decision['price']

        if action == 'BUY':
            # Check if we can open new position
            if len(self.virtual_positions) >= self.config.max_positions:
                logger.info(f"[SKIP] Cannot BUY {symbol} - Max positions ({self.config.max_positions}) reached")
                return False

            # Calculate position size
            position_size_usd = self.virtual_balance_usd * (self.config.max_position_size_pct / 100)
            quantity = position_size_usd / price

            if position_size_usd > self.virtual_balance_usd:
                logger.info(f"[SKIP] Cannot BUY {symbol} - Insufficient balance")
                return False

            # Execute BUY
            self.virtual_positions[symbol] = {
                'entry_price': price,
                'quantity': quantity,
                'entry_time': datetime.now(),
                'size_usd': position_size_usd
            }
            self.virtual_balance_usd -= position_size_usd
            self.stats['total_trades'] += 1
            self.stats['ai_decisions_made'] += 1

            logger.info(f"[BUY] {symbol} @ ${price:,.2f} | Qty: {quantity:.6f} | Size: ${position_size_usd:,.2f}")
            logger.info(f"      Reason: {decision['reasoning']}")
            logger.info(f"      Confidence: {decision['confidence']:.2%}")
            logger.info(f"      Remaining Balance: ${self.virtual_balance_usd:,.2f}")

            return True

        elif action == 'SELL':
            if symbol not in self.virtual_positions:
                return False

            # Execute SELL
            position = self.virtual_positions[symbol]
            sell_value_usd = position['quantity'] * price
            profit_usd = sell_value_usd - position['size_usd']
            profit_pct = (profit_usd / position['size_usd']) * 100

            self.virtual_balance_usd += sell_value_usd
            del self.virtual_positions[symbol]

            # Update stats
            self.stats['total_pnl_usd'] += profit_usd
            if profit_usd > 0:
                self.stats['winning_trades'] += 1
            else:
                self.stats['losing_trades'] += 1
            self.stats['ai_decisions_made'] += 1

            # Save completed trade
            self.completed_trades.append({
                'symbol': symbol,
                'entry_price': position['entry_price'],
                'exit_price': price,
                'quantity': position['quantity'],
                'profit_usd': profit_usd,
                'profit_pct': profit_pct,
                'hold_duration': (datetime.now() - position['entry_time']).total_seconds() / 3600,
                'exit_reason': decision['reasoning'],
                'timestamp': datetime.now().isoformat()
            })

            logger.info(f"[SELL] {symbol} @ ${price:,.2f}")
            logger.info(f"       Entry: ${position['entry_price']:,.2f} | Exit: ${price:,.2f}")
            logger.info(f"       Profit: ${profit_usd:,.2f} ({profit_pct:+.2f}%)")
            logger.info(f"       Reason: {decision['reasoning']}")
            logger.info(f"       New Balance: ${self.virtual_balance_usd:,.2f}")

            return True

        return False

    async def scan_and_trade_cycle(self):
        """Single scan and trade cycle"""
        logger.info("-" * 80)
        logger.info(f"SCAN CYCLE STARTED - {datetime.now()}")
        logger.info("-" * 80)

        # Scan high priority coins
        high_priority = self.coins_to_monitor[:self.config.high_priority_coins]

        for i, symbol in enumerate(high_priority, 1):
            self.stats['coins_analyzed'] += 1

            # Analyze coin
            decision = await self.analyze_coin(symbol)

            if decision and decision['action'] != 'HOLD' and decision['confidence'] > 0.5:
                # Execute trade
                await self.execute_trade(decision)

            # Rate limiting
            if i % 10 == 0:
                await asyncio.sleep(1)
                logger.info(f"  Progress: {i}/{len(high_priority)} coins analyzed")

        # Print current status
        await self.print_status()

    async def print_status(self):
        """Print current system status"""
        total_portfolio_value = self.virtual_balance_usd
        for symbol, pos in self.virtual_positions.items():
            try:
                current_price = self.exchange.fetch_ticker(symbol)['last']
                total_portfolio_value += pos['quantity'] * current_price
            except:
                total_portfolio_value += pos['size_usd']

        pnl_total = total_portfolio_value - self.config.initial_capital_usd
        pnl_pct = (pnl_total / self.config.initial_capital_usd) * 100

        logger.info("")
        logger.info("="*80)
        logger.info("SYSTEM STATUS")
        logger.info("="*80)
        logger.info(f"Running Time: {datetime.now() - self.start_time}")
        logger.info(f"Cash Balance: ${self.virtual_balance_usd:,.2f}")
        logger.info(f"Open Positions: {len(self.virtual_positions)}")
        logger.info(f"Total Portfolio Value: ${total_portfolio_value:,.2f}")
        logger.info(f"Total PnL: ${pnl_total:,.2f} ({pnl_pct:+.2f}%)")
        logger.info(f"Completed Trades: {len(self.completed_trades)}")
        logger.info(f"Win Rate: {self.stats['winning_trades']}/{self.stats['total_trades']} trades" if self.stats['total_trades'] > 0 else "Win Rate: N/A")
        logger.info(f"AI Decisions Made: {self.stats['ai_decisions_made']}")
        logger.info(f"Coins Analyzed: {self.stats['coins_analyzed']}")
        logger.info("="*80)

        # Save stats to file
        self.save_stats()

    def save_stats(self):
        """Save statistics to JSON file"""
        stats_file = Path('logs/trading_stats.json')
        stats_file.parent.mkdir(exist_ok=True)

        total_portfolio_value = self.virtual_balance_usd
        for symbol, pos in self.virtual_positions.items():
            total_portfolio_value += pos['size_usd']

        data = {
            'timestamp': datetime.now().isoformat(),
            'runtime_hours': (datetime.now() - self.start_time).total_seconds() / 3600,
            'balance_usd': self.virtual_balance_usd,
            'open_positions': len(self.virtual_positions),
            'portfolio_value': total_portfolio_value,
            'total_pnl_usd': total_portfolio_value - self.config.initial_capital_usd,
            'total_pnl_pct': ((total_portfolio_value - self.config.initial_capital_usd) / self.config.initial_capital_usd) * 100,
            'stats': self.stats,
            'completed_trades': self.completed_trades[-10:]  # Last 10 trades
        }

        with open(stats_file, 'w') as f:
            json.dump(data, f, indent=2)

    async def run(self):
        """Main run loop - runs for configured duration"""
        await self.initialize()

        logger.info("")
        logger.info("="*80)
        logger.info("STARTING AUTONOMOUS TRADING")
        logger.info(f"Will run until: {self.end_time}")
        logger.info("="*80)
        logger.info("")

        cycle_count = 0

        while datetime.now() < self.end_time:
            cycle_count += 1
            logger.info(f"\n>>> CYCLE #{cycle_count} <<<\n")

            try:
                await self.scan_and_trade_cycle()
            except Exception as e:
                logger.error(f"Error in trading cycle: {e}", exc_info=True)

            # Wait for next cycle
            logger.info(f"\nWaiting {self.config.scan_interval_seconds} seconds for next cycle...")
            await asyncio.sleep(self.config.scan_interval_seconds)

        logger.info("")
        logger.info("="*80)
        logger.info("AUTONOMOUS TRADING COMPLETED")
        logger.info("="*80)
        await self.print_status()
        logger.info("Final report saved to logs/trading_stats.json")


async def main():
    """Main entry point"""
    config = TradingConfig(
        initial_capital_usd=10000.0,
        max_positions=3,
        max_daily_loss_pct=2.0,
        max_position_size_pct=10.0,
        scan_interval_seconds=300,  # 5 minutes
        high_priority_coins=50,
        run_duration_days=21  # 3 weeks
    )

    system = AutonomousTradingSystem(config)
    await system.run()


if __name__ == "__main__":
    print("\n" + "="*80)
    print("AUTONOMOUS TRADING SYSTEM")
    print("Paper Trading Mode - No Real Money Used")
    print("="*80 + "\n")

    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\nSystem stopped by user")
    except Exception as e:
        print(f"\n\nFATAL ERROR: {e}")
        import traceback
        traceback.print_exc()
