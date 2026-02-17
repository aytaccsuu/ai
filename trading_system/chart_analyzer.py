"""
CHART ANALYZER & VISUALIZER
- Candlestick grafik oluşturma
- AI destekli destek/direnç tespit
- Dashboard entegrasyonu
"""

import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple
import logging
from datetime import datetime
import os
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ChartAnalyzer")


class ChartAnalyzer:
    """
    Candlestick grafikleri oluşturur ve destek/direnç analizi yapar
    """

    def __init__(self, output_dir='static/charts'):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        logger.info(f"✅ Chart Analyzer initialized: {output_dir}")

    def detect_support_resistance(self, ohlcv_data: List[Dict]) -> Dict:
        """
        AI-powered destek/direnç seviyelerini tespit eder

        Algoritma:
        1. Local min/max bulma (swing points)
        2. Clustering - yakın seviyeleri grupla
        3. Strength calculation - kaç kez test edildi
        """
        if len(ohlcv_data) < 20:
            return {'support': [], 'resistance': [], 'strength': {}}

        highs = [c['high'] for c in ohlcv_data]
        lows = [c['low'] for c in ohlcv_data]
        closes = [c['close'] for c in ohlcv_data]

        # 1. Local minima/maxima bulma (swing points)
        window = 5
        support_levels = []
        resistance_levels = []

        for i in range(window, len(lows) - window):
            # Support: Local minimum
            if lows[i] == min(lows[i-window:i+window+1]):
                support_levels.append(lows[i])

            # Resistance: Local maximum
            if highs[i] == max(highs[i-window:i+window+1]):
                resistance_levels.append(highs[i])

        # 2. Clustering - yakın seviyeleri birleştir
        support_levels = self._cluster_levels(support_levels)
        resistance_levels = self._cluster_levels(resistance_levels)

        # 3. Strength calculation - kaç kez test edildi?
        current_price = closes[-1]
        support_strength = {}
        resistance_strength = {}

        for level in support_levels:
            touches = sum(1 for low in lows if abs(low - level) / level < 0.002)  # %0.2 tolerance
            support_strength[level] = touches

        for level in resistance_levels:
            touches = sum(1 for high in highs if abs(high - level) / level < 0.002)
            resistance_strength[level] = touches

        # En güçlü seviyeleri seç (en az 2 kez test edilmiş)
        strong_support = [level for level, strength in support_strength.items()
                         if strength >= 2 and level < current_price]
        strong_resistance = [level for level, strength in resistance_strength.items()
                            if strength >= 2 and level > current_price]

        # En yakın 3 seviyeyi al
        strong_support = sorted(strong_support, reverse=True)[:3]
        strong_resistance = sorted(strong_resistance)[:3]

        result = {
            'support': strong_support,
            'resistance': strong_resistance,
            'current_price': current_price,
            'support_strength': {s: support_strength.get(s, 0) for s in strong_support},
            'resistance_strength': {r: resistance_strength.get(r, 0) for r in strong_resistance}
        }

        logger.debug(f"Destek/Direnç: S={len(strong_support)}, R={len(strong_resistance)}")
        return result

    def _cluster_levels(self, levels: List[float], threshold=0.01) -> List[float]:
        """Yakın seviyeleri birleştir (clustering)"""
        if not levels:
            return []

        levels = sorted(levels)
        clustered = []
        current_cluster = [levels[0]]

        for level in levels[1:]:
            if abs(level - current_cluster[-1]) / current_cluster[-1] < threshold:
                current_cluster.append(level)
            else:
                clustered.append(np.mean(current_cluster))
                current_cluster = [level]

        clustered.append(np.mean(current_cluster))
        return clustered

    def create_candlestick_chart(self, symbol: str, ohlcv_data: List[Dict],
                                 indicators: Dict = None, sr_levels: Dict = None) -> str:
        """
        Binance-style professional candlestick chart

        Returns: chart dosya yolu
        """
        if len(ohlcv_data) < 10:
            logger.warning(f"Yetersiz veri: {symbol}")
            return None

        # DataFrame'e çevir
        df = pd.DataFrame(ohlcv_data)
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        
        # Calculate moving averages for better visualization
        if len(df) >= 20:
            df['MA7'] = df['close'].rolling(window=7).mean()
            df['MA25'] = df['close'].rolling(window=25).mean()
            df['MA99'] = df['close'].rolling(window=99).mean() if len(df) >= 99 else None

        # Plotly figure oluştur (2 subplot: candlestick + volume)
        fig = make_subplots(
            rows=2, cols=1,
            shared_xaxes=True,
            vertical_spacing=0.02,
            row_heights=[0.75, 0.25],
            subplot_titles=('', '')  # Başlıkları kaldır, daha temiz görünüm
        )

        # 1. Candlestick Chart - Binance tarzı
        fig.add_trace(
            go.Candlestick(
                x=df['timestamp'],
                open=df['open'],
                high=df['high'],
                low=df['low'],
                close=df['close'],
                name='',  # Legend'da gösterme
                increasing=dict(
                    line=dict(color='#0ECB81', width=1),
                    fillcolor='#0ECB81'
                ),
                decreasing=dict(
                    line=dict(color='#F6465D', width=1),
                    fillcolor='#F6465D'
                ),
                whiskerwidth=0,
                showlegend=False
            ),
            row=1, col=1
        )

        # 2. Moving Averages - Binance tarzı renkler
        if len(df) >= 7:
            fig.add_trace(
                go.Scatter(
                    x=df['timestamp'],
                    y=df['MA7'],
                    mode='lines',
                    name='MA(7)',
                    line=dict(color='#F0B90B', width=1.5),  # Binance sarısı
                    hovertemplate='MA7: %{y:.2f}<extra></extra>'
                ),
                row=1, col=1
            )
        
        if len(df) >= 25:
            fig.add_trace(
                go.Scatter(
                    x=df['timestamp'],
                    y=df['MA25'],
                    mode='lines',
                    name='MA(25)',
                    line=dict(color='#E056FD', width=1.5),  # Mor
                    hovertemplate='MA25: %{y:.2f}<extra></extra>'
                ),
                row=1, col=1
            )
        
        if len(df) >= 99 and df['MA99'] is not None:
            fig.add_trace(
                go.Scatter(
                    x=df['timestamp'],
                    y=df['MA99'],
                    mode='lines',
                    name='MA(99)',
                    line=dict(color='#2EABD2', width=1.5),  # Mavi
                    hovertemplate='MA99: %{y:.2f}<extra></extra>'
                ),
                row=1, col=1
            )

        # 3. Support/Resistance Levels - Daha ince ve şeffaf
        if sr_levels:
            # Support levels
            for i, support in enumerate(sr_levels.get('support', [])):
                strength = sr_levels.get('support_strength', {}).get(support, 0)
                fig.add_trace(
                    go.Scatter(
                        x=[df['timestamp'].iloc[0], df['timestamp'].iloc[-1]],
                        y=[support, support],
                        mode='lines',
                        name=f'S: ${support:,.2f}',
                        line=dict(color='rgba(14,203,129,0.3)', width=1, dash='dot'),
                        showlegend=False,
                        hovertemplate=f'Support: ${support:,.2f}<extra></extra>'
                    ),
                    row=1, col=1
                )

            # Resistance levels
            for i, resistance in enumerate(sr_levels.get('resistance', [])):
                strength = sr_levels.get('resistance_strength', {}).get(resistance, 0)
                fig.add_trace(
                    go.Scatter(
                        x=[df['timestamp'].iloc[0], df['timestamp'].iloc[-1]],
                        y=[resistance, resistance],
                        mode='lines',
                        name=f'R: ${resistance:,.2f}',
                        line=dict(color='rgba(246,70,93,0.3)', width=1, dash='dot'),
                        showlegend=False,
                        hovertemplate=f'Resistance: ${resistance:,.2f}<extra></extra>'
                    ),
                    row=1, col=1
                )

        # 4. Volume Chart - Binance tarzı
        colors = ['rgba(14,203,129,0.5)' if df['close'].iloc[i] >= df['open'].iloc[i] 
                  else 'rgba(246,70,93,0.5)' for i in range(len(df))]

        fig.add_trace(
            go.Bar(
                x=df['timestamp'],
                y=df['volume'],
                name='Volume',
                marker=dict(
                    color=colors,
                    line=dict(width=0)
                ),
                showlegend=False,
                hovertemplate='Volume: %{y:,.0f}<extra></extra>'
            ),
            row=2, col=1
        )

        # Current price info
        current_price = df['close'].iloc[-1]
        price_change = df['close'].iloc[-1] - df['open'].iloc[0]
        price_change_pct = (price_change / df['open'].iloc[0]) * 100
        
        # Layout styling - Binance tarzı
        fig.update_layout(
            title=dict(
                text=f'<b>{symbol}</b>  <span style="color: {"#0ECB81" if price_change >= 0 else "#F6465D"};">${current_price:,.2f} ({price_change_pct:+.2f}%)</span>',
                font=dict(size=20, color='#EAECEF'),
                x=0.02,
                y=0.98,
                xanchor='left',
                yanchor='top'
            ),
            xaxis_rangeslider_visible=False,
            height=800,
            margin=dict(l=10, r=10, t=60, b=10),
            showlegend=True,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1,
                bgcolor='rgba(0,0,0,0)',
                font=dict(size=11, color='#848E9C')
            ),
            plot_bgcolor='#0B0E11',
            paper_bgcolor='#0B0E11',
            font=dict(color='#EAECEF', family='Arial, sans-serif'),
            hovermode='x unified',
            hoverlabel=dict(
                bgcolor='#1E2329',
                font_size=12,
                font_family='Arial, sans-serif',
                font_color='#EAECEF'
            )
        )

        # X-axis styling
        fig.update_xaxes(
            showgrid=True,
            gridcolor='rgba(132,142,156,0.1)',
            showline=True,
            linecolor='rgba(132,142,156,0.2)',
            tickfont=dict(size=10, color='#848E9C'),
            row=2, col=1
        )
        
        # Y-axis styling - Fiyat
        fig.update_yaxes(
            showgrid=True,
            gridcolor='rgba(132,142,156,0.1)',
            showline=False,
            tickfont=dict(size=10, color='#848E9C'),
            side='right',
            tickformat=',.2f',
            row=1, col=1
        )
        
        # Y-axis styling - Volume
        fig.update_yaxes(
            showgrid=False,
            showline=False,
            tickfont=dict(size=10, color='#848E9C'),
            side='right',
            row=2, col=1
        )

        # Dosyaya kaydet
        filename = f"{symbol.replace('/', '_')}.html"
        filepath = os.path.join(self.output_dir, filename)
        
        # Config for better interactivity
        config = {
            'displayModeBar': True,
            'displaylogo': False,
            'modeBarButtonsToRemove': ['lasso2d', 'select2d'],
            'toImageButtonOptions': {
                'format': 'png',
                'filename': f'{symbol}_chart',
                'height': 800,
                'width': 1400,
                'scale': 2
            }
        }
        
        fig.write_html(filepath, config=config)

        logger.info(f"📊 Binance-style chart created: {filepath}")
        return filepath

    def analyze_chart_with_ai(self, symbol: str, ohlcv_data: List[Dict],
                             indicators: Dict) -> Dict:
        """
        Grafiği analiz et ve destek/direnç + trading önerileri sun
        """
        # Destek/Direnç tespit
        sr_levels = self.detect_support_resistance(ohlcv_data)

        # Grafik oluştur
        chart_path = self.create_candlestick_chart(
            symbol=symbol,
            ohlcv_data=ohlcv_data,
            indicators=indicators,
            sr_levels=sr_levels
        )

        # AI Analysis
        current_price = sr_levels['current_price']
        support = sr_levels['support']
        resistance = sr_levels['resistance']

        analysis = {
            'symbol': symbol,
            'current_price': current_price,
            'support_levels': support,
            'resistance_levels': resistance,
            'chart_path': chart_path,
            'signals': []
        }

        # Trading Signals
        if support and resistance:
            nearest_support = support[0] if support else None
            nearest_resistance = resistance[0] if resistance else None

            if nearest_support:
                distance_to_support = ((current_price - nearest_support) / current_price) * 100
                if distance_to_support < 2:  # %2'den yakın
                    analysis['signals'].append({
                        'type': 'BUY_OPPORTUNITY',
                        'reason': f'Price near strong support (${nearest_support:,.2f})',
                        'confidence': 0.75
                    })

            if nearest_resistance:
                distance_to_resistance = ((nearest_resistance - current_price) / current_price) * 100
                if distance_to_resistance < 2:  # %2'den yakın
                    analysis['signals'].append({
                        'type': 'SELL_OPPORTUNITY',
                        'reason': f'Price near strong resistance (${nearest_resistance:,.2f})',
                        'confidence': 0.75
                    })

            # Support'tan bounce, resistance'a gidiş
            if nearest_support and nearest_resistance:
                mid_point = (nearest_support + nearest_resistance) / 2
                if current_price < mid_point * 1.1:  # Alt bölgede
                    potential_gain = ((nearest_resistance - current_price) / current_price) * 100
                    if potential_gain > 3:
                        analysis['signals'].append({
                            'type': 'LONG_OPPORTUNITY',
                            'reason': f'Near support, potential to resistance (+{potential_gain:.1f}%)',
                            'confidence': 0.70
                        })

        logger.info(f"📈 Chart Analysis: {symbol} - {len(analysis['signals'])} signals detected")
        return analysis


if __name__ == "__main__":
    # Test
    analyzer = ChartAnalyzer()

    # Fake OHLCV data
    import random
    base_price = 70000
    ohlcv = []

    for i in range(100):
        price = base_price + random.uniform(-1000, 1000) + (i * 10)  # Trend yukarı
        ohlcv.append({
            'timestamp': (datetime.now().timestamp() - (100-i) * 3600) * 1000,
            'open': price,
            'high': price + random.uniform(0, 500),
            'low': price - random.uniform(0, 500),
            'close': price + random.uniform(-200, 200),
            'volume': random.uniform(100, 1000)
        })

    # Analiz
    result = analyzer.analyze_chart_with_ai(
        symbol='BTC/USDT',
        ohlcv_data=ohlcv,
        indicators={'rsi': 45, 'sma_20': 70500, 'sma_50': 69000}
    )

    print(f"\n📊 Analysis Results:")
    print(f"Symbol: {result['symbol']}")
    print(f"Current Price: ${result['current_price']:,.2f}")
    print(f"Support Levels: {[f'${s:,.2f}' for s in result['support_levels']]}")
    print(f"Resistance Levels: {[f'${r:,.2f}' for r in result['resistance_levels']]}")
    print(f"Chart: {result['chart_path']}")
    print(f"\n🎯 Trading Signals:")
    for signal in result['signals']:
        print(f"  - {signal['type']}: {signal['reason']} (Confidence: {signal['confidence']:.0%})")
