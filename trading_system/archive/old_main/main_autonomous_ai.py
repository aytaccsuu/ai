"""
OTONOM TRADING SISTEMI - CLAUDE AI İLE
Gerçek AI karar sistemi ile tam otomatik trading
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

# AI Engine import
from ai_engine.claude_decision_engine import ClaudeDecisionEngine

# Load environment
load_dotenv('config/.env')

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/autonomous_ai_trading.log'),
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
    scan_interval_seconds: int = 300  # 5 minutes
    high_priority_coins: int = 30
    run_duration_days: int = 21  # 3 weeks


class AutonomousAITradingSystem:
    """
    Fully autonomous trading with Claude AI
    """

    def __init__(self, config: TradingConfig):
        self.config = config
        self.start_time = datetime.now()
        self.end_time = self.start_time + timedelta(days=config.run_duration_days)

        # Virtual portfolio
        self.virtual_balance_usd = config.initial_capital_usd
        self.virtual_positions: Dict = {}
        self.completed_trades: List[Dict] = []

        # AI Engine
        self.ai_engine = ClaudeDecisionEngine()

        # Exchange
        self.exchange = None
        self.coins_to_monitor: List[str] = []

        # Stats
        self.stats = {
            'total_trades': 0,
            'winning_trades': 0,
            'losing_trades': 0,
            'total_pnl_usd': 0.0,
            'coins_analyzed': 0,
            'ai_decisions_made': 0
        }

    async def initialize(self):
        """Initialize system"""
        logger.info("="*80)
        logger.info("AUTONOMOUS AI TRADING SYSTEM")
        logger.info("Powered by Claude AI (Anthropic)")
        logger.info("="*80)
        logger.info(f"Start Time: {self.start_time}")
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
        logger.info("Loading markets...")
        markets = self.exchange.load_markets()

        usdt_pairs = [
            s for s, m in markets.items()
            if (m['quote'] == 'USDT' and m['active'] and m['spot'] and
                'UP' not in s and 'DOWN' not in s)
        ]

        tickers = self.exchange.fetch_tickers()

        sorted_pairs = sorted(
            usdt_pairs,
            key=lambda s: tickers.get(s, {}).get('quoteVolume', 0),
            reverse=True
        )

        self.coins_to_monitor = [
            s for s in sorted_pairs
            if tickers.get(s, {}).get('quoteVolume', 0) > 500000
        ]

        logger.info(f"[OK] Monitoring {len(self.coins_to_monitor)} coins")
        logger.info(f"[OK] Top 10: {', '.join(self.coins_to_monitor[:10])}")
        logger.info("="*80)

    async def analyze_with_ai(self, symbol: str) -> Optional[Dict]:
        """Analyze coin using Claude AI"""
        try:
            # Fetch market data
            ohlcv = self.exchange.fetch_ohlcv(symbol, timeframe='1h', limit=100)

            if not ohlcv or len(ohlcv) < 50:
                return None

            # Calculate indicators
            closes = [c[4] for c in ohlcv]
            current_price = closes[-1]

            sma_20 = sum(closes[-20:]) / 20
            sma_50 = sum(closes[-50:]) / 50

            # RSI
            changes = [closes[i] - closes[i-1] for i in range(1, len(closes))]
            gains = [c if c > 0 else 0 for c in changes[-14:]]
            losses = [abs(c) if c < 0 else 0 for c in changes[-14:]]
            avg_gain = sum(gains) / 14
            avg_loss = sum(losses) / 14
            rs = avg_gain / avg_loss if avg_loss > 0 else 100
            rsi = 100 - (100 / (1 + rs))

            price_change_24h = ((current_price - closes[-24]) / closes[-24]) * 100

            # Get BTC price for context
            btc_ticker = self.exchange.fetch_ticker('BTC/USDT')
            btc_price = btc_ticker['last']

            # Portfolio state
            total_value = self.virtual_balance_usd
            for pos in self.virtual_positions.values():
                total_value += pos['size_usd']

            # Ask Claude AI for decision
            decision = self.ai_engine.make_trading_decision(
                symbol=symbol,
                current_price=current_price,
                indicators={
                    'rsi': rsi,
                    'sma_20': sma_20,
                    'sma_50': sma_50,
                    'price_change_24h_pct': price_change_24h
                },
                market_context={
                    'btc_price': btc_price,
                    'sentiment': 'NEUTRAL'
                },
                portfolio_state={
                    'balance_usd': self.virtual_balance_usd,
                    'open_positions': len(self.virtual_positions),
                    'max_positions': self.config.max_positions,
                    'total_value': total_value
                }
            )

            return decision

        except Exception as e:
            logger.error(f"Error analyzing {symbol}: {e}")
            return None

    async def execute_trade(self, decision: Dict) -> bool:
        """Execute trade based on AI decision"""
        symbol = decision['symbol']
        action = decision['action']

        if action == 'BUY':
            # Check limits
            if len(self.virtual_positions) >= self.config.max_positions:
                logger.info(f"[SKIP] Max positions reached")
                return False

            # Calculate position size
            position_size_pct = min(decision.get('position_size_pct', 10), 15)
            position_size_usd = self.virtual_balance_usd * (position_size_pct / 100)

            if position_size_usd > self.virtual_balance_usd:
                logger.info(f"[SKIP] Insufficient balance")
                return False

            # Get current price
            ticker = self.exchange.fetch_ticker(symbol)
            price = ticker['last']
            quantity = position_size_usd / price

            # Calculate stop-loss and take-profit
            stop_loss_pct = decision.get('stop_loss_pct', 2.0)
            take_profit_pct = decision.get('take_profit_pct', 5.0)

            stop_loss = price * (1 - stop_loss_pct / 100)
            take_profit = price * (1 + take_profit_pct / 100)

            # Execute BUY
            self.virtual_positions[symbol] = {
                'entry_price': price,
                'quantity': quantity,
                'entry_time': datetime.now(),
                'size_usd': position_size_usd,
                'stop_loss': stop_loss,
                'take_profit': take_profit,
                'ai_decision': decision
            }

            self.virtual_balance_usd -= position_size_usd
            self.stats['total_trades'] += 1
            self.stats['ai_decisions_made'] += 1

            logger.info("="*80)
            logger.info(f"[BUY] {symbol}")
            logger.info(f"  Price: ${price:,.2f}")
            logger.info(f"  Quantity: {quantity:.6f}")
            logger.info(f"  Size: ${position_size_usd:,.2f} ({position_size_pct:.1f}% of balance)")
            logger.info(f"  Stop Loss: ${stop_loss:,.2f} (-{stop_loss_pct:.1f}%)")
            logger.info(f"  Take Profit: ${take_profit:,.2f} (+{take_profit_pct:.1f}%)")
            logger.info(f"  AI Confidence: {decision['confidence']:.1%}")
            logger.info(f"  AI Reasoning: {decision['reasoning']}")
            logger.info(f"  Risk Score: {decision.get('risk_score', 5)}/10")
            logger.info(f"  Remaining Balance: ${self.virtual_balance_usd:,.2f}")
            logger.info("="*80)

            return True

        elif action == 'SELL':
            if symbol not in self.virtual_positions:
                return False

            # Get current price
            ticker = self.exchange.fetch_ticker(symbol)
            price = ticker['last']

            position = self.virtual_positions[symbol]
            sell_value = position['quantity'] * price
            profit_usd = sell_value - position['size_usd']
            profit_pct = (profit_usd / position['size_usd']) * 100

            self.virtual_balance_usd += sell_value
            del self.virtual_positions[symbol]

            # Update stats
            self.stats['total_pnl_usd'] += profit_usd
            if profit_usd > 0:
                self.stats['winning_trades'] += 1
            else:
                self.stats['losing_trades'] += 1
            self.stats['ai_decisions_made'] += 1

            # Save trade
            self.completed_trades.append({
                'symbol': symbol,
                'entry_price': position['entry_price'],
                'exit_price': price,
                'profit_usd': profit_usd,
                'profit_pct': profit_pct,
                'hold_hours': (datetime.now() - position['entry_time']).total_seconds() / 3600,
                'exit_reason': decision['reasoning'],
                'timestamp': datetime.now().isoformat()
            })

            logger.info("="*80)
            logger.info(f"[SELL] {symbol}")
            logger.info(f"  Entry: ${position['entry_price']:,.2f}")
            logger.info(f"  Exit: ${price:,.2f}")
            logger.info(f"  Profit: ${profit_usd:,.2f} ({profit_pct:+.2f}%)")
            logger.info(f"  Hold Time: {(datetime.now() - position['entry_time']).total_seconds() / 3600:.1f} hours")
            logger.info(f"  AI Reasoning: {decision['reasoning']}")
            logger.info(f"  New Balance: ${self.virtual_balance_usd:,.2f}")
            logger.info("="*80)

            return True

        return False

    async def check_stop_loss_take_profit(self):
        """Check if any positions hit stop-loss or take-profit"""
        positions_to_close = []

        for symbol, position in self.virtual_positions.items():
            try:
                ticker = self.exchange.fetch_ticker(symbol)
                current_price = ticker['last']

                # Check stop-loss
                if current_price <= position['stop_loss']:
                    logger.info(f"[STOP LOSS HIT] {symbol} @ ${current_price:,.2f}")
                    positions_to_close.append((symbol, current_price, 'STOP_LOSS'))

                # Check take-profit
                elif current_price >= position['take_profit']:
                    logger.info(f"[TAKE PROFIT HIT] {symbol} @ ${current_price:,.2f}")
                    positions_to_close.append((symbol, current_price, 'TAKE_PROFIT'))

            except Exception as e:
                logger.error(f"Error checking {symbol}: {e}")

        # Close positions
        for symbol, price, reason in positions_to_close:
            decision = {
                'symbol': symbol,
                'action': 'SELL',
                'confidence': 1.0,
                'reasoning': f"Automatic exit: {reason}"
            }
            await self.execute_trade(decision)

    async def scan_cycle(self):
        """Single scan cycle"""
        logger.info("-"*80)
        logger.info(f"SCAN CYCLE - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("-"*80)

        # Check existing positions for stop-loss/take-profit
        await self.check_stop_loss_take_profit()

        # Analyze high priority coins
        high_priority = self.coins_to_monitor[:self.config.high_priority_coins]

        for i, symbol in enumerate(high_priority, 1):
            self.stats['coins_analyzed'] += 1

            # Get AI decision
            decision = await self.analyze_with_ai(symbol)

            if decision and decision['action'] != 'HOLD' and decision['confidence'] > 0.6:
                await self.execute_trade(decision)

            # Rate limiting
            if i % 10 == 0:
                await asyncio.sleep(1)

        await self.print_status()

    async def print_status(self):
        """Print status"""
        total_value = self.virtual_balance_usd
        for pos in self.virtual_positions.values():
            total_value += pos['size_usd']

        pnl = total_value - self.config.initial_capital_usd
        pnl_pct = (pnl / self.config.initial_capital_usd) * 100

        win_rate = (self.stats['winning_trades'] / self.stats['total_trades'] * 100) if self.stats['total_trades'] > 0 else 0

        logger.info("")
        logger.info("="*80)
        logger.info("STATUS")
        logger.info("="*80)
        logger.info(f"Runtime: {datetime.now() - self.start_time}")
        logger.info(f"Balance: ${self.virtual_balance_usd:,.2f}")
        logger.info(f"Positions: {len(self.virtual_positions)}/{self.config.max_positions}")
        logger.info(f"Portfolio Value: ${total_value:,.2f}")
        logger.info(f"PnL: ${pnl:,.2f} ({pnl_pct:+.2f}%)")
        logger.info(f"Trades: {len(self.completed_trades)} | Win Rate: {win_rate:.1f}%")
        logger.info(f"AI Decisions: {self.stats['ai_decisions_made']}")
        logger.info("="*80)

        # Save stats
        Path('logs').mkdir(exist_ok=True)
        with open('logs/ai_trading_stats.json', 'w') as f:
            json.dump({
                'timestamp': datetime.now().isoformat(),
                'runtime_hours': (datetime.now() - self.start_time).total_seconds() / 3600,
                'portfolio_value': total_value,
                'pnl_usd': pnl,
                'pnl_pct': pnl_pct,
                'stats': self.stats,
                'recent_trades': self.completed_trades[-5:]
            }, f, indent=2)

    async def run(self):
        """Main run loop"""
        await self.initialize()

        logger.info("\nSTARTING AUTONOMOUS AI TRADING\n")

        cycle = 0
        while datetime.now() < self.end_time:
            cycle += 1
            logger.info(f"\n>>> CYCLE #{cycle} <<<\n")

            try:
                await self.scan_cycle()
            except Exception as e:
                logger.error(f"Cycle error: {e}", exc_info=True)

            logger.info(f"\nNext scan in {self.config.scan_interval_seconds} seconds...\n")
            await asyncio.sleep(self.config.scan_interval_seconds)

        logger.info("\nTRADING COMPLETED\n")
        await self.print_status()


async def main():
    config = TradingConfig(
        initial_capital_usd=10000.0,
        max_positions=3,
        scan_interval_seconds=300,
        high_priority_coins=30,
        run_duration_days=21
    )

    system = AutonomousAITradingSystem(config)
    await system.run()


if __name__ == "__main__":
    print("\n" + "="*80)
    print("AUTONOMOUS AI TRADING SYSTEM")
    print("Powered by Claude AI (Anthropic)")
    print("Paper Trading - No Real Money")
    print("="*80 + "\n")

    asyncio.run(main())
