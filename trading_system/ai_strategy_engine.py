#!/usr/bin/env python3
"""
AI Destekli Strateji Motoru
Geçmiş verileri analiz edip AI ile strateji oluşturur
"""

import sqlite3
import json
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging

try:
    from ai_assistant import LocalAIAssistant
except ImportError:
    LocalAIAssistant = None

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AIStrategyEngine:
    """AI destekli strateji motoru"""
    
    def __init__(self, db_path: str = "data/trading.db"):
        """
        Args:
            db_path: Veritabanı yolu
        """
        self.db_path = db_path
        self.ai = None
        
        # AI'ı başlat
        if LocalAIAssistant:
            try:
                self.ai = LocalAIAssistant()
                if self.ai.available:
                    logger.info("✅ AI strateji motoru başlatıldı")
                else:
                    logger.warning("⚠️ AI servisi kullanılamıyor")
            except Exception as e:
                logger.error(f"❌ AI başlatma hatası: {e}")
    
    def get_historical_data(self, coin: str = "BTCUSDT", days: int = 30) -> pd.DataFrame:
        """
        Geçmiş verileri al
        
        Args:
            coin: Coin adı
            days: Kaç günlük veri
        
        Returns:
            DataFrame
        """
        try:
            conn = sqlite3.connect(self.db_path)
            
            # Son N günlük verileri al - signals tablosundan
            cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()
            
            query = """
                SELECT timestamp, price, confidence
                FROM signals 
                WHERE symbol LIKE ?
                AND timestamp > ?
                ORDER BY timestamp ASC
            """
            
            df = pd.read_sql_query(query, conn, params=(f'%{coin}%', cutoff_date))
            conn.close()
            
            if not df.empty:
                df['timestamp'] = pd.to_datetime(df['timestamp'])
                logger.info(f"📊 {len(df)} adet veri yüklendi ({coin})")
            
            return df
            
        except Exception as e:
            logger.error(f"Veri okuma hatası: {e}")
            return pd.DataFrame()
    
    def get_trading_history(self, limit: int = 100) -> List[Dict]:
        """
        Geçmiş işlemleri al
        
        Args:
            limit: Maksimum işlem sayısı
        
        Returns:
            İşlem listesi
        """
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT * FROM trades 
                ORDER BY created_at DESC 
                LIMIT ?
            """, (limit,))
            
            trades = [dict(row) for row in cursor.fetchall()]
            conn.close()
            
            logger.info(f"📝 {len(trades)} adet işlem yüklendi")
            return trades
            
        except Exception as e:
            logger.error(f"İşlem geçmişi okuma hatası: {e}")
            return []
    
    def get_strategy_performance(self) -> Dict:
        """
        Strateji performanslarını al
        
        Returns:
            Performans metrikleri
        """
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Coin bazında performans (strateji yerine)
            cursor.execute("""
                SELECT 
                    symbol,
                    COUNT(*) as total_trades,
                    SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) as winning_trades,
                    AVG(pnl) as avg_pnl,
                    SUM(pnl) as total_pnl
                FROM trades
                WHERE symbol IS NOT NULL
                GROUP BY symbol
            """)
            
            strategies = {}
            for row in cursor.fetchall():
                strategy_name = row['symbol'] or 'unknown'
                strategies[strategy_name] = {
                    'total_trades': row['total_trades'],
                    'winning_trades': row['winning_trades'],
                    'win_rate': (row['winning_trades'] / row['total_trades'] * 100) if row['total_trades'] > 0 else 0,
                    'avg_pnl': row['avg_pnl'] or 0,
                    'total_pnl': row['total_pnl'] or 0
                }
            
            conn.close()
            
            logger.info(f"📈 {len(strategies)} coin analiz edildi")
            return strategies
            
        except Exception as e:
            logger.error(f"Performans analizi hatası: {e}")
            return {}
    
    def analyze_market_with_ai(self, coin: str = "BTCUSDT", days: int = 7) -> Dict:
        """
        Piyasa verilerini AI ile analiz et
        
        Args:
            coin: Coin adı
            days: Analiz süresi
        
        Returns:
            AI analizi
        """
        if not self.ai or not self.ai.available:
            return {
                'success': False,
                'message': 'AI servisi kullanılamıyor',
                'analysis': None,
                'recommendation': 'BEKLE'
            }
        
        # Geçmiş verileri al
        df = self.get_historical_data(coin, days)
        
        if df.empty:
            return {
                'success': False,
                'message': 'Veri bulunamadı',
                'analysis': None,
                'recommendation': 'BEKLE'
            }
        
        # İstatistikleri hesapla
        stats = {
            'coin': coin,
            'period_days': days,
            'current_price': float(df['price'].iloc[-1]) if not df.empty else 0,
            'avg_price': float(df['price'].mean()),
            'min_price': float(df['price'].min()),
            'max_price': float(df['price'].max()),
            'price_change': float(((df['price'].iloc[-1] - df['price'].iloc[0]) / df['price'].iloc[0] * 100)) if len(df) > 1 else 0,
            'volatility': float(df['price'].std()),
            'avg_confidence': float(df['confidence'].mean()) if 'confidence' in df.columns else 0
        }
        
        # AI'dan analiz iste
        try:
            analysis = self.ai.analyze_market_data(stats)
            
            # Öneriyi çıkar
            recommendation = 'BEKLE'
            if 'AL' in analysis.upper() or 'BUY' in analysis.upper():
                recommendation = 'AL'
            elif 'SAT' in analysis.upper() or 'SELL' in analysis.upper():
                recommendation = 'SAT'
            
            return {
                'success': True,
                'message': 'Analiz tamamlandı',
                'stats': stats,
                'analysis': analysis,
                'recommendation': recommendation
            }
            
        except Exception as e:
            logger.error(f"AI analiz hatası: {e}")
            return {
                'success': False,
                'message': f'AI analiz hatası: {str(e)}',
                'stats': stats,
                'analysis': None,
                'recommendation': 'BEKLE'
            }
    
    def create_strategy_with_ai(self) -> Dict:
        """
        Geçmiş performansa göre AI ile yeni strateji oluştur
        
        Returns:
            Strateji önerileri
        """
        if not self.ai or not self.ai.available:
            return {
                'success': False,
                'message': 'AI servisi kullanılamıyor'
            }
        
        # Performans verilerini al
        performance = self.get_strategy_performance()
        
        if not performance:
            return {
                'success': False,
                'message': 'Performans verisi bulunamadı'
            }
        
        # AI'dan strateji önerisi iste
        system_prompt = """Sen bir profesyonel trading stratejisti sin.
        Verilen performans verilerine göre yeni strateji önerileri oluştur.
        Türkçe yanıt ver, kısa ve net ol."""
        
        prompt = f"""
        Aşağıdaki trading stratejilerinin performans verileri:
        
        {json.dumps(performance, indent=2, ensure_ascii=False)}
        
        Bu verilere göre:
        1. Hangi stratejiler iyi performans gösteriyor?
        2. Hangi stratejiler iyileştirilmeli?
        3. Yeni strateji önerilerin neler?
        4. Risk yönetimi için öneriler?
        
        Kısa ve net yanıt ver (maksimum 5-6 cümle).
        """
        
        try:
            strategy_advice = self.ai.generate(prompt, system_prompt, temperature=0.3)
            
            return {
                'success': True,
                'performance': performance,
                'ai_advice': strategy_advice,
                'best_strategy': max(performance.items(), key=lambda x: x[1]['win_rate'])[0] if performance else None
            }
            
        except Exception as e:
            logger.error(f"Strateji oluşturma hatası: {e}")
            return {
                'success': False,
                'message': f'Hata: {str(e)}'
            }
    
    def get_trading_signals_with_ai(self, coin: str = "BTCUSDT") -> Dict:
        """
        AI destekli trading sinyalleri oluştur
        
        Args:
            coin: Coin adı
        
        Returns:
            Sinyal ve analiz
        """
        # Piyasa analizi
        market_analysis = self.analyze_market_with_ai(coin, days=7)
        
        # Strateji performansı
        strategy_perf = self.get_strategy_performance()
        
        # En iyi stratejiyi bul
        best_strategy = None
        if strategy_perf:
            best_strategy = max(strategy_perf.items(), key=lambda x: x[1]['win_rate'])
        
        return {
            'coin': coin,
            'timestamp': datetime.now().isoformat(),
            'market_analysis': market_analysis,
            'best_strategy': {
                'name': best_strategy[0] if best_strategy else 'unknown',
                'win_rate': best_strategy[1]['win_rate'] if best_strategy else 0
            },
            'signal': market_analysis.get('recommendation', 'BEKLE'),
            'confidence': 0.75 if market_analysis.get('success') else 0.0
        }


def test_ai_strategy_engine():
    """AI strateji motorunu test et"""
    print("=" * 60)
    print("🤖 AI STRATEJİ MOTORU TEST")
    print("=" * 60)
    print()
    
    engine = AIStrategyEngine()
    
    # 1. Geçmiş verileri oku
    print("📊 1. Geçmiş Veriler Yükleniyor...")
    df = engine.get_historical_data("BTCUSDT", days=7)
    if not df.empty:
        print(f"   ✅ {len(df)} adet veri yüklendi")
        print(f"   📈 Fiyat aralığı: ${df['price'].min():.2f} - ${df['price'].max():.2f}")
    else:
        print("   ⚠️ Veri bulunamadı")
    print()
    
    # 2. İşlem geçmişi
    print("📝 2. İşlem Geçmişi...")
    trades = engine.get_trading_history(limit=10)
    print(f"   ✅ {len(trades)} adet işlem yüklendi")
    print()
    
    # 3. Strateji performansı
    print("📈 3. Strateji Performansı...")
    performance = engine.get_strategy_performance()
    if performance:
        for strategy, perf in performance.items():
            print(f"   {strategy}:")
            print(f"      İşlem: {perf['total_trades']}")
            print(f"      Başarı: %{perf['win_rate']:.1f}")
            print(f"      Toplam PnL: ${perf['total_pnl']:.2f}")
    else:
        print("   ⚠️ Performans verisi yok")
    print()
    
    # 4. AI ile piyasa analizi
    print("🤖 4. AI Piyasa Analizi...")
    analysis = engine.analyze_market_with_ai("BTCUSDT", days=7)
    if analysis['success']:
        print(f"   ✅ Analiz tamamlandı")
        print(f"   📊 Öneri: {analysis['recommendation']}")
        print(f"   💬 AI Analizi:")
        print(f"      {analysis['analysis'][:200]}...")
    else:
        print(f"   ⚠️ {analysis['message']}")
    print()
    
    # 5. AI ile strateji oluştur
    print("🎯 5. AI Strateji Önerileri...")
    strategy = engine.create_strategy_with_ai()
    if strategy['success']:
        print(f"   ✅ Strateji oluşturuldu")
        print(f"   🏆 En iyi strateji: {strategy['best_strategy']}")
        print(f"   💬 AI Önerileri:")
        print(f"      {strategy['ai_advice'][:300]}...")
    else:
        print(f"   ⚠️ {strategy.get('message', 'Hata')}")
    print()
    
    # 6. Trading sinyalleri
    print("🎯 6. AI Trading Sinyalleri...")
    signals = engine.get_trading_signals_with_ai("BTCUSDT")
    print(f"   Coin: {signals['coin']}")
    print(f"   Sinyal: {signals['signal']}")
    print(f"   Güven: %{signals['confidence'] * 100:.0f}")
    print(f"   En iyi strateji: {signals['best_strategy']['name']} (%{signals['best_strategy']['win_rate']:.1f})")
    print()
    
    print("=" * 60)
    print("✅ Test tamamlandı!")
    print("=" * 60)


if __name__ == "__main__":
    test_ai_strategy_engine()
