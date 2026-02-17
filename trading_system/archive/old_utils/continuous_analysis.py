#!/usr/bin/env python3
"""
Continuous AI Analysis & Strategy Development
Analyzes historical data, calculates technical indicators, 
develops and backtests strategies continuously
"""

import sqlite3
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
import time
import json
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/continuous_analysis.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class TechnicalAnalyzer:
    """Technical Analysis Engine"""
    
    @staticmethod
    def calculate_sma(prices, period):
        """Simple Moving Average"""
        return prices.rolling(window=period).mean()
    
    @staticmethod
    def calculate_ema(prices, period):
        """Exponential Moving Average"""
        return prices.ewm(span=period, adjust=False).mean()
    
    @staticmethod
    def calculate_rsi(prices, period=14):
        """Relative Strength Index"""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    @staticmethod
    def calculate_macd(prices, fast=12, slow=26, signal=9):
        """MACD Indicator"""
        ema_fast = prices.ewm(span=fast, adjust=False).mean()
        ema_slow = prices.ewm(span=slow, adjust=False).mean()
        macd = ema_fast - ema_slow
        signal_line = macd.ewm(span=signal, adjust=False).mean()
        histogram = macd - signal_line
        return macd, signal_line, histogram
    
    @staticmethod
    def calculate_bollinger_bands(prices, period=20, std_dev=2):
        """Bollinger Bands"""
        sma = prices.rolling(window=period).mean()
        std = prices.rolling(window=period).std()
        upper = sma + (std_dev * std)
        lower = sma - (std_dev * std)
        return upper, sma, lower
    
    @staticmethod
    def calculate_atr(high, low, close, period=14):
        """Average True Range"""
        tr1 = high - low
        tr2 = abs(high - close.shift())
        tr3 = abs(low - close.shift())
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.rolling(window=period).mean()
        return atr


class StrategyBacktester:
    """Strategy Backtesting Engine"""
    
    def __init__(self, df, initial_capital=10000):
        self.df = df.copy()
        self.initial_capital = initial_capital
        self.position = 0
        self.balance = initial_capital
        self.trades = []
        self.equity_curve = []
    
    def strategy_ma_crossover(self):
        """MA Crossover Strategy: Buy when SMA20 > SMA50, Sell when SMA20 < SMA50"""
        self.df['SMA20'] = TechnicalAnalyzer.calculate_sma(self.df['close'], 20)
        self.df['SMA50'] = TechnicalAnalyzer.calculate_sma(self.df['close'], 50)
        
        signals = []
        for i in range(1, len(self.df)):
            if self.df['SMA20'].iloc[i] > self.df['SMA50'].iloc[i] and \
               self.df['SMA20'].iloc[i-1] <= self.df['SMA50'].iloc[i-1]:
                signals.append('BUY')
            elif self.df['SMA20'].iloc[i] < self.df['SMA50'].iloc[i] and \
                 self.df['SMA20'].iloc[i-1] >= self.df['SMA50'].iloc[i-1]:
                signals.append('SELL')
            else:
                signals.append('HOLD')
        
        return signals
    
    def strategy_rsi_oversold(self):
        """RSI Strategy: Buy when RSI < 30, Sell when RSI > 70"""
        self.df['RSI'] = TechnicalAnalyzer.calculate_rsi(self.df['close'])
        
        signals = []
        for rsi in self.df['RSI']:
            if pd.isna(rsi):
                signals.append('HOLD')
            elif rsi < 30:
                signals.append('BUY')
            elif rsi > 70:
                signals.append('SELL')
            else:
                signals.append('HOLD')
        
        return signals
    
    def strategy_macd(self):
        """MACD Strategy: Buy on bullish crossover, Sell on bearish crossover"""
        macd, signal, histogram = TechnicalAnalyzer.calculate_macd(self.df['close'])
        
        signals = []
        for i in range(1, len(self.df)):
            if pd.isna(macd.iloc[i]) or pd.isna(signal.iloc[i]):
                signals.append('HOLD')
            elif macd.iloc[i] > signal.iloc[i] and macd.iloc[i-1] <= signal.iloc[i-1]:
                signals.append('BUY')
            elif macd.iloc[i] < signal.iloc[i] and macd.iloc[i-1] >= signal.iloc[i-1]:
                signals.append('SELL')
            else:
                signals.append('HOLD')
        
        return signals
    
    def strategy_bollinger_bands(self):
        """Bollinger Bands: Buy at lower band, Sell at upper band"""
        upper, middle, lower = TechnicalAnalyzer.calculate_bollinger_bands(self.df['close'])
        
        signals = []
        for i in range(len(self.df)):
            if pd.isna(lower.iloc[i]) or pd.isna(upper.iloc[i]):
                signals.append('HOLD')
            elif self.df['close'].iloc[i] < lower.iloc[i]:
                signals.append('BUY')
            elif self.df['close'].iloc[i] > upper.iloc[i]:
                signals.append('SELL')
            else:
                signals.append('HOLD')
        
        return signals
    
    def execute_strategy(self, signals):
        """Execute strategy and calculate PnL"""
        balance = self.initial_capital
        position = 0
        entry_price = 0
        trades = []
        
        for i, signal in enumerate(signals):
            price = self.df['close'].iloc[i]
            
            if signal == 'BUY' and position == 0:
                position = balance / price
                entry_price = price
                balance = 0
            
            elif signal == 'SELL' and position > 0:
                balance = position * price
                pnl = balance - self.initial_capital
                pnl_pct = (pnl / self.initial_capital) * 100
                trades.append({
                    'entry': entry_price,
                    'exit': price,
                    'pnl': pnl,
                    'pnl_pct': pnl_pct,
                    'bars': i
                })
                position = 0
        
        return trades, balance if position == 0 else position * self.df['close'].iloc[-1]


class ContinuousAnalysis:
    """Continuous Analysis Engine"""
    
    def __init__(self, db_path='data/trading.db'):
        self.db_path = db_path
        self.db_conn = None
        self.analysis_count = 0
    
    def load_historical_data(self):
        """Load historical data from database"""
        try:
            conn = sqlite3.connect(self.db_path)
            query = """
                SELECT timestamp, price FROM signals 
                WHERE signal_type='HISTORICAL_DATA' 
                ORDER BY timestamp ASC
            """
            df = pd.read_sql_query(query, conn)
            conn.close()
            
            # Create OHLCV from prices (simulate with slight variations)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df = df.sort_values('timestamp')
            
            # Simulate OHLCV
            df_ohlcv = pd.DataFrame()
            df_ohlcv['timestamp'] = df['timestamp']
            df_ohlcv['close'] = df['price']
            df_ohlcv['open'] = df['price'] * (1 + np.random.uniform(-0.001, 0.001, len(df)))
            df_ohlcv['high'] = df_ohlcv[['open', 'close']].max(axis=1) * (1 + np.random.uniform(0, 0.002, len(df)))
            df_ohlcv['low'] = df_ohlcv[['open', 'close']].min(axis=1) * (1 - np.random.uniform(0, 0.002, len(df)))
            df_ohlcv['volume'] = np.random.uniform(100, 1000, len(df))
            
            logger.info(f"✅ Loaded {len(df_ohlcv)} historical candles")
            return df_ohlcv
        
        except Exception as e:
            logger.error(f"❌ Error loading data: {e}")
            return None
    
    def load_onchain_data(self):
        """Load on-chain metrics from database"""
        try:
            conn = sqlite3.connect(self.db_path)
            query = """
                SELECT created_at, details FROM system_events 
                WHERE event_type='ONCHAIN_DATA'
                ORDER BY created_at ASC
            """
            df = pd.read_sql_query(query, conn)
            conn.close()
            
            logger.info(f"✅ Loaded {len(df)} on-chain snapshots")
            return df
        
        except Exception as e:
            logger.error(f"❌ Error loading on-chain data: {e}")
            return None
    
    def analyze_technical_indicators(self, df):
        """Analyze technical indicators"""
        logger.info("📊 Analyzing Technical Indicators...")
        
        indicators = {}
        
        # RSI
        rsi = TechnicalAnalyzer.calculate_rsi(df['close'])
        indicators['rsi_current'] = rsi.iloc[-1]
        indicators['rsi_avg'] = rsi.mean()
        
        # MACD
        macd, signal, histogram = TechnicalAnalyzer.calculate_macd(df['close'])
        indicators['macd_current'] = macd.iloc[-1]
        indicators['macd_signal'] = signal.iloc[-1]
        
        # Bollinger Bands
        upper, middle, lower = TechnicalAnalyzer.calculate_bollinger_bands(df['close'])
        bb_width = (upper - lower).mean()
        indicators['bb_width'] = bb_width
        
        # Moving Averages
        sma20 = TechnicalAnalyzer.calculate_sma(df['close'], 20).iloc[-1]
        sma50 = TechnicalAnalyzer.calculate_sma(df['close'], 50).iloc[-1]
        sma200 = TechnicalAnalyzer.calculate_sma(df['close'], 200).iloc[-1]
        
        indicators['sma20'] = sma20
        indicators['sma50'] = sma50
        indicators['sma200'] = sma200
        indicators['current_price'] = df['close'].iloc[-1]
        
        # Price momentum
        price_change_24h = ((df['close'].iloc[-1] - df['close'].iloc[-24]) / df['close'].iloc[-24] * 100) if len(df) > 24 else 0
        indicators['price_change_24h'] = price_change_24h
        
        logger.info(f"   RSI: {indicators['rsi_current']:.2f}")
        logger.info(f"   MACD: {indicators['macd_current']:.6f}")
        logger.info(f"   Price: ${indicators['current_price']:.2f}")
        logger.info(f"   24h Change: {price_change_24h:.2f}%")
        
        return indicators
    
    def backtest_strategies(self, df):
        """Backtest multiple strategies"""
        logger.info("🎯 Backtesting Strategies...")
        
        backtester = StrategyBacktester(df)
        results = {}
        
        # Strategy 1: MA Crossover
        try:
            signals = backtester.strategy_ma_crossover()
            trades, final_balance = backtester.execute_strategy(signals)
            roi = ((final_balance - backtester.initial_capital) / backtester.initial_capital) * 100
            results['MA_Crossover'] = {
                'final_balance': final_balance,
                'roi': roi,
                'trades': len(trades),
                'avg_pnl': np.mean([t['pnl_pct'] for t in trades]) if trades else 0
            }
            logger.info(f"   MA Crossover - ROI: {roi:.2f}%, Trades: {len(trades)}")
        except Exception as e:
            logger.error(f"   MA Crossover Error: {e}")
        
        # Strategy 2: RSI Oversold
        try:
            signals = backtester.strategy_rsi_oversold()
            trades, final_balance = backtester.execute_strategy(signals)
            roi = ((final_balance - backtester.initial_capital) / backtester.initial_capital) * 100
            results['RSI_Oversold'] = {
                'final_balance': final_balance,
                'roi': roi,
                'trades': len(trades),
                'avg_pnl': np.mean([t['pnl_pct'] for t in trades]) if trades else 0
            }
            logger.info(f"   RSI Oversold - ROI: {roi:.2f}%, Trades: {len(trades)}")
        except Exception as e:
            logger.error(f"   RSI Oversold Error: {e}")
        
        # Strategy 3: MACD
        try:
            signals = backtester.strategy_macd()
            trades, final_balance = backtester.execute_strategy(signals)
            roi = ((final_balance - backtester.initial_capital) / backtester.initial_capital) * 100
            results['MACD'] = {
                'final_balance': final_balance,
                'roi': roi,
                'trades': len(trades),
                'avg_pnl': np.mean([t['pnl_pct'] for t in trades]) if trades else 0
            }
            logger.info(f"   MACD - ROI: {roi:.2f}%, Trades: {len(trades)}")
        except Exception as e:
            logger.error(f"   MACD Error: {e}")
        
        # Strategy 4: Bollinger Bands
        try:
            signals = backtester.strategy_bollinger_bands()
            trades, final_balance = backtester.execute_strategy(signals)
            roi = ((final_balance - backtester.initial_capital) / backtester.initial_capital) * 100
            results['Bollinger_Bands'] = {
                'final_balance': final_balance,
                'roi': roi,
                'trades': len(trades),
                'avg_pnl': np.mean([t['pnl_pct'] for t in trades]) if trades else 0
            }
            logger.info(f"   Bollinger Bands - ROI: {roi:.2f}%, Trades: {len(trades)}")
        except Exception as e:
            logger.error(f"   Bollinger Bands Error: {e}")
        
        return results
    
    def analyze_price_patterns(self, df):
        """Analyze price patterns and trends"""
        logger.info("📈 Analyzing Price Patterns...")
        
        patterns = {}
        
        # Volatility
        returns = df['close'].pct_change()
        volatility = returns.std() * np.sqrt(365*24)  # Annualized hourly
        patterns['volatility'] = volatility
        
        # Trend strength
        price_range = df['close'].max() - df['close'].min()
        patterns['price_range'] = price_range
        patterns['price_range_pct'] = (price_range / df['close'].mean()) * 100
        
        # Support/Resistance
        patterns['resistance'] = df['close'].max()
        patterns['support'] = df['close'].min()
        
        # Trend
        sma200 = TechnicalAnalyzer.calculate_sma(df['close'], 200).iloc[-1]
        current_price = df['close'].iloc[-1]
        if current_price > sma200:
            patterns['trend'] = 'BULLISH'
        else:
            patterns['trend'] = 'BEARISH'
        
        logger.info(f"   Volatility: {volatility:.4f}")
        logger.info(f"   Trend: {patterns['trend']}")
        logger.info(f"   Price Range: {price_range:.2f} ({patterns['price_range_pct']:.2f}%)")
        
        return patterns
    
    def run_analysis_cycle(self):
        """Run one complete analysis cycle"""
        self.analysis_count += 1
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        logger.info("=" * 80)
        logger.info(f"📊 ANALYSIS CYCLE #{self.analysis_count} - {timestamp}")
        logger.info("=" * 80)
        
        # Load data
        df_ohlcv = self.load_historical_data()
        df_onchain = self.load_onchain_data()
        
        if df_ohlcv is None or len(df_ohlcv) < 200:
            logger.warning("⚠️ Insufficient data for analysis")
            return
        
        # Analyze technical indicators
        indicators = self.analyze_technical_indicators(df_ohlcv)
        
        # Analyze price patterns
        patterns = self.analyze_price_patterns(df_ohlcv)
        
        # Backtest strategies
        strategies = self.backtest_strategies(df_ohlcv)
        
        # Find best strategy
        if strategies:
            best_strategy = max(strategies.items(), key=lambda x: x[1]['roi'])
            logger.info(f"\n🏆 Best Strategy: {best_strategy[0]} (ROI: {best_strategy[1]['roi']:.2f}%)")
        
        # Summary
        logger.info("\n" + "=" * 80)
        logger.info("📋 ANALYSIS SUMMARY")
        logger.info("=" * 80)
        logger.info(f"Data Points: {len(df_ohlcv)} candles")
        logger.info(f"On-Chain Snapshots: {len(df_onchain)} records")
        logger.info(f"Current Price: ${indicators['current_price']:.2f}")
        logger.info(f"RSI: {indicators['rsi_current']:.2f}")
        logger.info(f"Trend: {patterns['trend']}")
        logger.info("")
        
        return {
            'timestamp': timestamp,
            'indicators': indicators,
            'patterns': patterns,
            'strategies': strategies
        }
    
    def continuous_run(self, interval_minutes=30):
        """Run analysis continuously"""
        logger.info(f"\n🚀 Starting Continuous Analysis (every {interval_minutes} minutes)")
        logger.info("Press CTRL+C to stop\n")
        
        try:
            while True:
                self.run_analysis_cycle()
                
                logger.info(f"\n⏳ Next analysis in {interval_minutes} minutes...")
                logger.info(f"   (Current time: {datetime.now().strftime('%H:%M:%S')})\n")
                
                time.sleep(interval_minutes * 60)
        
        except KeyboardInterrupt:
            logger.info("\n\n⏹️  Analysis stopped by user")


if __name__ == "__main__":
    # Create logs directory
    Path("logs").mkdir(exist_ok=True)
    
    # Start continuous analysis
    analyzer = ContinuousAnalysis()
    
    # Run every 30 minutes
    analyzer.continuous_run(interval_minutes=30)
