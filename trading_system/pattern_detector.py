"""
TradingView Popüler Formasyon Tespit Modülü
Head & Shoulders, Double Top/Bottom, Triangle, Flag, vb.
"""

import numpy as np
from typing import List, Dict, Tuple, Optional
from scipy.signal import find_peaks

class PatternDetector:
    """TradingView tarzı formasyon tespiti"""

    def __init__(self):
        self.min_pattern_length = 10

    def detect_all_patterns(self, closes: List[float], highs: List[float], lows: List[float]) -> Dict:
        """Tüm formasyonları tespit et"""
        patterns = {
            'bullish': [],
            'bearish': [],
            'neutral': [],
            'score': 0,
            'levels': {
                'resistance': max(highs[-50:]) if len(highs) >= 50 else max(highs),
                'support': min(lows[-50:]) if len(lows) >= 50 else min(lows)
            }
        }

        if len(closes) < 20:
            return patterns

        # 1. HEAD & SHOULDERS PATTERN
        hs_result = self.detect_head_shoulders(highs, lows, closes)
        if hs_result['found']:
            if hs_result['type'] == 'head_shoulders':
                patterns['bearish'].append(f"Head & Shoulders (Güçlü Satış Sinyali)")
                patterns['score'] -= 40
            else:  # inverse head & shoulders
                patterns['bullish'].append(f"Inverse Head & Shoulders (Güçlü Alış Sinyali)")
                patterns['score'] += 40

        # 2. DOUBLE TOP / DOUBLE BOTTOM
        double_pattern = self.detect_double_top_bottom(highs, lows, closes)
        if double_pattern['found']:
            if double_pattern['type'] == 'double_top':
                patterns['bearish'].append(f"Double Top (Satış Sinyali)")
                patterns['score'] -= 30
            else:  # double bottom
                patterns['bullish'].append(f"Double Bottom (Alış Sinyali)")
                patterns['score'] += 30

        # 3. TRIANGLE PATTERNS (Ascending, Descending, Symmetrical)
        triangle = self.detect_triangle(highs, lows, closes)
        if triangle['found']:
            if triangle['type'] == 'ascending':
                patterns['bullish'].append(f"Ascending Triangle (Yükseliş)")
                patterns['score'] += 25
            elif triangle['type'] == 'descending':
                patterns['bearish'].append(f"Descending Triangle (Düşüş)")
                patterns['score'] -= 25
            else:  # symmetrical
                patterns['neutral'].append(f"Symmetrical Triangle (Belirsiz)")

        # 4. FLAG & PENNANT
        flag = self.detect_flag_pennant(closes)
        if flag['found']:
            if flag['type'] == 'bull_flag':
                patterns['bullish'].append(f"Bull Flag (Devam Yükselişi)")
                patterns['score'] += 20
            elif flag['type'] == 'bear_flag':
                patterns['bearish'].append(f"Bear Flag (Devam Düşüşü)")
                patterns['score'] -= 20

        # 5. SUPPORT & RESISTANCE BREAK
        sr_break = self.detect_support_resistance_break(closes, highs, lows)
        if sr_break['found']:
            if sr_break['type'] == 'resistance_break':
                patterns['bullish'].append(f"Resistance Kırıldı (Breakout)")
                patterns['score'] += 35
            elif sr_break['type'] == 'support_break':
                patterns['bearish'].append(f"Support Kırıldı (Breakdown)")
                patterns['score'] -= 35

        # 6. CANDLESTICK PATTERNS
        candle_patterns = self.detect_candlestick_patterns(closes, highs, lows)
        for cp in candle_patterns:
            if cp['type'] == 'bullish':
                patterns['bullish'].append(cp['name'])
                patterns['score'] += cp['score']
            else:
                patterns['bearish'].append(cp['name'])
                patterns['score'] -= cp['score']

        # 7. VOLUME DIVERGENCE (basit hacim analizi - fiyat verilerinden)
        volume_div = self.detect_volume_divergence(closes)
        if volume_div['found']:
            if volume_div['type'] == 'bullish':
                patterns['bullish'].append("Volume Divergence (Bullish)")
                patterns['score'] += 15
            else:
                patterns['bearish'].append("Volume Divergence (Bearish)")
                patterns['score'] -= 15

        return patterns

    def detect_head_shoulders(self, highs: List[float], lows: List[float], closes: List[float]) -> Dict:
        """Head & Shoulders ve Inverse Head & Shoulders tespiti"""
        if len(highs) < 30:
            return {'found': False}

        # Peaks (tepeler) ve Valleys (dipler) bul
        peaks, _ = find_peaks(highs[-30:], distance=5)
        valleys, _ = find_peaks([-x for x in lows[-30:]], distance=5)

        # HEAD & SHOULDERS: 3 tepe (sol omuz, baş, sağ omuz)
        if len(peaks) >= 3:
            # Son 3 tepeyi al
            last_peaks = peaks[-3:]
            peak_values = [highs[-30:][i] for i in last_peaks]

            # Orta tepe en yüksek olmalı (baş)
            if peak_values[1] > peak_values[0] and peak_values[1] > peak_values[2]:
                # Sol ve sağ omuz birbirine yakın olmalı
                shoulder_diff = abs(peak_values[0] - peak_values[2]) / peak_values[1]
                if shoulder_diff < 0.05:  # %5 tolerans
                    return {'found': True, 'type': 'head_shoulders', 'strength': 0.8}

        # INVERSE HEAD & SHOULDERS: 3 dip (sol omuz, baş, sağ omuz)
        if len(valleys) >= 3:
            last_valleys = valleys[-3:]
            valley_values = [lows[-30:][i] for i in last_valleys]

            # Orta dip en düşük olmalı (baş)
            if valley_values[1] < valley_values[0] and valley_values[1] < valley_values[2]:
                shoulder_diff = abs(valley_values[0] - valley_values[2]) / valley_values[1]
                if shoulder_diff < 0.05:
                    return {'found': True, 'type': 'inverse_head_shoulders', 'strength': 0.8}

        return {'found': False}

    def detect_double_top_bottom(self, highs: List[float], lows: List[float], closes: List[float]) -> Dict:
        """Double Top ve Double Bottom tespiti"""
        if len(highs) < 20:
            return {'found': False}

        # Peaks bul
        peaks, _ = find_peaks(highs[-20:], distance=5)
        valleys, _ = find_peaks([-x for x in lows[-20:]], distance=5)

        # DOUBLE TOP: 2 tepe birbirine yakın
        if len(peaks) >= 2:
            last_two_peaks = peaks[-2:]
            peak_values = [highs[-20:][i] for i in last_two_peaks]

            # İki tepe birbirine çok yakın olmalı
            diff = abs(peak_values[0] - peak_values[1]) / max(peak_values)
            if diff < 0.03:  # %3 tolerans
                return {'found': True, 'type': 'double_top', 'strength': 0.7}

        # DOUBLE BOTTOM: 2 dip birbirine yakın
        if len(valleys) >= 2:
            last_two_valleys = valleys[-2:]
            valley_values = [lows[-20:][i] for i in last_two_valleys]

            diff = abs(valley_values[0] - valley_values[1]) / max(valley_values)
            if diff < 0.03:
                return {'found': True, 'type': 'double_bottom', 'strength': 0.7}

        return {'found': False}

    def detect_triangle(self, highs: List[float], lows: List[float], closes: List[float]) -> Dict:
        """Triangle Patterns (Ascending, Descending, Symmetrical)"""
        if len(closes) < 20:
            return {'found': False}

        recent_highs = highs[-20:]
        recent_lows = lows[-20:]

        # Yüksek ve düşük seviyelerin trendini hesapla
        high_trend = np.polyfit(range(len(recent_highs)), recent_highs, 1)[0]
        low_trend = np.polyfit(range(len(recent_lows)), recent_lows, 1)[0]

        # ASCENDING TRIANGLE: Yüksekler yatay, düşükler yükseliyor
        if abs(high_trend) < 0.5 and low_trend > 1:
            return {'found': True, 'type': 'ascending', 'strength': 0.6}

        # DESCENDING TRIANGLE: Yüksekler düşüyor, düşükler yatay
        if high_trend < -1 and abs(low_trend) < 0.5:
            return {'found': True, 'type': 'descending', 'strength': 0.6}

        # SYMMETRICAL TRIANGLE: Her ikisi de daralan
        if high_trend < -0.5 and low_trend > 0.5:
            return {'found': True, 'type': 'symmetrical', 'strength': 0.5}

        return {'found': False}

    def detect_flag_pennant(self, closes: List[float]) -> Dict:
        """Flag ve Pennant formasyonları"""
        if len(closes) < 30:
            return {'found': False}

        # Son 30 mumu ikiye böl: Trend + Konsolidasyon
        trend_phase = closes[-30:-15]
        consolidation_phase = closes[-15:]

        trend_change = (trend_phase[-1] - trend_phase[0]) / trend_phase[0] * 100
        consol_volatility = np.std(consolidation_phase) / np.mean(consolidation_phase) * 100

        # BULL FLAG: Güçlü yükseliş + dar konsolidasyon
        if trend_change > 5 and consol_volatility < 2:
            return {'found': True, 'type': 'bull_flag', 'strength': 0.65}

        # BEAR FLAG: Güçlü düşüş + dar konsolidasyon
        if trend_change < -5 and consol_volatility < 2:
            return {'found': True, 'type': 'bear_flag', 'strength': 0.65}

        return {'found': False}

    def detect_support_resistance_break(self, closes: List[float], highs: List[float], lows: List[float]) -> Dict:
        """Support ve Resistance kırılması"""
        if len(closes) < 50:
            return {'found': False}

        recent_closes = closes[-50:]
        current_price = closes[-1]

        # Son 50 mumun en yüksek ve en düşüğü (key levels)
        resistance_level = max(highs[-50:-5])  # Son 5 hariç
        support_level = min(lows[-50:-5])

        # RESISTANCE BREAK (Breakout)
        if current_price > resistance_level * 1.01:  # %1 üzerinde
            return {'found': True, 'type': 'resistance_break', 'level': resistance_level}

        # SUPPORT BREAK (Breakdown)
        if current_price < support_level * 0.99:  # %1 altında
            return {'found': True, 'type': 'support_break', 'level': support_level}

        return {'found': False}

    def detect_candlestick_patterns(self, closes: List[float], highs: List[float], lows: List[float]) -> List[Dict]:
        """Klasik mum formasyonları"""
        patterns = []

        if len(closes) < 3:
            return patterns

        # Son 3 mum
        c1, c2, c3 = closes[-3], closes[-2], closes[-1]
        h1, h2, h3 = highs[-3], highs[-2], highs[-1]
        l1, l2, l3 = lows[-3], lows[-2], lows[-1]

        # BULLISH ENGULFING
        if c2 < closes[-4] and c3 > c2 and (c3 - l3) > (c2 - l2) * 1.5:
            patterns.append({'type': 'bullish', 'name': 'Bullish Engulfing', 'score': 15})

        # BEARISH ENGULFING
        if c2 > closes[-4] and c3 < c2 and (h3 - c3) > (h2 - c2) * 1.5:
            patterns.append({'type': 'bearish', 'name': 'Bearish Engulfing', 'score': 15})

        # HAMMER (Bullish)
        body = abs(c3 - closes[-4])
        lower_shadow = c3 - l3 if c3 > closes[-4] else closes[-4] - l3
        if lower_shadow > body * 2 and (h3 - max(c3, closes[-4])) < body * 0.5:
            patterns.append({'type': 'bullish', 'name': 'Hammer (Bullish)', 'score': 12})

        # SHOOTING STAR (Bearish)
        upper_shadow = h3 - c3 if c3 < closes[-4] else h3 - closes[-4]
        if upper_shadow > body * 2 and (min(c3, closes[-4]) - l3) < body * 0.5:
            patterns.append({'type': 'bearish', 'name': 'Shooting Star (Bearish)', 'score': 12})

        # MORNING STAR (3 mum - Bullish)
        if closes[-4] > c1 and c2 < c1 and c3 > c1:
            if c3 > (closes[-4] + c1) / 2:  # Üçüncü mum ortaya kadar yükseldi
                patterns.append({'type': 'bullish', 'name': 'Morning Star (Güçlü Alış)', 'score': 20})

        # EVENING STAR (3 mum - Bearish)
        if closes[-4] < c1 and c2 > c1 and c3 < c1:
            if c3 < (closes[-4] + c1) / 2:
                patterns.append({'type': 'bearish', 'name': 'Evening Star (Güçlü Satış)', 'score': 20})

        return patterns

    def detect_volume_divergence(self, closes: List[float]) -> Dict:
        """Hacim/Fiyat uyumsuzluğu (basit momentum analizi)"""
        if len(closes) < 20:
            return {'found': False}

        # Fiyat yüksek yapıyor ama momentum zayıflıyor mu?
        recent_momentum = []
        for i in range(-10, 0):
            change = (closes[i] - closes[i-1]) / closes[i-1] * 100
            recent_momentum.append(change)

        avg_momentum = np.mean(recent_momentum)
        current_momentum = recent_momentum[-1]

        # Fiyat yükseliyor ama momentum azalıyor (Bearish Divergence)
        if closes[-1] > closes[-10] and current_momentum < avg_momentum * 0.5:
            return {'found': True, 'type': 'bearish'}

        # Fiyat düşüyor ama momentum artıyor (Bullish Divergence)
        if closes[-1] < closes[-10] and current_momentum > avg_momentum * 0.5:
            return {'found': True, 'type': 'bullish'}

        return {'found': False}

    def format_patterns_for_ai(self, patterns: Dict) -> str:
        """AI için formasyon özetini formatla"""
        lines = []
        lines.append(f"📊 FORMASYON ANALİZİ (Skor: {patterns['score']:+d}/100)")

        if patterns['bullish']:
            lines.append(f"\n🟢 YUKARIŞ FORMASYONLARI ({len(patterns['bullish'])}):")
            for p in patterns['bullish']:
                lines.append(f"  ✓ {p}")

        if patterns['bearish']:
            lines.append(f"\n🔴 DÜŞÜŞ FORMASYONLARI ({len(patterns['bearish'])}):")
            for p in patterns['bearish']:
                lines.append(f"  ✓ {p}")

        if patterns['neutral']:
            lines.append(f"\n⚪ NÖTr FORMASYONLAR ({len(patterns['neutral'])}):")
            for p in patterns['neutral']:
                lines.append(f"  ✓ {p}")

        if not patterns['bullish'] and not patterns['bearish'] and not patterns['neutral']:
            lines.append("\n⚪ Güçlü formasyon tespit edilemedi")

        return "\n".join(lines)
