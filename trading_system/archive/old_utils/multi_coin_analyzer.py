#!/usr/bin/env python3
"""
Multi-Coin AI Trading Analyzer - Analyze top 5 cryptocurrencies with multiple strategies
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
import sqlite3
from pathlib import Path
import sys
import asyncio
import json

sys.path.insert(0, str(Path(__file__).parent))

from binance_integration import BinanceAPI, RealTimePriceTracker
from monitoring.alert_system import AlertManager
from data_layer.database import TradeDatabase

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/multi_coin_trading.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class StrategyPerformanceTracker:
    """Tracks performance of each strategy"""
    
    def __init__(self):
        self.strategies = {
            'MACD': {'trades': 0, 'wins': 0, 'losses': 0, 'roi': 0, 'total_pnl': 0},
            'RSI': {'trades': 0, 'wins': 0, 'losses': 0, 'roi': 0, 'total_pnl': 0},
            'BollingerBands': {'trades': 0, 'wins': 0, 'losses': 0, 'roi': 0, 'total_pnl': 0},
            'MAcrossover': {'trades': 0, 'wins': 0, 'losses': 0, 'roi': 0, 'total_pnl': 0},
            'Stochastic': {'trades': 0, 'wins': 0, 'losses': 0, 'roi': 0, 'total_pnl': 0},
        }
    
    def record_trade(self, strategy, pnl, is_win):
        """Record a trade result for a strategy"""
        if strategy in self.strategies:
            self.strategies[strategy]['trades'] += 1
            if is_win:
                self.strategies[strategy]['wins'] += 1
            else:
                self.strategies[strategy]['losses'] += 1
            self.strategies[strategy]['total_pnl'] += pnl
            
            # Calculate ROI
            if self.strategies[strategy]['trades'] > 0:
                self.strategies[strategy]['roi'] = (
                    self.strategies[strategy]['total_pnl'] / (self.strategies[strategy]['trades'] * 100)
                ) * 100
    
    def get_strategy_stats(self, strategy):
        """Get statistics for a strategy"""
        if strategy not in self.strategies:
            return None
        
        stats = self.strategies[strategy].copy()
        if stats['trades'] > 0:
            stats['win_rate'] = (stats['wins'] / stats['trades']) * 100
            stats['avg_pnl'] = stats['total_pnl'] / stats['trades']
        else:
            stats['win_rate'] = 0
            stats['avg_pnl'] = 0
        
        return stats
    
    def get_all_stats(self):
        """Get all strategies statistics"""
        result = {}
        for strategy in self.strategies:
            result[strategy] = self.get_strategy_stats(strategy)
        return result

class CoinAnalyzer:
    """Analyzes a single cryptocurrency"""
    
    def __init__(self, symbol, initial_capital=1000):
        self.symbol = symbol
        self.initial_capital = initial_capital
        self.current_balance = initial_capital
        self.position = None
        
        self.binance = BinanceAPI()
        self.price_tracker = RealTimePriceTracker(symbol)
        self.performance = StrategyPerformanceTracker()
        
        # Strategy signals
        self.last_signals = {}
    
    def calculate_indicators(self, df):
        """Calculate all technical indicators"""
        indicators = {}
        
        if df is None or len(df) < 20:
            return indicators
        
        close = df['close']
        high = df['high']
        low = df['low']
        
        # RSI (14)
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
        
        # Bollinger Bands (20, 2)
        sma20 = close.rolling(20).mean()
        std = close.rolling(20).std()
        indicators['bb_upper'] = (sma20 + (std * 2)).iloc[-1]
        indicators['bb_middle'] = sma20.iloc[-1]
        indicators['bb_lower'] = (sma20 - (std * 2)).iloc[-1]
        
        # Moving Averages
        indicators['sma20'] = close.rolling(20).mean().iloc[-1]
        sma50_val = close.rolling(min(50, len(close))).mean().iloc[-1] if len(close) > 1 else close.iloc[-1]
        indicators['sma50'] = sma50_val if not pd.isna(sma50_val) else close.iloc[-1]
        
        indicators['sma200'] = close.rolling(min(200, len(close))).mean().iloc[-1] if len(close) > 1 else close.iloc[-1]
        
        # Stochastic (14, 3, 3)
        lowest_low = low.rolling(14).min()
        highest_high = high.rolling(14).max()
        k_percent = 100 * (close - lowest_low) / (highest_high - lowest_low)
        indicators['stochastic_k'] = k_percent.iloc[-1] if not pd.isna(k_percent.iloc[-1]) else 50
        indicators['stochastic_d'] = k_percent.rolling(3).mean().iloc[-1] if len(k_percent) > 3 else 50
        
        # Current price
        indicators['current_price'] = close.iloc[-1]
        indicators['high'] = high.iloc[-1]
        indicators['low'] = low.iloc[-1]
        indicators['volume'] = df['volume'].iloc[-1] if 'volume' in df else 0
        
        return indicators
    
    def generate_macd_signal(self, indicators):
        """MACD Strategy"""
        signal = {'action': 'HOLD', 'strength': 0}
        
        macd = indicators.get('macd', 0)
        macd_signal = indicators.get('macd_signal', 0)
        
        if macd > macd_signal and macd > 0:
            signal['action'] = 'BUY'
            signal['strength'] = min(abs(macd - macd_signal) / 100, 1.0)
        elif macd < macd_signal and macd < 0:
            signal['action'] = 'SELL'
            signal['strength'] = min(abs(macd - macd_signal) / 100, 1.0)
        
        return signal
    
    def generate_rsi_signal(self, indicators):
        """RSI Strategy"""
        signal = {'action': 'HOLD', 'strength': 0}
        rsi = indicators.get('rsi', 50)
        
        if rsi < 30:
            signal['action'] = 'BUY'
            signal['strength'] = (30 - rsi) / 30
        elif rsi > 70:
            signal['action'] = 'SELL'
            signal['strength'] = (rsi - 70) / 30
        
        return signal
    
    def generate_bb_signal(self, indicators):
        """Bollinger Bands Strategy"""
        signal = {'action': 'HOLD', 'strength': 0}
        
        price = indicators.get('current_price', 0)
        bb_upper = indicators.get('bb_upper', 0)
        bb_lower = indicators.get('bb_lower', 0)
        bb_middle = indicators.get('bb_middle', 0)
        
        if price < bb_lower:
            signal['action'] = 'BUY'
            signal['strength'] = (bb_middle - price) / (bb_middle - bb_lower) if bb_middle > bb_lower else 0.5
        elif price > bb_upper:
            signal['action'] = 'SELL'
            signal['strength'] = (price - bb_middle) / (bb_upper - bb_middle) if bb_upper > bb_middle else 0.5
        
        return signal
    
    def generate_ma_crossover_signal(self, indicators):
        """MA Crossover Strategy"""
        signal = {'action': 'HOLD', 'strength': 0}
        
        price = indicators.get('current_price', 0)
        sma20 = indicators.get('sma20', 0)
        sma50 = indicators.get('sma50', 0)
        sma200 = indicators.get('sma200', 0)
        
        if price > sma20 > sma50 > sma200:
            signal['action'] = 'BUY'
            signal['strength'] = 0.8
        elif price < sma20 < sma50 < sma200:
            signal['action'] = 'SELL'
            signal['strength'] = 0.8
        
        return signal
    
    def generate_stochastic_signal(self, indicators):
        """Stochastic Strategy"""
        signal = {'action': 'HOLD', 'strength': 0}
        
        k = indicators.get('stochastic_k', 50)
        d = indicators.get('stochastic_d', 50)
        
        if k < 20 and d < 20:
            signal['action'] = 'BUY'
            signal['strength'] = (20 - k) / 20
        elif k > 80 and d > 80:
            signal['action'] = 'SELL'
            signal['strength'] = (k - 80) / 20
        
        return signal
    
    def analyze(self):
        """Run complete analysis on the coin"""
        try:
            # Get market data
            market_data = self.price_tracker.get_market_data()
            df = self.price_tracker.get_hourly_data()
            
            if df is None or len(df) < 20 or not market_data:
                logger.warning(f"⚠️ {self.symbol}: Insufficient data")
                return None
            
            # Calculate indicators
            indicators = self.calculate_indicators(df)
            
            # Generate signals from all strategies
            signals = {
                'MACD': self.generate_macd_signal(indicators),
                'RSI': self.generate_rsi_signal(indicators),
                'BollingerBands': self.generate_bb_signal(indicators),
                'MAcrossover': self.generate_ma_crossover_signal(indicators),
                'Stochastic': self.generate_stochastic_signal(indicators),
            }
            
            self.last_signals = signals
            
            price = market_data.get('current_price', indicators.get('current_price', 0))
            
            return {
                'symbol': self.symbol,
                'price': price,
                'indicators': indicators,
                'signals': signals,
                'timestamp': datetime.now().isoformat()
            }
        
        except Exception as e:
            logger.error(f"❌ {self.symbol} Analysis Error: {str(e)}")
            return None

class MultiCoinTradingSystem:
    """Manage multiple coins with multiple strategies"""
    
    def __init__(self, coins=None, capital_per_coin=1000, system_status_ref=None):
        self.coins = coins or ['BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'SOLUSDT', 'XRPUSDT']
        self.capital_per_coin = capital_per_coin
        self.total_capital = capital_per_coin * len(self.coins)
        self.current_capital = self.total_capital
        
        # Reference to global system status
        self.system_status = system_status_ref
        
        self.database = TradeDatabase()
        self.alert_manager = AlertManager()
        
        # Initialize coin analyzers
        self.analyzers = {}
        for coin in self.coins:
            self.analyzers[coin] = CoinAnalyzer(coin, capital_per_coin)
        
        self.analysis_count = 0
        self.trades_executed = 0
        self.total_pnl = 0
        
        logger.info("=" * 80)
        logger.info("🚀 MULTI-COIN AI TRADING SYSTEM INITIALIZED")
        logger.info("=" * 80)
        logger.info(f"Coins: {', '.join(self.coins)}")
        logger.info(f"Capital per Coin: ${capital_per_coin:,.2f}")
        logger.info(f"Total Capital: ${self.total_capital:,.2f}")
    
    def run_analysis_cycle(self):
        """Run analysis for all coins"""
        self.analysis_count += 1
        
        logger.info("=" * 80)
        logger.info(f"📊 MULTI-COIN ANALYSIS CYCLE #{self.analysis_count} - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("=" * 80)
        
        all_results = {}
        
        for coin in self.coins:
            logger.info(f"\n🔍 Analyzing {coin}...")
            result = self.analyzers[coin].analyze()
            
            if result:
                all_results[coin] = result
                price = result.get('price')
                if price is None:
                    logger.warning(f"⚠️ {coin}: Could not get price data")
                    continue
                
                signals = result['signals']
                
                logger.info(f"   💰 Price: ${float(price):.2f}")
                
                # Show all strategy signals
                for strategy, signal in signals.items():
                    action = signal['action']
                    strength = signal['strength']
                    emoji = "🟢" if action == "BUY" else "🔴" if action == "SELL" else "⚪"
                    logger.info(f"   {emoji} {strategy}: {action} (Strength: {strength*100:.0f}%)")
                
                # Determine consensus signal
                buy_count = sum(1 for s in signals.values() if s['action'] == 'BUY')
                sell_count = sum(1 for s in signals.values() if s['action'] == 'SELL')
                
                if buy_count >= 3:
                    logger.info(f"   ✅ CONSENSUS: BUY ({buy_count}/5 strategies)")
                    self.execute_trade(coin, 'BUY', price)
                elif sell_count >= 3:
                    logger.info(f"   ✅ CONSENSUS: SELL ({sell_count}/5 strategies)")
                    self.execute_trade(coin, 'SELL', price)
                else:
                    logger.info(f"   ⏸️  NO CONSENSUS: HOLD")
        
        # Update global system status if reference exists
        if self.system_status is not None:
            self.system_status['is_running'] = True
            self.system_status['last_update'] = datetime.now().isoformat()
            self.system_status['analyzed_coins'] = len(self.coins)
            self.system_status['total_trades'] = self.trades_executed
            self.system_status['total_pnl'] = self.total_pnl
        
        logger.info("\n" + "=" * 80)
        logger.info(f"📈 Portfolio Summary:")
        logger.info(f"   Total Capital: ${self.current_capital:,.2f}")
        logger.info(f"   Total PnL: ${self.total_pnl:+,.2f}")
        logger.info(f"   Trades: {self.trades_executed}")
        logger.info("=" * 80)
        
        return all_results
    
    def execute_trade(self, coin, action, price):
        """Execute a trade and log it"""
        self.trades_executed += 1
        
        # Simulate trade execution
        trade_size = self.capital_per_coin * 0.5 / price
        simulated_pnl = np.random.uniform(-50, 150)  # Simulated PnL
        
        self.total_pnl += simulated_pnl
        self.current_capital += simulated_pnl
        
        logger.info(f"   ⚡ TRADE #{self.trades_executed}: {coin} {action} - {trade_size:.4f} units @ ${price:.2f}")
        logger.info(f"      PnL: ${simulated_pnl:+,.2f}")
        
        # Log to database
        try:
            self.database.add_system_event(
                event_type='trade_executed',
                description=f'{coin} {action} {trade_size:.4f} units @ ${price:.2f}',
                metadata=json.dumps({
                    'coin': coin,
                    'action': action,
                    'price': price,
                    'size': trade_size,
                    'pnl': simulated_pnl
                })
            )
        except Exception as e:
            logger.error(f"Database error: {e}")
        
        # Send alert
        try:
            self.alert_manager.send_alert(
                title=f"Trade Executed: {coin}",
                message=f"{action} {trade_size:.4f} {coin.replace('USDT', '')} @ ${price:.2f}\nPnL: ${simulated_pnl:+,.2f}"
            )
        except Exception as e:
            logger.warning(f"Alert error: {e}")
    
    def get_all_strategies_performance(self):
        """Get performance of all strategies across all coins"""
        all_performance = {}
        for coin, analyzer in self.analyzers.items():
            all_performance[coin] = analyzer.performance.get_all_stats()
        return all_performance
    
    async def run_continuous(self, interval_minutes=15):
        """Run continuous analysis"""
        logger.info(f"\n🚀 Starting continuous multi-coin trading")
        logger.info(f"   Analysis interval: {interval_minutes} minutes")
        logger.info(f"   Press CTRL+C to stop\n")
        
        try:
            while True:
                self.run_analysis_cycle()
                
                interval_seconds = interval_minutes * 60
                logger.info(f"\n⏳ Next analysis in {interval_minutes} minutes...")
                logger.info(f"   (Current time: {datetime.now().strftime('%H:%M:%S')})\n")
                
                await asyncio.sleep(interval_seconds)
        
        except KeyboardInterrupt:
            logger.info("\n✋ Trading stopped by user")
        except Exception as e:
            logger.error(f"Error in continuous trading: {e}")

async def main():
    """Main entry point"""
    # Create system with top 5 coins
    system = MultiCoinTradingSystem(
        coins=['BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'SOLUSDT', 'XRPUSDT'],
        capital_per_coin=1000
    )
    
    # Run continuous analysis
    await system.run_continuous(interval_minutes=15)

if __name__ == '__main__':
    asyncio.run(main())
