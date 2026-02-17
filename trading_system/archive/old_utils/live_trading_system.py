#!/usr/bin/env python3
"""
Live AI Trading System - Real-time analysis and trading with Binance data
"""

import asyncio
import logging
from datetime import datetime, timedelta
import json
from pathlib import Path
import sqlite3
import pandas as pd
import numpy as np
import sys

# Add project path
sys.path.insert(0, str(Path(__file__).parent))

from binance_integration import BinanceAPI, RealTimePriceTracker
from monitoring.alert_system import AlertManager
from data_layer.database import TradeDatabase

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/live_trading.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class LiveTradingAI:
    """Live AI Trading System with real-time data"""
    
    def __init__(self, symbol='BTCUSDT', initial_capital=10000):
        self.symbol = symbol
        self.initial_capital = initial_capital
        self.current_balance = initial_capital
        self.position = None  # current position
        self.trades_executed = 0
        
        # Initialize components
        self.binance = BinanceAPI()
        self.price_tracker = RealTimePriceTracker(symbol)
        self.database = TradeDatabase()
        
        # Alert system (dummy for now)
        try:
            self.alert_manager = AlertManager("DUMMY_TOKEN", "DUMMY_CHAT")
        except:
            self.alert_manager = None
        
        # Analysis state
        self.last_analysis_time = None
        self.last_trade_time = None
        self.analysis_count = 0
        
        logger.info("=" * 80)
        logger.info("🚀 LIVE AI TRADING SYSTEM INITIALIZED")
        logger.info("=" * 80)
        logger.info(f"Symbol: {symbol}")
        logger.info(f"Capital: ${initial_capital:,.2f}")
    
    def get_technical_indicators(self, df):
        """Calculate technical indicators from price data"""
        indicators = {}
        
        if len(df) < 20:
            return indicators
        
        close = df['close']
        
        # RSI
        delta = close.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        indicators['rsi'] = rsi.iloc[-1] if not pd.isna(rsi.iloc[-1]) else 50
        
        # MACD
        ema_fast = close.ewm(span=12, adjust=False).mean()
        ema_slow = close.ewm(span=26, adjust=False).mean()
        macd = ema_fast - ema_slow
        signal = macd.ewm(span=9, adjust=False).mean()
        indicators['macd'] = macd.iloc[-1]
        indicators['macd_signal'] = signal.iloc[-1]
        
        # Moving Averages
        indicators['sma20'] = close.rolling(20).mean().iloc[-1]
        # Handle SMA50 - use available data if less than 50 points
        sma50_val = close.rolling(min(50, len(close))).mean().iloc[-1] if len(close) > 1 else close.iloc[-1]
        indicators['sma50'] = sma50_val if not pd.isna(sma50_val) else close.iloc[-1]
        
        # Price
        indicators['current_price'] = close.iloc[-1]
        indicators['high'] = df['high'].iloc[-1]
        indicators['low'] = df['low'].iloc[-1]
        
        return indicators
    
    def generate_signal(self, indicators, market_data):
        """Generate trading signal based on indicators"""
        signal = {
            'action': 'HOLD',
            'confidence': 0.0,
            'reasons': []
        }
        
        if not indicators or not market_data:
            return signal
        
        rsi = indicators.get('rsi', 50)
        macd = indicators.get('macd', 0)
        macd_signal = indicators.get('macd_signal', 0)
        price = indicators.get('current_price', 0)
        sma20 = indicators.get('sma20', 0)
        sma50 = indicators.get('sma50', 0)
        
        buy_signals = 0
        sell_signals = 0
        confidence = 0.0
        
        # RSI analysis
        if rsi < 30:
            buy_signals += 1
            signal['reasons'].append("RSI oversold")
        elif rsi > 70:
            sell_signals += 1
            signal['reasons'].append("RSI overbought")
        
        # MACD analysis
        if macd > macd_signal and macd > 0:
            buy_signals += 1
            signal['reasons'].append("MACD bullish")
        elif macd < macd_signal and macd < 0:
            sell_signals += 1
            signal['reasons'].append("MACD bearish")
        
        # Moving average analysis
        if price > sma20 > sma50:
            buy_signals += 1
            signal['reasons'].append("MA trend up")
        elif price < sma20 < sma50:
            sell_signals += 1
            signal['reasons'].append("MA trend down")
        
        # Determine action
        if buy_signals > sell_signals:
            signal['action'] = 'BUY'
            signal['confidence'] = min(buy_signals / 3.0, 1.0)
        elif sell_signals > buy_signals:
            signal['action'] = 'SELL'
            signal['confidence'] = min(sell_signals / 3.0, 1.0)
        
        return signal
    
    def execute_trade(self, signal, price):
        """Execute trade based on signal"""
        if signal['action'] == 'BUY' and self.position is None:
            # Calculate position size (risk 2% of capital)
            position_size = self.current_balance * 0.5 / price  # Buy with 50% of balance
            self.position = {
                'entry_price': price,
                'size': position_size,
                'entry_time': datetime.now(),
                'entry_signal': signal
            }
            self.current_balance = self.current_balance * 0.5
            
            logger.info(f"✅ BUY: {position_size:.4f} @ ${price:.2f}")
            logger.info(f"   Confidence: {signal['confidence']*100:.1f}%")
            logger.info(f"   Reasons: {', '.join(signal['reasons'])}")
            
            self.trades_executed += 1
            self.last_trade_time = datetime.now()
            
            return True
        
        elif signal['action'] == 'SELL' and self.position is not None:
            # Close position
            exit_price = price
            entry_price = self.position['entry_price']
            size = self.position['size']
            
            pnl = (exit_price - entry_price) * size
            pnl_pct = ((exit_price - entry_price) / entry_price) * 100
            
            self.current_balance += exit_price * size
            
            logger.info(f"🔴 SELL: {size:.4f} @ ${exit_price:.2f}")
            logger.info(f"   PnL: ${pnl:.2f} ({pnl_pct:+.2f}%)")
            logger.info(f"   Confidence: {signal['confidence']*100:.1f}%")
            
            # Store trade
            if self.database:
                self.database.add_system_event(
                    event_type='LIVE_TRADE',
                    message=f"SELL {size:.4f} @ ${exit_price:.2f} | PnL: ${pnl:.2f} ({pnl_pct:+.2f}%)",
                    severity='INFO',
                    details={
                        'side': 'SELL',
                        'entry': entry_price,
                        'exit': exit_price,
                        'size': size,
                        'pnl': pnl,
                        'pnl_pct': pnl_pct
                    }
                )
            
            self.position = None
            self.trades_executed += 1
            self.last_trade_time = datetime.now()
            
            return True
        
        return False
    
    def can_trade(self):
        """Check if enough time has passed since last trade"""
        if self.last_trade_time is None:
            return True
        
        elapsed = (datetime.now() - self.last_trade_time).total_seconds() / 60
        return elapsed >= 15  # 15 minute minimum between trades
    
    def get_portfolio_value(self, current_price):
        """Calculate current portfolio value"""
        cash = self.current_balance
        position_value = 0
        
        if self.position:
            position_value = self.position['size'] * current_price
        
        return cash + position_value
    
    async def run_analysis_cycle(self):
        """Run one analysis cycle"""
        self.analysis_count += 1
        timestamp = datetime.now()
        
        logger.info("\n" + "=" * 80)
        logger.info(f"📊 ANALYSIS CYCLE #{self.analysis_count} - {timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("=" * 80)
        
        try:
            # Update price
            self.price_tracker.update()
            market_data = self.price_tracker.get_market_data()
            
            logger.info(f"💰 Current Price: ${market_data['current_price']:.2f}")
            logger.info(f"   24h High: ${market_data['high_24h']:.2f}")
            logger.info(f"   24h Low: ${market_data['low_24h']:.2f}")
            
            # Get historical data
            df = self.price_tracker.get_hourly_data()
            if df is None or len(df) < 20:
                logger.warning("⚠️ Insufficient data")
                return
            
            # Calculate indicators
            indicators = self.get_technical_indicators(df)
            
            logger.info(f"\n📈 Technical Indicators:")
            logger.info(f"   RSI: {indicators.get('rsi', 0):.2f}")
            logger.info(f"   MACD: {indicators.get('macd', 0):.6f}")
            logger.info(f"   SMA20: ${indicators.get('sma20', 0):.2f}")
            logger.info(f"   SMA50: ${indicators.get('sma50', 0):.2f}")
            
            # Generate signal
            signal = self.generate_signal(indicators, market_data)
            
            logger.info(f"\n🎯 Signal: {signal['action']}")
            logger.info(f"   Confidence: {signal['confidence']*100:.1f}%")
            if signal['reasons']:
                logger.info(f"   Reasons: {', '.join(signal['reasons'])}")
            
            # Execute trade if conditions met
            if self.can_trade():
                self.execute_trade(signal, market_data['current_price'])
            else:
                elapsed = (datetime.now() - self.last_trade_time).total_seconds() / 60
                logger.info(f"⏳ Next trade in {15 - elapsed:.1f} minutes")
            
            # Portfolio status
            portfolio_value = self.get_portfolio_value(market_data['current_price'])
            roi = ((portfolio_value - self.initial_capital) / self.initial_capital) * 100
            
            logger.info(f"\n💼 Portfolio:")
            logger.info(f"   Cash: ${self.current_balance:.2f}")
            if self.position:
                logger.info(f"   Position: {self.position['size']:.4f} @ ${self.position['entry_price']:.2f}")
            logger.info(f"   Total Value: ${portfolio_value:.2f}")
            logger.info(f"   ROI: {roi:+.2f}%")
            logger.info(f"   Trades: {self.trades_executed}")
            
        except Exception as e:
            logger.error(f"❌ Error in analysis cycle: {e}", exc_info=True)
    
    async def run_continuous(self, interval_minutes=15):
        """Run continuous trading"""
        logger.info(f"\n🚀 Starting continuous trading (analysis every {interval_minutes} minutes)")
        logger.info("Press CTRL+C to stop\n")
        
        try:
            cycle = 0
            while True:
                await self.run_analysis_cycle()
                
                logger.info(f"\n⏳ Next analysis in {interval_minutes} minutes...")
                logger.info(f"   (Current time: {datetime.now().strftime('%H:%M:%S')})")
                
                await asyncio.sleep(interval_minutes * 60)
        
        except KeyboardInterrupt:
            logger.info("\n\n⏹️ Trading stopped by user")
            self.close()
    
    def close(self):
        """Close system gracefully"""
        portfolio_value = self.get_portfolio_value(self.price_tracker.current_price or 0)
        roi = ((portfolio_value - self.initial_capital) / self.initial_capital) * 100
        
        logger.info("\n" + "=" * 80)
        logger.info("📊 FINAL SUMMARY")
        logger.info("=" * 80)
        logger.info(f"Initial Capital: ${self.initial_capital:,.2f}")
        logger.info(f"Final Value: ${portfolio_value:,.2f}")
        logger.info(f"ROI: {roi:+.2f}%")
        logger.info(f"Trades Executed: {self.trades_executed}")


async def main():
    # Create logs directory
    Path("logs").mkdir(exist_ok=True)
    
    # Initialize trading system
    trading_system = LiveTradingAI(symbol='BTCUSDT', initial_capital=10000)
    
    # Run continuous trading (analysis every 15 minutes)
    await trading_system.run_continuous(interval_minutes=15)


if __name__ == "__main__":
    asyncio.run(main())
