"""
Technical Indicator Engine
Calculates technical indicators and generates trading signals
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
import logging
from dataclasses import dataclass
import ta
from ta.trend import EMAIndicator, MACD, ADXIndicator
from ta.momentum import RSIIndicator, StochasticOscillator
from ta.volatility import BollingerBands, AverageTrueRange
from ta.volume import VolumeWeightedAveragePrice, OnBalanceVolumeIndicator

logger = logging.getLogger(__name__)


@dataclass
class TechnicalSignal:
    """Technical signal structure"""
    signal: str  # 'BUY', 'SELL', 'HOLD'
    confidence: float  # 0-1
    indicators_agreeing: int
    indicators_total: int
    details: Dict
    timestamp: pd.Timestamp


class TechnicalEngine:
    """
    Generates trading signals based on technical indicators
    """

    def __init__(self, config: Dict):
        self.config = config
        self.min_confirming_indicators = config.get('min_confirming_indicators', 2)
        self.volatility_filter = config.get('volatility_filter', True)

    def calculate_all_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate all technical indicators

        Args:
            df: DataFrame with OHLCV data

        Returns:
            DataFrame with all indicators added
        """
        if df is None or len(df) < 50:
            logger.warning("Insufficient data for technical indicators")
            return df

        df = df.copy()

        # Trend Indicators
        df = self._add_ema_indicators(df)
        df = self._add_macd(df)
        df = self._add_adx(df)

        # Momentum Indicators
        df = self._add_rsi(df)
        df = self._add_stochastic(df)

        # Volatility Indicators
        df = self._add_bollinger_bands(df)
        df = self._add_atr(df)

        # Volume Indicators
        df = self._add_volume_indicators(df)

        logger.debug(f"Calculated all indicators for {len(df)} candles")

        return df

    def _add_ema_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add Exponential Moving Averages"""
        periods = [20, 50, 200]

        for period in periods:
            if len(df) >= period:
                ema = EMAIndicator(close=df['close'], window=period)
                df[f'ema_{period}'] = ema.ema_indicator()

        return df

    def _add_macd(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add MACD indicator"""
        if len(df) >= 26:
            macd = MACD(
                close=df['close'],
                window_fast=12,
                window_slow=26,
                window_sign=9
            )
            df['macd'] = macd.macd()
            df['macd_signal'] = macd.macd_signal()
            df['macd_diff'] = macd.macd_diff()

        return df

    def _add_adx(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add Average Directional Index (trend strength)"""
        if len(df) >= 14:
            adx = ADXIndicator(
                high=df['high'],
                low=df['low'],
                close=df['close'],
                window=14
            )
            df['adx'] = adx.adx()
            df['adx_pos'] = adx.adx_pos()
            df['adx_neg'] = adx.adx_neg()

        return df

    def _add_rsi(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add Relative Strength Index"""
        if len(df) >= 14:
            rsi = RSIIndicator(close=df['close'], window=14)
            df['rsi'] = rsi.rsi()

        return df

    def _add_stochastic(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add Stochastic Oscillator"""
        if len(df) >= 14:
            stoch = StochasticOscillator(
                high=df['high'],
                low=df['low'],
                close=df['close'],
                window=14,
                smooth_window=3
            )
            df['stoch_k'] = stoch.stoch()
            df['stoch_d'] = stoch.stoch_signal()

        return df

    def _add_bollinger_bands(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add Bollinger Bands"""
        if len(df) >= 20:
            bb = BollingerBands(close=df['close'], window=20, window_dev=2)
            df['bb_upper'] = bb.bollinger_hband()
            df['bb_middle'] = bb.bollinger_mavg()
            df['bb_lower'] = bb.bollinger_lband()
            df['bb_width'] = bb.bollinger_wband()

        return df

    def _add_atr(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add Average True Range (volatility)"""
        if len(df) >= 14:
            atr = AverageTrueRange(
                high=df['high'],
                low=df['low'],
                close=df['close'],
                window=14
            )
            df['atr'] = atr.average_true_range()
            df['atr_pct'] = (df['atr'] / df['close']) * 100

        return df

    def _add_volume_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add volume-based indicators"""
        if len(df) >= 20:
            # Volume Moving Average
            df['volume_ma'] = df['volume'].rolling(window=20).mean()

            # On-Balance Volume
            obv = OnBalanceVolumeIndicator(close=df['close'], volume=df['volume'])
            df['obv'] = obv.on_balance_volume()

        return df

    def generate_signal(self, df: pd.DataFrame) -> TechnicalSignal:
        """
        Generate trading signal based on all indicators

        Returns:
            TechnicalSignal object
        """
        if df is None or len(df) < 50:
            return TechnicalSignal(
                signal='HOLD',
                confidence=0.0,
                indicators_agreeing=0,
                indicators_total=0,
                details={'error': 'Insufficient data'},
                timestamp=pd.Timestamp.now()
            )

        # Calculate indicators if not already present
        if 'rsi' not in df.columns:
            df = self.calculate_all_indicators(df)

        # Get latest values
        latest = df.iloc[-1]

        # Check volatility filter
        if self.volatility_filter and 'atr_pct' in df.columns:
            if latest['atr_pct'] > 5.0:  # Extreme volatility
                return TechnicalSignal(
                    signal='HOLD',
                    confidence=0.0,
                    indicators_agreeing=0,
                    indicators_total=0,
                    details={'reason': 'Extreme volatility detected'},
                    timestamp=latest.name
                )

        # Evaluate each indicator
        signals = []

        # 1. RSI
        if 'rsi' in df.columns and not pd.isna(latest['rsi']):
            if latest['rsi'] < 30:
                signals.append(('BUY', 0.7, 'RSI oversold'))
            elif latest['rsi'] > 70:
                signals.append(('SELL', 0.7, 'RSI overbought'))
            else:
                signals.append(('HOLD', 0.3, 'RSI neutral'))

        # 2. MACD
        if 'macd_diff' in df.columns and not pd.isna(latest['macd_diff']):
            prev_macd_diff = df.iloc[-2]['macd_diff'] if len(df) > 1 else 0

            if latest['macd_diff'] > 0 and prev_macd_diff <= 0:
                signals.append(('BUY', 0.8, 'MACD bullish crossover'))
            elif latest['macd_diff'] < 0 and prev_macd_diff >= 0:
                signals.append(('SELL', 0.8, 'MACD bearish crossover'))
            elif latest['macd_diff'] > 0:
                signals.append(('BUY', 0.5, 'MACD bullish'))
            else:
                signals.append(('SELL', 0.5, 'MACD bearish'))

        # 3. EMA Trend
        if all(f'ema_{p}' in df.columns for p in [20, 50, 200]):
            price = latest['close']
            ema20 = latest['ema_20']
            ema50 = latest['ema_50']
            ema200 = latest['ema_200']

            if price > ema20 > ema50 > ema200:
                signals.append(('BUY', 0.9, 'Strong uptrend (EMAs aligned)'))
            elif price < ema20 < ema50 < ema200:
                signals.append(('SELL', 0.9, 'Strong downtrend (EMAs aligned)'))
            elif price > ema50:
                signals.append(('BUY', 0.6, 'Price above EMA50'))
            elif price < ema50:
                signals.append(('SELL', 0.6, 'Price below EMA50'))

        # 4. Bollinger Bands
        if all(col in df.columns for col in ['bb_upper', 'bb_lower']):
            price = latest['close']

            if price <= latest['bb_lower']:
                signals.append(('BUY', 0.6, 'Price at lower Bollinger Band'))
            elif price >= latest['bb_upper']:
                signals.append(('SELL', 0.6, 'Price at upper Bollinger Band'))

        # 5. ADX (trend strength)
        if 'adx' in df.columns and not pd.isna(latest['adx']):
            if latest['adx'] > 25:
                # Strong trend, use directional indicators
                if 'adx_pos' in df.columns and 'adx_neg' in df.columns:
                    if latest['adx_pos'] > latest['adx_neg']:
                        signals.append(('BUY', 0.7, 'Strong uptrend (ADX)'))
                    else:
                        signals.append(('SELL', 0.7, 'Strong downtrend (ADX)'))
            else:
                # Weak trend, range-bound
                signals.append(('HOLD', 0.5, 'Weak trend (ADX)'))

        # 6. Stochastic
        if 'stoch_k' in df.columns and not pd.isna(latest['stoch_k']):
            if latest['stoch_k'] < 20:
                signals.append(('BUY', 0.6, 'Stochastic oversold'))
            elif latest['stoch_k'] > 80:
                signals.append(('SELL', 0.6, 'Stochastic overbought'))

        # 7. Volume Confirmation
        if 'volume_ma' in df.columns and not pd.isna(latest['volume_ma']):
            if latest['volume'] > latest['volume_ma'] * 1.5:
                signals.append(('CONFIRM', 0.3, 'High volume confirmation'))

        # Aggregate signals
        buy_signals = [s for s in signals if s[0] == 'BUY']
        sell_signals = [s for s in signals if s[0] == 'SELL']
        hold_signals = [s for s in signals if s[0] == 'HOLD']

        total_indicators = len([s for s in signals if s[0] != 'CONFIRM'])

        # Determine final signal
        if len(buy_signals) >= self.min_confirming_indicators and \
           len(buy_signals) > len(sell_signals):
            final_signal = 'BUY'
            agreeing = len(buy_signals)
            avg_confidence = sum(s[1] for s in buy_signals) / len(buy_signals)

        elif len(sell_signals) >= self.min_confirming_indicators and \
             len(sell_signals) > len(buy_signals):
            final_signal = 'SELL'
            agreeing = len(sell_signals)
            avg_confidence = sum(s[1] for s in sell_signals) / len(sell_signals)

        else:
            final_signal = 'HOLD'
            agreeing = len(hold_signals)
            avg_confidence = 0.3

        # Build details
        details = {
            'buy_signals': [s[2] for s in buy_signals],
            'sell_signals': [s[2] for s in sell_signals],
            'hold_signals': [s[2] for s in hold_signals],
            'price': float(latest['close']),
            'rsi': float(latest.get('rsi', 0)),
            'macd_diff': float(latest.get('macd_diff', 0)),
            'atr_pct': float(latest.get('atr_pct', 0))
        }

        return TechnicalSignal(
            signal=final_signal,
            confidence=avg_confidence,
            indicators_agreeing=agreeing,
            indicators_total=total_indicators,
            details=details,
            timestamp=latest.name
        )

    def calculate_support_resistance(
        self,
        df: pd.DataFrame,
        window: int = 20
    ) -> Dict:
        """
        Calculate support and resistance levels

        Returns:
            {
                'support': float,
                'resistance': float,
                'pivot': float
            }
        """
        if df is None or len(df) < window:
            return {'support': 0, 'resistance': 0, 'pivot': 0}

        recent = df.tail(window)

        # Calculate pivot point
        high = recent['high'].max()
        low = recent['low'].min()
        close = recent['close'].iloc[-1]

        pivot = (high + low + close) / 3
        support = 2 * pivot - high
        resistance = 2 * pivot - low

        return {
            'support': float(support),
            'resistance': float(resistance),
            'pivot': float(pivot)
        }


# Example usage
if __name__ == "__main__":
    import ccxt

    config = {
        'min_confirming_indicators': 2,
        'volatility_filter': True
    }

    engine = TechnicalEngine(config)

    # Fetch sample data
    exchange = ccxt.binance()
    ohlcv = exchange.fetch_ohlcv('BTC/USDT', '1h', limit=200)

    df = pd.DataFrame(
        ohlcv,
        columns=['timestamp', 'open', 'high', 'low', 'close', 'volume']
    )
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df.set_index('timestamp', inplace=True)

    # Generate signal
    signal = engine.generate_signal(df)

    print(f"Signal: {signal.signal}")
    print(f"Confidence: {signal.confidence:.2f}")
    print(f"Agreeing indicators: {signal.indicators_agreeing}/{signal.indicators_total}")
    print(f"Details: {signal.details}")
