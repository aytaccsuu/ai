"""
Tam Entegre Trading Sistemi
On-chain + Paper Trading + Dashboard
"""

import asyncio
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from datetime import datetime
from dotenv import load_dotenv
import yaml
import logging
import threading

# Load environment
load_dotenv('config/.env')

# Create logs directory if it doesn't exist
os.makedirs('logs', exist_ok=True)

# Import components
from data_layer.market_collector import MarketDataCollector
from data_layer.news_collector import NewsCollector
from data_layer.onchain_free import FreeOnChainCollector
from data_layer.data_validator import DataValidator

from signal_layer.technical_engine import TechnicalEngine
from signal_layer.signal_fusion import SignalFusion

from ai_engine.decision_model import AIDecisionEngine

from risk_engine.risk_gatekeeper import RiskGatekeeper

from paper_trading.virtual_exchange import VirtualExchange, OrderSide, OrderType
import uuid

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/full_system.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# Import Telegram alert system
from monitoring.alert_system import AlertManager

# Import database layer
from data_layer.database import TradeDatabase



class FullTradingSystem:
    """
    Tam entegre trading sistemi
    """

    def __init__(self, config_dir: str = 'config', paper_trading: bool = True):
        logger.info("=" * 80)
        logger.info("FULL AI TRADING SYSTEM - Starting...")
        logger.info("=" * 80)

        # Load config
        with open(os.path.join(config_dir, 'system_limits.yaml'), 'r') as f:
            self.config = yaml.safe_load(f)

        # Initial capital
        initial_capital = float(os.getenv('INITIAL_CAPITAL', '10000'))

        # Paper trading mode
        self.paper_trading = paper_trading
        if paper_trading:
            self.exchange = VirtualExchange(initial_balance=initial_capital)
            logger.info(f"Paper Trading Mode: ${initial_capital:,.2f}")
        else:
            logger.warning("LIVE TRADING MODE - Real money at risk!")

        # Initialize components
        self._init_components(config_dir, initial_capital)

        # Dashboard state
        self.dashboard_state = {
            'status': 'running',
            'capital': initial_capital,
            'total_pnl': 0,
            'daily_pnl': 0,
            'open_positions': 0,
            'total_trades': 0,
            'win_rate': 0,
            'last_signal': 'HOLD',
            'last_price': 0,
            'risk_score': 0,
            'emergency_shutdown': False
        }

    def _init_components(self, config_dir: str, capital: float):
        """Initialize all components"""
        logger.info("Initializing components...")

        # Data Layer
        self.market_collector = MarketDataCollector(
            self.config['data_sources']['market_data']
        )
        self.news_collector = NewsCollector(
            self.config['data_sources']['news_sources']
        )
        self.onchain_collector = FreeOnChainCollector()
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

        # AI Engine
        self.ai_engine = AIDecisionEngine(
            self.config['ai_engine']
        )

        # Risk Engine
        risk_config_path = os.path.join(config_dir, 'risk_rules.yaml')
        self.risk_gatekeeper = RiskGatekeeper(
            risk_config_path,
            capital
        )

        logger.info("All components initialized!")

        # Initialize Telegram alert system
        try:
            telegram_token = os.getenv('TELEGRAM_BOT_TOKEN')
            telegram_chat_id = os.getenv('TELEGRAM_CHAT_ID')
            if telegram_token and telegram_chat_id:
                self.alert_manager = AlertManager(telegram_token, telegram_chat_id)
                logger.info('Telegram alert system ready')
            else:
                self.alert_manager = None
                logger.info('Telegram disabled - no bot token in .env')
        except Exception as e:
            logger.error(f'Failed to init Telegram: {e}')
            self.alert_manager = None
        
        # Initialize database
        try:
            os.makedirs('data', exist_ok=True)
            self.database = TradeDatabase('data/trading.db')
            logger.info('Database initialized at data/trading.db')
        except Exception as e:
            logger.error(f'Failed to init database: {e}')
            self.database = None

async def main():
    """Main entry point"""
    # Create system
    system = FullTradingSystem(paper_trading=True)

    # Run continuous (can be interrupted with Ctrl+C)
    await system.run_continuous('BTC/USDT', interval_minutes=15)


if __name__ == "__main__":
    asyncio.run(main())
