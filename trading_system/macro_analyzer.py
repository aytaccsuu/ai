"""
Macro Economic Analyzer
- DXY (Dollar Index)
- US10Y (US 10 Year Treasury Yield)
- SPX (S&P 500)
- Gold
"""

import yfinance as yf
import logging
from datetime import datetime, timedelta
from typing import Dict, Optional

logger = logging.getLogger(__name__)

class MacroAnalyzer:
    """Makro-ekonomik verileri analiz eder"""

    def __init__(self):
        self.tickers = {
            'DXY': 'DX-Y.NYB',  # Dollar Index
            'US10Y': '^TNX',    # 10-Year Treasury Yield
            'SPX': '^GSPC',     # S&P 500
            'GOLD': 'GC=F',     # Gold Futures
            'VIX': '^VIX'       # Volatility Index (Korku Endeksi)
        }
        self.cached_data = {}
        self.last_update = None
        self.cache_duration = 3600  # 1 saat cache (Makro veriler çok hızlı değişmez)

    def get_macro_data(self) -> Dict:
        """Makro verileri çek ve analiz et"""
        
        # Cache kontrolü
        if self.last_update and (datetime.now() - self.last_update).seconds < self.cache_duration:
            return self.cached_data

        result = {}
        logger.info("🌍 Makro ekonomik veriler güncelleniyor (Yahoo Finance)...")

        try:
            # Toplu veri çekme (daha hızlı)
            tickers_str = " ".join(self.tickers.values())
            bulk_data = yf.download(tickers_str, period="5d", interval="1d", progress=False, group_by='ticker')

            for name, symbol in self.tickers.items():
                try:
                    # Ticker'a ait veriyi al
                    df = None
                    target_symbol = symbol

                    # DXY Fallback Logic
                    if name == 'DXY':
                        # Try primary from bulk
                        try:
                            if len(self.tickers) > 1:
                                if symbol in bulk_data.columns.get_level_values(0):
                                    df = bulk_data[symbol]
                            else:
                                df = bulk_data
                            
                            # Check if valid
                            if df is None or len(df) < 2 or df['Close'].isna().all():
                                logger.warning("DXY primary failed, trying DX=F")
                                df = yf.download("DX=F", period="5d", interval="1d", progress=False)
                                target_symbol = "DX=F"
                        except Exception as e:
                             logger.warning(f"DXY bulk interactions failed: {e}, trying DX=F")
                             df = yf.download("DX=F", period="5d", interval="1d", progress=False)
                             target_symbol = "DX=F"
                    else:
                        # Standard handling for others
                        try:
                            if len(self.tickers) > 1:
                                if symbol in bulk_data.columns.get_level_values(0):
                                    df = bulk_data[symbol]
                                else:
                                    # Fallback if symbol download failed in bulk
                                    df = None
                            else:
                                df = bulk_data
                        except KeyError:
                            df = None
                        except Exception as e:
                            logger.warning(f"Error extracting {name} data: {e}")
                            df = None

                    if df is None or len(df) < 2:
                        logger.warning(f"Insufficient data for {name} ({target_symbol}). Skipping.")
                        continue

                    # Get Close values and drop NaN (market might not be open yet for today)
                    close_values = df['Close'].dropna()

                    if len(close_values) < 2:
                        logger.warning(f"Insufficient valid data for {name} ({target_symbol}). Skipping.")
                        continue

                    current = close_values.iloc[-1]
                    # Handle if current is Series (multiindex issue)
                    if hasattr(current, 'values'): current = current.values[0]
                    current = float(current)

                    prev = close_values.iloc[-2]
                    if hasattr(prev, 'values'): prev = prev.values[0]
                    prev = float(prev)

                    change = ((current - prev) / prev) * 100
                    
                    # Trend analizi (5 günlük EMA gibi basit bir bakış)
                    trend = "NEUTRAL"
                    if change > 0.5: trend = "UPTREND"
                    elif change < -0.5: trend = "DOWNTREND"

                    # Yorumlama (Kripto için)
                    effect = "NEUTRAL"
                    if name == 'DXY':
                        if trend == "UPTREND": effect = "NEGATIVE (Dolar Güçleniyor)"
                        elif trend == "DOWNTREND": effect = "POSITIVE (Dolar Zayıflıyor)"
                    
                    elif name == 'US10Y':
                        if trend == "UPTREND": effect = "NEGATIVE (Faizler Artıyor)"
                        elif trend == "DOWNTREND": effect = "POSITIVE (Risk İştahı Artabilir)"
                    
                    elif name == 'SPX':
                        if trend == "UPTREND": effect = "POSITIVE (Borsa Yükseliyor)"
                        elif trend == "DOWNTREND": effect = "NEGATIVE (Borsa Düşüyor)"

                    elif name == 'VIX':
                        if trend == "UPTREND": effect = "NEGATIVE (Korku Artıyor)"
                        elif trend == "DOWNTREND": effect = "POSITIVE (Piyasa Sakinleşiyor)"

                    elif name == 'GOLD':
                        if trend == "UPTREND": effect = "NEUTRAL (Güvenli Liman Talebi)"
                        elif trend == "DOWNTREND": effect = "NEUTRAL"

                    result[name] = {
                        'value': round(current, 2),
                        'change_pct': round(change, 2),
                        'trend': trend,
                        'effect': effect
                    }

                except Exception as e:
                    logger.warning(f"Veri hatası {name}: {e}")

            result['timestamp'] = datetime.now().isoformat()
            self.cached_data = result
            self.last_update = datetime.now()
            
            logger.info(f"🌍 Makro Analiz Tamamlandı: DXY {result.get('DXY', {}).get('value')} | VIX {result.get('VIX', {}).get('value')}")
            return result

        except Exception as e:
            logger.error(f"Makro analiz hatası: {e}")
            return {}

    def format_for_ai(self, macro_data: Dict) -> str:
        """AI için formatla"""
        if not macro_data:
            return "MAKRO VERİ ALINAMADI (Nötr varsayılıyor)"

        lines = ["🌍 MAKRO EKONOMİK GÖRÜNÜM (Büyük Resim):"]
        
        # Risk Score Hesapla (Basit)
        risk_score = 0
        
        if 'DXY' in macro_data:
            dxy = macro_data['DXY']
            lines.append(f"💵 DXY (Dolar Endeksi): {dxy['value']} ({dxy['change_pct']:+.2f}%) -> {dxy['trend']}")
            if dxy['trend'] == 'UPTREND': risk_score -= 1
            elif dxy['trend'] == 'DOWNTREND': risk_score += 1

        if 'US10Y' in macro_data:
            us10y = macro_data['US10Y']
            lines.append(f"Bond (ABD 10Y Faiz): {us10y['value']}% ({us10y['change_pct']:+.2f}%) -> {us10y['trend']}")
            if us10y['trend'] == 'UPTREND': risk_score -= 1
            elif us10y['trend'] == 'DOWNTREND': risk_score += 1

        if 'SPX' in macro_data:
            spx = macro_data['SPX']
            lines.append(f"📈 S&P 500 (Borsa): {spx['value']} ({spx['change_pct']:+.2f}%) -> {spx['effect']}")
            if spx['trend'] == 'UPTREND': risk_score += 1
            elif spx['trend'] == 'DOWNTREND': risk_score -= 1

        if 'VIX' in macro_data:
            vix = macro_data['VIX']
            lines.append(f"😨 VIX (Korku Endeksi): {vix['value']} ({vix['change_pct']:+.2f}%) -> {vix['effect']}")
            if vix['trend'] == 'UPTREND': risk_score -= 1 # Yüksek VIX kötü
            elif vix['trend'] == 'DOWNTREND': risk_score += 1

        if 'GOLD' in macro_data:
            gold = macro_data['GOLD']
            lines.append(f"🥇 GOLD (Altın): {gold['value']} ({gold['change_pct']:+.2f}%) -> {gold['effect']}")
            # Gold nötr veya hafif pozitif (hedge) olabilir, skoru çok etkilemesin

        # Kripto Yorumu
        if risk_score > 0:
            outlook = "RISK ON (Pozitif) - Makro veriler kriptoyu destekliyor."
        elif risk_score < 0:
            outlook = "RISK OFF (Negatif) - Makro veriler baskı yaratıyor, dikkatli ol."
        else:
            outlook = "NEUTRAL - Makro veriler karışık."

        lines.append(f"🎯 KRİPTO ETKİSİ: {outlook}")
        
        return "\n".join(lines)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    analyzer = MacroAnalyzer()
    data = analyzer.get_macro_data()
    print("\nAI FORMAT:")
    print(analyzer.format_for_ai(data))
