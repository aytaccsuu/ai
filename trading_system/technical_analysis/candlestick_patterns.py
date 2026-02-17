"""
CANDLESTICK PATTERN ANALYZER
Mum formasyonlarını okur ve trading sinyali verir
"""

from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)


class CandlestickAnalyzer:
    """
    Candlestick pattern recognition
    - Bullish/Bearish patterns
    - Reversal signals
    - Continuation patterns
    """

    def __init__(self):
        self.patterns_found = []

    def analyze_candles(self, ohlcv_data: List[Dict]) -> Dict:
        """
        Analyze candlestick patterns

        Args:
            ohlcv_data: List of OHLCV dicts with keys: open, high, low, close, volume

        Returns:
            {
                'signal': 'BULLISH'/'BEARISH'/'NEUTRAL',
                'strength': 0-100,
                'patterns': [...],
                'reasoning': str
            }
        """
        if not ohlcv_data or len(ohlcv_data) < 3:
            return {
                'signal': 'NEUTRAL',
                'strength': 0,
                'patterns': [],
                'reasoning': 'Insufficient candle data'
            }

        # Get recent candles
        current = ohlcv_data[-1]
        prev1 = ohlcv_data[-2]
        prev2 = ohlcv_data[-3] if len(ohlcv_data) >= 3 else None

        patterns = []
        signal = 'NEUTRAL'
        strength = 0
        reasoning_parts = []

        # ========== BULLISH REVERSAL PATTERNS ==========

        # 1. HAMMER (Bullish reversal)
        if self._is_hammer(current):
            patterns.append('HAMMER')
            signal = 'BULLISH'
            strength += 30
            reasoning_parts.append("Hammer (reversal bottom)")

        # 2. BULLISH ENGULFING
        if self._is_bullish_engulfing(prev1, current):
            patterns.append('BULLISH_ENGULFING')
            signal = 'BULLISH'
            strength += 40
            reasoning_parts.append("Bullish Engulfing (strong reversal)")

        # 3. MORNING STAR (3-candle pattern)
        if prev2 and self._is_morning_star(prev2, prev1, current):
            patterns.append('MORNING_STAR')
            signal = 'BULLISH'
            strength += 50
            reasoning_parts.append("Morning Star (major reversal)")

        # 4. PIERCING PATTERN
        if self._is_piercing_pattern(prev1, current):
            patterns.append('PIERCING')
            signal = 'BULLISH'
            strength += 35
            reasoning_parts.append("Piercing Pattern")

        # 5. THREE WHITE SOLDIERS
        if prev2 and self._is_three_white_soldiers(prev2, prev1, current):
            patterns.append('THREE_WHITE_SOLDIERS')
            signal = 'BULLISH'
            strength += 45
            reasoning_parts.append("Three White Soldiers (strong uptrend)")

        # ========== BEARISH REVERSAL PATTERNS ==========

        # 6. SHOOTING STAR (Bearish reversal)
        if self._is_shooting_star(current):
            patterns.append('SHOOTING_STAR')
            signal = 'BEARISH'
            strength += 30
            reasoning_parts.append("Shooting Star (reversal top)")

        # 7. BEARISH ENGULFING
        if self._is_bearish_engulfing(prev1, current):
            patterns.append('BEARISH_ENGULFING')
            signal = 'BEARISH'
            strength += 40
            reasoning_parts.append("Bearish Engulfing (strong reversal)")

        # 8. EVENING STAR
        if prev2 and self._is_evening_star(prev2, prev1, current):
            patterns.append('EVENING_STAR')
            signal = 'BEARISH'
            strength += 50
            reasoning_parts.append("Evening Star (major reversal)")

        # 9. DARK CLOUD COVER
        if self._is_dark_cloud_cover(prev1, current):
            patterns.append('DARK_CLOUD')
            signal = 'BEARISH'
            strength += 35
            reasoning_parts.append("Dark Cloud Cover")

        # 10. THREE BLACK CROWS
        if prev2 and self._is_three_black_crows(prev2, prev1, current):
            patterns.append('THREE_BLACK_CROWS')
            signal = 'BEARISH'
            strength += 45
            reasoning_parts.append("Three Black Crows (strong downtrend)")

        # ========== DOJI PATTERNS (Indecision) ==========

        # 11. DOJI
        if self._is_doji(current):
            patterns.append('DOJI')
            # Doji can be bullish or bearish depending on context
            if signal == 'NEUTRAL':
                signal = 'NEUTRAL'
            reasoning_parts.append("Doji (indecision/reversal)")

        # Build final reasoning
        reasoning = " + ".join(reasoning_parts) if reasoning_parts else "No clear pattern"

        result = {
            'signal': signal,
            'strength': min(strength, 100),
            'patterns': patterns,
            'reasoning': reasoning,
            'candle_analysis': {
                'current_color': 'GREEN' if current['close'] > current['open'] else 'RED',
                'body_size': abs(current['close'] - current['open']),
                'upper_wick': current['high'] - max(current['open'], current['close']),
                'lower_wick': min(current['open'], current['close']) - current['low']
            }
        }

        if patterns:
            logger.info(f"[CANDLE] Patterns found: {', '.join(patterns)} - {signal} ({strength}%)")

        return result

    # ========== PATTERN DETECTION METHODS ==========

    def _is_hammer(self, candle: Dict) -> bool:
        """Hammer: Small body, long lower wick, little/no upper wick"""
        body = abs(candle['close'] - candle['open'])
        lower_wick = min(candle['open'], candle['close']) - candle['low']
        upper_wick = candle['high'] - max(candle['open'], candle['close'])
        total_range = candle['high'] - candle['low']

        if total_range == 0:
            return False

        # Hammer criteria
        return (
            body / total_range < 0.3 and  # Small body
            lower_wick / total_range > 0.6 and  # Long lower wick
            upper_wick / total_range < 0.1  # Small/no upper wick
        )

    def _is_shooting_star(self, candle: Dict) -> bool:
        """Shooting Star: Small body, long upper wick, little/no lower wick"""
        body = abs(candle['close'] - candle['open'])
        lower_wick = min(candle['open'], candle['close']) - candle['low']
        upper_wick = candle['high'] - max(candle['open'], candle['close'])
        total_range = candle['high'] - candle['low']

        if total_range == 0:
            return False

        return (
            body / total_range < 0.3 and
            upper_wick / total_range > 0.6 and
            lower_wick / total_range < 0.1
        )

    def _is_bullish_engulfing(self, prev: Dict, current: Dict) -> bool:
        """Bullish Engulfing: Green candle engulfs previous red candle"""
        prev_is_red = prev['close'] < prev['open']
        current_is_green = current['close'] > current['open']

        return (
            prev_is_red and
            current_is_green and
            current['open'] <= prev['close'] and
            current['close'] >= prev['open']
        )

    def _is_bearish_engulfing(self, prev: Dict, current: Dict) -> bool:
        """Bearish Engulfing: Red candle engulfs previous green candle"""
        prev_is_green = prev['close'] > prev['open']
        current_is_red = current['close'] < current['open']

        return (
            prev_is_green and
            current_is_red and
            current['open'] >= prev['close'] and
            current['close'] <= prev['open']
        )

    def _is_morning_star(self, candle1: Dict, candle2: Dict, candle3: Dict) -> bool:
        """Morning Star: Red, Doji/Small, Green (bullish reversal)"""
        c1_is_red = candle1['close'] < candle1['open']
        c2_is_small = abs(candle2['close'] - candle2['open']) / (candle2['high'] - candle2['low']) < 0.3 if (candle2['high'] - candle2['low']) > 0 else False
        c3_is_green = candle3['close'] > candle3['open']

        return c1_is_red and c2_is_small and c3_is_green

    def _is_evening_star(self, candle1: Dict, candle2: Dict, candle3: Dict) -> bool:
        """Evening Star: Green, Doji/Small, Red (bearish reversal)"""
        c1_is_green = candle1['close'] > candle1['open']
        c2_is_small = abs(candle2['close'] - candle2['open']) / (candle2['high'] - candle2['low']) < 0.3 if (candle2['high'] - candle2['low']) > 0 else False
        c3_is_red = candle3['close'] < candle3['open']

        return c1_is_green and c2_is_small and c3_is_red

    def _is_piercing_pattern(self, prev: Dict, current: Dict) -> bool:
        """Piercing: Red candle, then green opens below and closes above midpoint"""
        prev_is_red = prev['close'] < prev['open']
        current_is_green = current['close'] > current['open']
        prev_midpoint = (prev['open'] + prev['close']) / 2

        return (
            prev_is_red and
            current_is_green and
            current['open'] < prev['close'] and
            current['close'] > prev_midpoint
        )

    def _is_dark_cloud_cover(self, prev: Dict, current: Dict) -> bool:
        """Dark Cloud: Green candle, then red opens above and closes below midpoint"""
        prev_is_green = prev['close'] > prev['open']
        current_is_red = current['close'] < current['open']
        prev_midpoint = (prev['open'] + prev['close']) / 2

        return (
            prev_is_green and
            current_is_red and
            current['open'] > prev['close'] and
            current['close'] < prev_midpoint
        )

    def _is_three_white_soldiers(self, c1: Dict, c2: Dict, c3: Dict) -> bool:
        """Three White Soldiers: 3 consecutive green candles with higher closes"""
        return (
            c1['close'] > c1['open'] and
            c2['close'] > c2['open'] and
            c3['close'] > c3['open'] and
            c2['close'] > c1['close'] and
            c3['close'] > c2['close']
        )

    def _is_three_black_crows(self, c1: Dict, c2: Dict, c3: Dict) -> bool:
        """Three Black Crows: 3 consecutive red candles with lower closes"""
        return (
            c1['close'] < c1['open'] and
            c2['close'] < c2['open'] and
            c3['close'] < c3['open'] and
            c2['close'] < c1['close'] and
            c3['close'] < c2['close']
        )

    def _is_doji(self, candle: Dict) -> bool:
        """Doji: Open and close are very close (indecision)"""
        body = abs(candle['close'] - candle['open'])
        total_range = candle['high'] - candle['low']

        if total_range == 0:
            return False

        return body / total_range < 0.1


# Test
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    analyzer = CandlestickAnalyzer()

    # Test data: Bullish Engulfing
    test_candles = [
        {'open': 100, 'high': 102, 'low': 98, 'close': 99, 'volume': 1000},  # Red
        {'open': 98, 'high': 105, 'low': 97, 'close': 104, 'volume': 1500},  # Green engulfing
    ]

    result = analyzer.analyze_candles(test_candles)
    print("\n" + "="*80)
    print("CANDLESTICK ANALYSIS:")
    print("="*80)
    print(f"Signal: {result['signal']}")
    print(f"Strength: {result['strength']}%")
    print(f"Patterns: {', '.join(result['patterns'])}")
    print(f"Reasoning: {result['reasoning']}")
    print("="*80)
