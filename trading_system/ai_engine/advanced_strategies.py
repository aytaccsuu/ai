"""
Advanced Trading Strategies
Professional trader techniques that are missing from the current system
"""

import logging
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


class AdvancedStrategies:
    """
    Advanced professional trading strategies:
    1. Fibonacci Retracement
    2. Volume Profile & VWAP
    3. Orderbook Imbalance
    4. Smart Money Concepts (SMC)
    5. Wyckoff Method
    6. Elliott Wave (simplified)
    """

    def __init__(self):
        self.fib_levels = [0, 0.236, 0.382, 0.5, 0.618, 0.786, 1.0]

    def fibonacci_retracement(
        self,
        highs: List[float],
        lows: List[float],
        current_price: float
    ) -> Optional[Dict]:
        """
        Fibonacci Retracement Analysis
        Find recent swing high/low and calculate fib levels
        Returns buy/sell signals based on fib level bounces
        """
        try:
            # Find recent swing high and low (last 20-50 candles)
            recent_high = max(highs[-50:])
            recent_low = min(lows[-50:])

            # Calculate Fibonacci levels
            price_range = recent_high - recent_low
            fib_levels_prices = {}

            for level in self.fib_levels:
                # For uptrend (retracement from high)
                fib_price = recent_high - (price_range * level)
                fib_levels_prices[level] = fib_price

            # Find closest fib level to current price
            closest_level = None
            min_distance = float('inf')

            for level, price in fib_levels_prices.items():
                distance = abs(current_price - price)
                if distance < min_distance:
                    min_distance = distance
                    closest_level = level

            # Distance as percentage
            distance_pct = (min_distance / current_price) * 100

            # SIGNAL: Bouncing from key fib level (0.618, 0.5, 0.382)
            signal = None
            confidence = 0

            if distance_pct < 0.5:  # Within 0.5% of fib level
                if closest_level in [0.618, 0.5, 0.382]:  # Golden ratios
                    # Check if bouncing up (BUY signal)
                    if current_price > lows[-1]:
                        signal = 'BUY'
                        confidence = 0.85 if closest_level == 0.618 else 0.80
                    # Check if rejecting down (SELL signal)
                    elif current_price < highs[-1]:
                        signal = 'SELL'
                        confidence = 0.83

            return {
                'signal': signal,
                'confidence': confidence,
                'closest_fib_level': closest_level,
                'distance_pct': distance_pct,
                'fib_levels': fib_levels_prices,
                'swing_high': recent_high,
                'swing_low': recent_low,
                'reasoning': f"Fib {closest_level:.3f} @ ${fib_levels_prices[closest_level]:.2f} (distance: {distance_pct:.2f}%)"
            }

        except Exception as e:
            logger.error(f"Fibonacci analysis error: {e}")
            return None

    def volume_profile_analysis(
        self,
        ohlcv_data: List,
        current_price: float
    ) -> Optional[Dict]:
        """
        Volume Profile & VWAP Analysis
        Identify high-volume nodes (support/resistance)
        """
        try:
            if len(ohlcv_data) < 50:
                return None

            # Calculate VWAP (Volume Weighted Average Price)
            total_volume = 0
            total_pv = 0  # price * volume

            for candle in ohlcv_data[-50:]:
                typical_price = (candle['high'] + candle['low'] + candle['close']) / 3
                volume = candle['volume']
                total_pv += typical_price * volume
                total_volume += volume

            vwap = total_pv / total_volume if total_volume > 0 else current_price

            # Calculate volume profile (price levels with high volume)
            price_levels = {}
            for candle in ohlcv_data[-50:]:
                # Round price to nearest dollar for grouping
                price_key = round(candle['close'], 0)
                if price_key not in price_levels:
                    price_levels[price_key] = 0
                price_levels[price_key] += candle['volume']

            # Find high volume nodes (HVN)
            sorted_levels = sorted(price_levels.items(), key=lambda x: x[1], reverse=True)
            hvn_levels = [price for price, vol in sorted_levels[:3]]  # Top 3 HVN

            # FIX 11: Point of Control (POC) = price level with highest volume
            poc_price = sorted_levels[0][0] if sorted_levels else current_price

            # FIX 11: Value Area = 70% of total volume
            # Sort by price level, accumulate volume from POC outward
            total_vol_all = sum(v for _, v in price_levels.items())
            value_area_target = total_vol_all * 0.70
            # Start from POC and expand outward to capture 70% of volume
            sorted_by_price = sorted(price_levels.items(), key=lambda x: x[0])
            poc_idx = next((i for i, (p, _) in enumerate(sorted_by_price) if p == poc_price), 0)
            lo_idx, hi_idx = poc_idx, poc_idx
            accumulated = sorted_by_price[poc_idx][1] if sorted_by_price else 0
            while accumulated < value_area_target:
                expand_lo = lo_idx > 0
                expand_hi = hi_idx < len(sorted_by_price) - 1
                if not expand_lo and not expand_hi:
                    break
                lo_vol = sorted_by_price[lo_idx - 1][1] if expand_lo else 0
                hi_vol = sorted_by_price[hi_idx + 1][1] if expand_hi else 0
                if hi_vol >= lo_vol and expand_hi:
                    hi_idx += 1
                    accumulated += sorted_by_price[hi_idx][1]
                elif expand_lo:
                    lo_idx -= 1
                    accumulated += sorted_by_price[lo_idx][1]
                else:
                    hi_idx += 1
                    accumulated += sorted_by_price[hi_idx][1]

            value_area_low  = sorted_by_price[lo_idx][0] if sorted_by_price else current_price * 0.97
            value_area_high = sorted_by_price[hi_idx][0] if sorted_by_price else current_price * 1.03

            # SIGNAL: Price near VWAP
            distance_to_vwap = ((current_price - vwap) / vwap) * 100
            signal = None
            confidence = 0

            if abs(distance_to_vwap) < 0.5:  # Very close to VWAP
                # VWAP acts as dynamic support/resistance
                if current_price > vwap:
                    signal = 'BUY'  # Above VWAP = bullish
                    confidence = 0.82
                else:
                    signal = 'SELL'  # Below VWAP = bearish
                    confidence = 0.80

            # Check if near high volume node (strong S/R)
            near_hvn = any(abs(current_price - hvn) / current_price * 100 < 1.0 for hvn in hvn_levels)

            # Value area signal: at VAL = potential support, at VAH = potential resistance
            if current_price <= value_area_low * 1.005:
                signal = 'BUY'
                confidence = max(confidence, 0.78)
            elif current_price >= value_area_high * 0.995:
                signal = 'SELL'
                confidence = max(confidence, 0.76)

            return {
                'vwap': vwap,
                'distance_to_vwap_pct': distance_to_vwap,
                'hvn_levels': hvn_levels,
                'near_hvn': near_hvn,
                'poc_price': poc_price,           # FIX 11
                'value_area_low': value_area_low,  # FIX 11
                'value_area_high': value_area_high, # FIX 11
                'signal': signal,
                'confidence': confidence + 0.03 if near_hvn else confidence,
                'reasoning': (
                    f"VWAP ${vwap:.4f} | Dist: {distance_to_vwap:+.2f}% | "
                    f"POC: ${poc_price:.4f} | VA: ${value_area_low:.4f}-${value_area_high:.4f} | "
                    f"HVN: {near_hvn}"
                )
            }

        except Exception as e:
            logger.error(f"Volume profile analysis error: {e}")
            return None

    def orderbook_imbalance(
        self,
        bids: List[Tuple[float, float]],
        asks: List[Tuple[float, float]]
    ) -> Optional[Dict]:
        """
        Orderbook Imbalance Detection
        Analyze bid/ask walls to detect whale accumulation/distribution

        Args:
            bids: List of (price, quantity) tuples
            asks: List of (price, quantity) tuples
        """
        try:
            if not bids or not asks:
                return None

            # Sum total bid and ask volumes
            total_bid_volume = sum(qty for price, qty in bids[:20])  # Top 20 levels
            total_ask_volume = sum(qty for price, qty in asks[:20])

            # Calculate imbalance ratio
            if total_ask_volume == 0:
                imbalance_ratio = 10.0  # Very bullish
            else:
                imbalance_ratio = total_bid_volume / total_ask_volume

            # Find large walls (whale orders)
            avg_bid_size = total_bid_volume / len(bids[:20]) if bids else 0
            avg_ask_size = total_ask_volume / len(asks[:20]) if asks else 0

            bid_walls = [(price, qty) for price, qty in bids if qty > avg_bid_size * 3]
            ask_walls = [(price, qty) for price, qty in asks if qty > avg_ask_size * 3]

            # SIGNAL: Strong imbalance indicates direction
            signal = None
            confidence = 0

            if imbalance_ratio > 1.5:  # More bids than asks
                signal = 'BUY'
                confidence = min(0.75 + (imbalance_ratio - 1.5) * 0.1, 0.90)
            elif imbalance_ratio < 0.67:  # More asks than bids
                signal = 'SELL'
                confidence = min(0.75 + (0.67 - imbalance_ratio) * 0.1, 0.90)

            return {
                'imbalance_ratio': imbalance_ratio,
                'total_bid_volume': total_bid_volume,
                'total_ask_volume': total_ask_volume,
                'bid_walls': len(bid_walls),
                'ask_walls': len(ask_walls),
                'signal': signal,
                'confidence': confidence,
                'reasoning': f"Orderbook Ratio {imbalance_ratio:.2f}:1 | Bid Walls: {len(bid_walls)} | Ask Walls: {len(ask_walls)}"
            }

        except Exception as e:
            logger.error(f"Orderbook analysis error: {e}")
            return None

    def smart_money_concepts(
        self,
        highs: List[float],
        lows: List[float],
        closes: List[float],
        volumes: List[float],
        current_price: float
    ) -> Optional[Dict]:
        """
        Smart Money Concepts (SMC)
        Detect institutional trading patterns:
        - Order Blocks
        - Liquidity Sweeps
        - Fair Value Gaps (FVG)
        """
        try:
            if len(closes) < 20:
                return None

            # 1. ORDER BLOCKS: Large volume candles that cause reversals
            order_blocks = []
            for i in range(5, len(closes) - 1):
                # Check if this candle has 2x average volume
                avg_vol = sum(volumes[max(0, i-10):i]) / min(10, i)
                if volumes[i] > avg_vol * 2:
                    # Check if caused a reversal
                    prev_trend = closes[i] > closes[i-1]
                    next_trend = closes[i+1] > closes[i]
                    if prev_trend != next_trend:
                        order_blocks.append({
                            'index': i,
                            'price': closes[i],
                            'type': 'BULLISH' if next_trend else 'BEARISH'
                        })

            # Find most recent order block
            recent_ob = order_blocks[-1] if order_blocks else None

            # 2. LIQUIDITY SWEEP: Price quickly wicks past recent high/low then reverses
            recent_high = max(highs[-10:])
            recent_low = min(lows[-10:])

            liquidity_sweep = None
            if len(highs) > 2:
                # Bullish sweep: Wick below recent low, close above
                if lows[-1] < recent_low and closes[-1] > recent_low:
                    liquidity_sweep = 'BULLISH_SWEEP'
                # Bearish sweep: Wick above recent high, close below
                elif highs[-1] > recent_high and closes[-1] < recent_high:
                    liquidity_sweep = 'BEARISH_SWEEP'

            # 3. FAIR VALUE GAP (FVG): Large gap between candles (inefficiency)
            fvg_signal = None
            if len(closes) >= 3:
                # Bullish FVG: Gap up that hasn't been filled
                if lows[-1] > highs[-3]:
                    fvg_signal = 'BULLISH_FVG'
                # Bearish FVG: Gap down that hasn't been filled
                elif highs[-1] < lows[-3]:
                    fvg_signal = 'BEARISH_FVG'

            # SIGNAL GENERATION
            signal = None
            confidence = 0

            if liquidity_sweep == 'BULLISH_SWEEP' or fvg_signal == 'BULLISH_FVG':
                signal = 'BUY'
                confidence = 0.87
            elif liquidity_sweep == 'BEARISH_SWEEP' or fvg_signal == 'BEARISH_FVG':
                signal = 'SELL'
                confidence = 0.87

            # Boost confidence if near order block
            if recent_ob and abs(current_price - recent_ob['price']) / current_price * 100 < 1.0:
                if signal == 'BUY' and recent_ob['type'] == 'BULLISH':
                    confidence = min(confidence + 0.05, 0.95)
                elif signal == 'SELL' and recent_ob['type'] == 'BEARISH':
                    confidence = min(confidence + 0.05, 0.95)

            return {
                'order_blocks': len(order_blocks),
                'recent_order_block': recent_ob,
                'liquidity_sweep': liquidity_sweep,
                'fvg_signal': fvg_signal,
                'signal': signal,
                'confidence': confidence,
                'reasoning': f"SMC: {liquidity_sweep or fvg_signal or 'No clear signal'}"
            }

        except Exception as e:
            logger.error(f"SMC analysis error: {e}")
            return None
