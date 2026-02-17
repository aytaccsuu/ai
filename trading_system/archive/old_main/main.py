"""
Main Orchestration Script
Autonomous AI Trading System
"""

import asyncio
import os
import sys
from datetime import datetime
from dotenv import load_dotenv
import yaml
import logging
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

# Import system components
from data_layer.market_collector import MarketDataCollector
from data_layer.news_collector import NewsCollector
from data_layer.onchain_collector import OnChainCollector
from data_layer.data_validator import DataValidator

from signal_layer.technical_engine import TechnicalEngine
from signal_layer.signal_fusion import SignalFusion

from ai_engine.decision_model import AIDecisionEngine

from risk_engine.risk_gatekeeper import RiskGatekeeper

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/trading_system.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


class TradingSystem:
    """
    Main autonomous trading system orchestrator
    """

    def __init__(self, config_dir: str = 'config'):
        """Initialize trading system"""
        logger.info("=" * 80)
        logger.info("🤖 INITIALIZING AUTONOMOUS AI TRADING SYSTEM")
        logger.info("=" * 80)

        # Load environment variables
        load_dotenv()

        # Load configuration
        self.config = self._load_config(config_dir)

        # Initialize capital
        self.initial_capital = self.config.get('initial_capital', 10000)
        self.current_capital = self.initial_capital

        # Initialize components
        self._init_components(config_dir)

        # System state
        self.is_running = False
        self.current_positions = []

        logger.info(f"✅ System initialized with ${self.initial_capital:,.2f} capital")

    def _load_config(self, config_dir: str) -> dict:
        """Load system configuration"""
        config_path = os.path.join(config_dir, 'system_limits.yaml')

        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)

        return config

    def _init_components(self, config_dir: str):
        """Initialize all system components"""
        logger.info("Initializing system components...")

        # Data Layer
        self.market_collector = MarketDataCollector(
            self.config['data_sources']['market_data']
        )

        self.news_collector = NewsCollector(
            self.config['data_sources']['news_sources']
        )

        self.onchain_collector = OnChainCollector(
            self.config['data_sources']['onchain_sources']
        )

        self.data_validator = DataValidator(
            self.config['data_sources']['market_data']
        )

        # Signal Layer
        self.technical_engine = TechnicalEngine(
            self.config['technical_indicators']
        )

        self.signal_fusion = SignalFusion(
            self.config['ai_engine']
        )

        # AI Decision Engine
        self.ai_engine = AIDecisionEngine(
            self.config['ai_engine']
        )

        # Risk Engine (FINAL AUTHORITY)
        risk_config_path = os.path.join(config_dir, 'risk_rules.yaml')
        self.risk_gatekeeper = RiskGatekeeper(
            risk_config_path,
            self.current_capital
        )

        logger.info("✅ All components initialized")

    async def run_trading_cycle(self, symbol: str = 'BTC/USDT'):
        """
        Execute one complete trading cycle

        Steps:
        1. Collect data from all sources
        2. Validate data quality
        3. Generate technical signals
        4. Fetch news and on-chain signals
        5. Fuse all signals
        6. AI makes decision
        7. Risk engine approves/rejects
        8. Execute trade (if approved)
        """
        logger.info(f"\n{'='*80}")
        logger.info(f"🔄 STARTING TRADING CYCLE - {symbol}")
        logger.info(f"{'='*80}\n")

        try:
            # STEP 1: Collect market data
            logger.info("📊 Step 1: Collecting market data...")
            market_df = await self.market_collector.fetch_ohlcv(
                symbol,
                timeframe='1h',
                limit=200
            )

            if market_df is None:
                logger.error("Failed to fetch market data")
                return

            # Validate data
            is_valid, quality_score, msg = self.data_validator.validate_market_data(market_df)

            if not is_valid:
                logger.error(f"Data validation failed: {msg}")
                return

            logger.info(f"✅ Market data collected (quality: {quality_score:.2f})")

            # STEP 2: Generate technical signals
            logger.info("📈 Step 2: Generating technical signals...")
            technical_signal = self.technical_engine.generate_signal(market_df)

            logger.info(
                f"✅ Technical signal: {technical_signal.signal} "
                f"(confidence: {technical_signal.confidence:.2f})"
            )

            # STEP 3: Fetch news sentiment
            logger.info("📰 Step 3: Analyzing news sentiment...")
            news_signal = await self.news_collector.get_aggregated_sentiment(
                symbol.split('/')[0],  # Just the base currency (BTC)
                lookback_hours=24
            )

            logger.info(
                f"✅ News sentiment: {news_signal.get('average_sentiment', 0):.2f} "
                f"({news_signal.get('news_count', 0)} items)"
            )

            # STEP 4: Fetch on-chain data
            logger.info("⛓️ Step 4: Analyzing on-chain data...")
            onchain_flows = await self.onchain_collector.fetch_exchange_flows(
                symbol.split('/')[0],
                24
            )

            onchain_signal = self.onchain_collector.analyze_exchange_flows(onchain_flows)

            logger.info(
                f"✅ On-chain signal: {onchain_signal.get('signal', 'NEUTRAL')} "
                f"(confidence: {onchain_signal.get('confidence', 0):.2f})"
            )

            # STEP 5: Fuse all signals
            logger.info("🔀 Step 5: Fusing all signals...")
            fused_signal = self.signal_fusion.fuse_signals(
                technical_signal.__dict__,
                news_signal,
                onchain_signal
            )

            logger.info(
                f"✅ Fused signal: {fused_signal.final_signal} "
                f"(confidence: {fused_signal.confidence:.2f})"
            )
            logger.info(f"   Reasoning: {fused_signal.reasoning}")

            # STEP 6: AI makes decision
            logger.info("🧠 Step 6: AI decision making...")

            market_data = {
                'current_price': float(market_df.iloc[-1]['close']),
                'rsi': float(market_df.iloc[-1].get('rsi', 50)),
                'macd_diff': float(market_df.iloc[-1].get('macd_diff', 0)),
                'atr_pct': float(market_df.iloc[-1].get('atr_pct', 2)),
                'volatility': 'high' if market_df.iloc[-1].get('atr_pct', 0) > 5 else 'normal'
            }

            ai_decision = self.ai_engine.make_decision(
                symbol,
                fused_signal.__dict__,
                market_data,
                self.current_positions
            )

            logger.info(
                f"✅ AI Decision: {ai_decision.action} "
                f"(confidence: {ai_decision.confidence:.2f})"
            )
            logger.info(f"   Reasoning: {ai_decision.reasoning}")

            if ai_decision.stop_loss:
                logger.info(f"   Stop-loss: ${ai_decision.stop_loss:.2f}")
                logger.info(f"   Take-profit 1: ${ai_decision.take_profit_1:.2f}")

            # STEP 7: Risk engine approval (FINAL AUTHORITY)
            logger.info("🛡️ Step 7: Risk engine approval...")

            if ai_decision.action != 'HOLD':
                risk_check = self.risk_gatekeeper.approve_trade(
                    ai_decision.__dict__,
                    self.current_positions,
                    market_data
                )

                if risk_check.approved:
                    logger.info(
                        f"✅ TRADE APPROVED by Risk Engine "
                        f"(position size: {risk_check.modified_position_size:.2f}%)"
                    )

                    # STEP 8: Execute trade (placeholder)
                    logger.info("📤 Step 8: Executing trade...")
                    self._execute_trade(ai_decision, risk_check.modified_position_size)

                else:
                    logger.warning(f"❌ TRADE REJECTED by Risk Engine: {risk_check.reason}")

            else:
                logger.info("⏸️ AI Decision: HOLD - No trade executed")

            # Print system status
            self._print_status()

        except Exception as e:
            logger.error(f"Error in trading cycle: {e}", exc_info=True)

    def _execute_trade(self, decision, position_size_pct: float):
        """
        Execute trade (placeholder - integrate with exchange)

        In production:
        - Connect to exchange API
        - Place limit/market orders
        - Set stop-loss and take-profit
        - Track position
        """
        logger.info(f"🚀 Executing {decision.action} for {decision.symbol}")
        logger.info(f"   Entry: ${decision.entry_price_min:.2f} - ${decision.entry_price_max:.2f}")
        logger.info(f"   Position size: {position_size_pct:.2f}%")
        logger.info(f"   Stop-loss: ${decision.stop_loss:.2f}")
        logger.info(f"   Take-profit 1: ${decision.take_profit_1:.2f}")

        # Placeholder: Add to positions list
        # In production, use real exchange API

        logger.warning("⚠️ PAPER TRADING MODE - No real orders sent")

    def _print_status(self):
        """Print current system status"""
        status = self.risk_gatekeeper.get_status()

        logger.info("\n" + "=" * 80)
        logger.info("📊 SYSTEM STATUS")
        logger.info("=" * 80)
        logger.info(f"Capital: ${status['capital']:,.2f}")
        logger.info(f"Total PnL: ${status['total_pnl']:,.2f} ({status['total_pnl_pct']:.2f}%)")
        logger.info(f"Daily PnL: ${status['daily_pnl']:,.2f} ({status['daily_pnl_pct']:.2f}%)")
        logger.info(f"Open positions: {len(self.current_positions)}")
        logger.info(f"Consecutive losses: {status['consecutive_losses']}")
        logger.info(f"Emergency shutdown: {status['is_emergency_shutdown']}")
        logger.info("=" * 80 + "\n")

    async def run_continuous(self, symbol: str = 'BTC/USDT', interval_minutes: int = 60):
        """
        Run trading system continuously

        Args:
            symbol: Trading pair
            interval_minutes: Minutes between cycles
        """
        logger.info(f"🚀 Starting continuous trading for {symbol}")
        logger.info(f"   Cycle interval: {interval_minutes} minutes")

        self.is_running = True

        while self.is_running:
            try:
                await self.run_trading_cycle(symbol)

                # Wait for next cycle
                logger.info(f"⏰ Waiting {interval_minutes} minutes until next cycle...\n")
                await asyncio.sleep(interval_minutes * 60)

            except KeyboardInterrupt:
                logger.info("Shutting down gracefully...")
                self.is_running = False
                break

            except Exception as e:
                logger.error(f"Error in continuous loop: {e}", exc_info=True)
                await asyncio.sleep(60)  # Wait 1 minute before retry


async def main():
    """Main entry point"""
    # Create trading system
    system = TradingSystem(config_dir='config')

    # Run single cycle (for testing)
    await system.run_trading_cycle('BTC/USDT')

    # Uncomment below to run continuously
    # await system.run_continuous('BTC/USDT', interval_minutes=60)


if __name__ == "__main__":
    asyncio.run(main())
