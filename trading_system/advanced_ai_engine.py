#!/usr/bin/env python3
"""
Gelişmiş AI Strateji Motoru
Geçmiş verileri analiz edip detaylı stratejiler oluşturur
"""

import sqlite3
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging
import json

try:
    from ai_assistant import LocalAIAssistant
except ImportError:
    LocalAIAssistant = None

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AdvancedAIStrategyEngine:
    """Gelişmiş AI strateji motoru"""
    
    def __init__(self, db_path: str = "data/trading.db"):
        self.db_path = db_path
        self.ai = None
        
        # AI'ı başlat
        if LocalAIAssistant:
            try:
                self.ai = LocalAIAssistant()
                if self.ai.available:
                    logger.info("✅ Gelişmiş AI strateji motoru başlatıldı")
            except Exception as e:
                logger.error(f"AI başlatma hatası: {e}")
    
    def get_coin_full_history(self, symbol: str) -> pd.DataFrame:
        """Bir coin'in tüm geçmişini al"""
        try:
            conn = sqlite3.connect(self.db_path)
            
            query = """
                SELECT timestamp, price, volume, market_cap
                FROM historical_prices
                WHERE symbol = ?
                ORDER BY timestamp ASC
            """
            
            df = pd.read_sql_query(query, conn, params=(symbol,))
            conn.close()
            
            if not df.empty:
                df['timestamp'] = pd.to_datetime(df['timestamp'])
                df.set_index('timestamp', inplace=True)
                logger.info(f"📊 {symbol}: {len(df)} günlük veri yüklendi")
            
            return df
            
        except Exception as e:
            logger.error(f"Veri okuma hatası: {e}")
            return pd.DataFrame()
    
    def calculate_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Teknik indikatörleri hesapla"""
        if df.empty:
            return df
        
        # Moving Averages
        df['MA_7'] = df['price'].rolling(window=7).mean()
        df['MA_30'] = df['price'].rolling(window=30).mean()
        df['MA_90'] = df['price'].rolling(window=90).mean()
        df['MA_200'] = df['price'].rolling(window=200).mean()
        
        # RSI (Relative Strength Index)
        delta = df['price'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['RSI'] = 100 - (100 / (1 + rs))
        
        # Volatility
        df['Volatility'] = df['price'].rolling(window=30).std()
        
        # Price Change %
        df['Price_Change_1D'] = df['price'].pct_change() * 100
        df['Price_Change_7D'] = df['price'].pct_change(periods=7) * 100
        df['Price_Change_30D'] = df['price'].pct_change(periods=30) * 100
        
        # Volume Change
        df['Volume_Change'] = df['volume'].pct_change() * 100
        
        return df
    
    def analyze_coin_with_ai(self, symbol: str, period_days: int = 365) -> Dict:
        """Bir coin'i AI ile kapsamlı analiz et"""
        if not self.ai or not self.ai.available:
            return {'success': False, 'message': 'AI servisi kullanılamıyor'}
        
        # Tüm geçmiş verileri al
        df = self.get_coin_full_history(symbol)
        
        if df.empty:
            return {'success': False, 'message': f'{symbol} için veri bulunamadı'}
        
        # Son N günlük verileri analiz et
        df_recent = df.tail(period_days)
        
        # Teknik indikatörleri hesapla
        df_recent = self.calculate_technical_indicators(df_recent)
        
        # İstatistikleri hazırla
        stats = {
            'symbol': symbol,
            'total_days': len(df),
            'first_date': str(df.index[0].date()),
            'last_date': str(df.index[-1].date()),
            'current_price': float(df['price'].iloc[-1]),
            'all_time_high': float(df['price'].max()),
            'all_time_low': float(df['price'].min()),
            'ath_date': str(df['price'].idxmax().date()),
            'atl_date': str(df['price'].idxmin().date()),
            'price_from_ath': float(((df['price'].iloc[-1] - df['price'].max()) / df['price'].max() * 100)),
            'price_from_atl': float(((df['price'].iloc[-1] - df['price'].min()) / df['price'].min() * 100)),
            'avg_price_all_time': float(df['price'].mean()),
            'current_vs_avg': float(((df['price'].iloc[-1] - df['price'].mean()) / df['price'].mean() * 100)),
            'volatility_30d': float(df_recent['Volatility'].iloc[-1]) if 'Volatility' in df_recent.columns else 0,
            'rsi_current': float(df_recent['RSI'].iloc[-1]) if 'RSI' in df_recent.columns else 50,
            'price_change_1d': float(df_recent['Price_Change_1D'].iloc[-1]) if 'Price_Change_1D' in df_recent.columns else 0,
            'price_change_7d': float(df_recent['Price_Change_7D'].iloc[-1]) if 'Price_Change_7D' in df_recent.columns else 0,
            'price_change_30d': float(df_recent['Price_Change_30D'].iloc[-1]) if 'Price_Change_30D' in df_recent.columns else 0,
            'ma_7': float(df_recent['MA_7'].iloc[-1]) if 'MA_7' in df_recent.columns else 0,
            'ma_30': float(df_recent['MA_30'].iloc[-1]) if 'MA_30' in df_recent.columns else 0,
            'ma_200': float(df_recent['MA_200'].iloc[-1]) if 'MA_200' in df_recent.columns else 0,
        }
        
        # AI'dan detaylı analiz iste
        system_prompt = """Sen profesyonel bir kripto para analistisin.
        Verilen geçmiş verileri ve teknik indikatörleri analiz edip
        detaylı trading stratejisi oluştur. Türkçe yanıt ver."""
        
        prompt = f"""
        {symbol} Coin Analizi:
        
        Geçmiş Veriler:
        - Toplam Veri: {stats['total_days']} gün ({stats['first_date']} - {stats['last_date']})
        - Güncel Fiyat: ${stats['current_price']:,.2f}
        - Tüm Zamanların En Yükseği: ${stats['all_time_high']:,.2f} ({stats['ath_date']})
        - Tüm Zamanların En Düşüğü: ${stats['all_time_low']:,.2f} ({stats['atl_date']})
        - ATH'den Uzaklık: %{stats['price_from_ath']:.1f}
        - ATL'den Uzaklık: %{stats['price_from_atl']:.1f}
        
        Teknik İndikatörler:
        - RSI: {stats['rsi_current']:.1f}
        - 7 Günlük MA: ${stats['ma_7']:,.2f}
        - 30 Günlük MA: ${stats['ma_30']:,.2f}
        - 200 Günlük MA: ${stats['ma_200']:,.2f}
        - 30 Günlük Volatilite: ${stats['volatility_30d']:,.2f}
        
        Fiyat Değişimleri:
        - 1 Gün: %{stats['price_change_1d']:.2f}
        - 7 Gün: %{stats['price_change_7d']:.2f}
        - 30 Gün: %{stats['price_change_30d']:.2f}
        
        Bu verilere göre:
        1. Genel trend analizi (yükseliş/düşüş/yatay)
        2. Teknik indikatör yorumu
        3. AL/SAT/BEKLE önerisi
        4. Risk seviyesi (Düşük/Orta/Yüksek)
        5. Kısa vadeli strateji önerisi
        
        Kısa ve net yanıt ver (maksimum 6-7 cümle).
        """
        
        try:
            analysis = self.ai.generate(prompt, system_prompt, temperature=0.2)
            
            # Öneriyi çıkar (Futures destekli)
            analysis_upper = analysis.upper()
            recommendation = 'BEKLE'
            if 'AL' in analysis_upper or 'BUY' in analysis_upper or 'LONG' in analysis_upper:
                recommendation = 'AL'
            elif 'SAT' in analysis_upper or 'SELL' in analysis_upper or 'SHORT' in analysis_upper:
                recommendation = 'SAT'
            
            # Risk seviyesini çıkar
            risk = 'ORTA'
            if 'DÜŞÜK' in analysis.upper() or 'LOW' in analysis.upper():
                risk = 'DÜŞÜK'
            elif 'YÜKSEK' in analysis.upper() or 'HIGH' in analysis.upper():
                risk = 'YÜKSEK'
            
            return {
                'success': True,
                'symbol': symbol,
                'stats': stats,
                'technical_indicators': {
                    'rsi': stats['rsi_current'],
                    'ma_7': stats['ma_7'],
                    'ma_30': stats['ma_30'],
                    'ma_200': stats['ma_200'],
                    'volatility': stats['volatility_30d']
                },
                'ai_analysis': analysis,
                'recommendation': recommendation,
                'risk_level': risk,
                'confidence': 0.8 if recommendation != 'BEKLE' else 0.5
            }
            
        except Exception as e:
            logger.error(f"AI analiz hatası: {e}")
            return {
                'success': False,
                'message': f'AI analiz hatası: {str(e)}',
                'stats': stats
            }
    
    def compare_multiple_coins(self, symbols: List[str]) -> Dict:
        """Birden fazla coin'i karşılaştır"""
        if not self.ai or not self.ai.available:
            return {'success': False, 'message': 'AI servisi kullanılamıyor'}
        
        results = {}
        for symbol in symbols:
            analysis = self.analyze_coin_with_ai(symbol, period_days=90)
            if analysis.get('success'):
                results[symbol] = analysis
        
        if not results:
            return {'success': False, 'message': 'Hiçbir coin analiz edilemedi'}
        
        # AI'dan karşılaştırma iste
        comparison_data = {
            symbol: {
                'price': data['stats']['current_price'],
                'price_change_30d': data['stats']['price_change_30d'],
                'rsi': data['technical_indicators']['rsi'],
                'recommendation': data['recommendation'],
                'risk': data['risk_level']
            }
            for symbol, data in results.items()
        }
        
        system_prompt = """Sen bir portföy yöneticisisin.
        Verilen coinleri karşılaştırıp en iyi yatırım önerilerini sun.
        Türkçe yanıt ver."""
        
        prompt = f"""
        Coin Karşılaştırması:
        
        {json.dumps(comparison_data, indent=2, ensure_ascii=False)}
        
        Bu coinleri karşılaştır ve:
        1. En iyi yatırım fırsatı hangisi?
        2. En riskli hangisi?
        3. Portföy için önerilen dağılım?
        4. Genel piyasa yorumu?
        
        Kısa ve net yanıt ver (maksimum 5-6 cümle).
        """
        
        try:
            comparison = self.ai.generate(prompt, system_prompt, temperature=0.3)
            
            return {
                'success': True,
                'coins': results,
                'comparison': comparison,
                'best_opportunity': max(results.items(), key=lambda x: x[1].get('confidence', 0))[0] if results else None
            }
            
        except Exception as e:
            logger.error(f"Karşılaştırma hatası: {e}")
            return {
                'success': False,
                'message': f'Hata: {str(e)}',
                'coins': results
            }
    
    def create_trading_strategy(self, symbol: str) -> Dict:
        """Detaylı trading stratejisi oluştur"""
        analysis = self.analyze_coin_with_ai(symbol, period_days=180)
        
        if not analysis.get('success'):
            return analysis
        
        stats = analysis['stats']
        
        # Strateji parametreleri (Futures Uyumlu)
        is_short = analysis['recommendation'] == 'SAT'
        
        strategy = {
            'symbol': symbol,
            'recommendation': analysis['recommendation'],
            'type': 'SHORT' if is_short else 'LONG',
            'risk_level': analysis['risk_level'],
            'entry_price': stats['current_price'],
            'leverage': 10 if analysis['risk_level'] == 'DÜŞÜK' else 20 if analysis['risk_level'] == 'ORTA' else 5,
            'stop_loss': stats['current_price'] * (1.02 if is_short else 0.98),  # %2 SL
            'take_profit': stats['current_price'] * (0.95 if is_short else 1.05), # %5 TP
            'position_size': '10%' if analysis['risk_level'] == 'DÜŞÜK' else '5%' if analysis['risk_level'] == 'ORTA' else '2%',
            'ai_reasoning': analysis['ai_analysis']
        }
        
        return {
            'success': True,
            'strategy': strategy,
            'analysis': analysis
        }


def test_advanced_engine():
    """Gelişmiş motoru test et"""
    print("=" * 70)
    print("🤖 GELİŞMİŞ AI STRATEJİ MOTORU TEST")
    print("=" * 70)
    print()
    
    engine = AdvancedAIStrategyEngine()
    
    # Test için coinler (veritabanında varsa)
    test_coins = ['BTC', 'ETH', 'BNB']
    
    print("📊 1. Tek Coin Analizi (BTC)")
    print("-" * 70)
    result = engine.analyze_coin_with_ai('BTC', period_days=365)
    if result.get('success'):
        print(f"✅ Analiz başarılı!")
        print(f"📈 Öneri: {result['recommendation']}")
        print(f"⚠️  Risk: {result['risk_level']}")
        print(f"💬 AI Analizi:\n{result['ai_analysis'][:300]}...")
    else:
        print(f"⚠️  {result.get('message')}")
    print()
    
    print("📊 2. Çoklu Coin Karşılaştırması")
    print("-" * 70)
    comparison = engine.compare_multiple_coins(test_coins)
    if comparison.get('success'):
        print(f"✅ Karşılaştırma tamamlandı!")
        print(f"🏆 En iyi fırsat: {comparison.get('best_opportunity')}")
        print(f"💬 Karşılaştırma:\n{comparison['comparison'][:300]}...")
    else:
        print(f"⚠️  {comparison.get('message')}")
    print()
    
    print("📊 3. Trading Stratejisi Oluştur")
    print("-" * 70)
    strategy = engine.create_trading_strategy('BTC')
    if strategy.get('success'):
        s = strategy['strategy']
        print(f"✅ Strateji oluşturuldu!")
        print(f"📈 Öneri: {s['recommendation']}")
        print(f"💰 Giriş: ${s['entry_price']:,.2f}")
        print(f"🛑 Stop Loss: ${s['stop_loss']:,.2f}")
        print(f"🎯 Take Profit 1: ${s['take_profit_1']:,.2f}")
        print(f"🎯 Take Profit 2: ${s['take_profit_2']:,.2f}")
        print(f"📊 Pozisyon Büyüklüğü: {s['position_size']}")
    else:
        print(f"⚠️  {strategy.get('message')}")
    
    print()
    print("=" * 70)
    print("✅ Test tamamlandı!")
    print("=" * 70)


if __name__ == "__main__":
    test_advanced_engine()
