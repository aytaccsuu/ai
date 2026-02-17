"""
Market Sentiment Analyzer
- Fear & Greed Index (Açgözlülük Endeksi)
- BTC Dominance (Bitcoin Dominansı)
"""

import requests
import logging
from datetime import datetime
from typing import Dict, Optional
from macro_analyzer import MacroAnalyzer

logger = logging.getLogger(__name__)

class MarketSentiment:
    """Piyasa duygu durumu, BTC dominansı ve Makro veriler"""

    def __init__(self):
        self.fear_greed_api = "https://api.alternative.me/fng/"
        self.coingecko_api = "https://api.coingecko.com/api/v3"
        self.macro_analyzer = MacroAnalyzer()
        self.cached_data = {
            'fear_greed': None,
            'btc_dominance': None,
            'last_update': None
        }

    def get_fear_greed_index(self) -> Optional[Dict]:
        """
        Fear & Greed Index çek (Dün, Geçen Hafta, Geçen Ay ile birlikte)
        """
        try:
            # En son 31 günlük veriyi çek
            response = requests.get(f"{self.fear_greed_api}?limit=31", timeout=10)
            if response.status_code == 200:
                data = response.json()
                if data and 'data' in data and len(data['data']) > 0:
                    history = data['data']
                    current = history[0]
                    
                    value = int(current['value'])
                    classification = current['value_classification']
                    
                    # Geçmiş değerler
                    yesterday = int(history[1]['value']) if len(history) > 1 else value
                    last_week = int(history[7]['value']) if len(history) > 7 else value
                    last_month = int(history[30]['value']) if len(history) > 30 else value

                    # Türkçe sınıflandırma fonksiyonu
                    def get_tr_class(cls):
                        return {
                            'Extreme Fear': 'Aşırı Korku',
                            'Fear': 'Korku',
                            'Neutral': 'Nötr',
                            'Greed': 'Açgözlülük',
                            'Extreme Greed': 'Aşırı Açgözlülük'
                        }.get(cls, cls)

                    # Trading tavsiyesi
                    if value <= 25:
                        advice = "ALIŞ FIRSATI - Piyasa aşırı korkulu"
                        sentiment = "bullish"
                        score = 30
                    elif value <= 45:
                        advice = "DİKKATLİ ALIŞ - Piyasa korkulu"
                        sentiment = "slightly_bullish"
                        score = 15
                    elif value <= 55:
                        advice = "NÖTR - Piyasa dengede"
                        sentiment = "neutral"
                        score = 0
                    elif value <= 75:
                        advice = "DİKKATLİ - Piyasa açgözlü"
                        sentiment = "slightly_bearish"
                        score = -15
                    else:
                        advice = "RİSKLİ - Piyasa aşırı açgözlü"
                        sentiment = "bearish"
                        score = -30

                    result = {
                        'value': value,
                        'yesterday': yesterday,
                        'last_week': last_week,
                        'last_month': last_month,
                        'classification': classification,
                        'turkish_class': get_tr_class(classification),
                        'yesterday_class': get_tr_class(history[1]['value_classification']) if len(history) > 1 else '',
                        'last_week_class': get_tr_class(history[7]['value_classification']) if len(history) > 7 else '',
                        'last_month_class': get_tr_class(history[30]['value_classification']) if len(history) > 30 else '',
                        'advice': advice,
                        'sentiment': sentiment,
                        'score': score,
                        'timestamp': datetime.now().isoformat()
                    }

                    logger.info(f"📊 Fear & Greed Index: {value}/100 - {result['turkish_class']}")
                    return result

        except Exception as e:
            logger.error(f"Fear & Greed Index hatası: {e}")
            return None

    def get_btc_dominance(self) -> Optional[Dict]:
        """
        BTC Dominance çek
        """
        try:
            # CoinGecko'dan global market data
            response = requests.get(f"{self.coingecko_api}/global", timeout=10)
            if response.status_code == 200:
                data = response.json()
                if 'data' in data:
                    btc_dominance = data['data']['market_cap_percentage'].get('btc', 0)
                    eth_dominance = data['data']['market_cap_percentage'].get('eth', 0)
                    usdt_dominance = data['data']['market_cap_percentage'].get('usdt', 0)
                    
                    # Geçmiş veriyi simüle et (Coingecko free API geçmiş dominansı global endpointinde vermez, 
                    # ama biz değişim oranlarını takip edebiliriz)
                    # Gerçek geçmiş için CMC gerekebilir ama şimdilik mevcut veriyi zenginleştiriyoruz.

                    if btc_dominance > 60:
                        trend = "BTC SEASON"
                        advice = "BTC odaklı strateji"
                    elif btc_dominance > 50:
                        trend = "BTC Baskın"
                        advice = "Dengeli portföy"
                    elif btc_dominance > 40:
                        trend = "ALT SEASON Başlangıcı"
                        advice = "Altcoin'ler güçleniyor"
                    else:
                        trend = "ALTCOIN SEASON"
                        advice = "Altcoin'lere odaklan"

                    result = {
                        'btc': round(btc_dominance, 1),
                        'eth': round(eth_dominance, 1),
                        'others': round(100 - btc_dominance - eth_dominance, 1),
                        'usdt': round(usdt_dominance, 1),
                        'total_market_cap_usd': data['data'].get('total_market_cap', {}).get('usd', 0),
                        'trend': trend,
                        'advice': advice,
                        'timestamp': datetime.now().isoformat()
                    }

                    logger.info(f"📊 BTC Dominance: {btc_dominance:.1f}% - {trend}")
                    return result

        except Exception as e:
            logger.error(f"BTC Dominance hatası: {e}")
            return None

    def get_market_overview(self) -> Dict:
        """
        Piyasa genel görünümü (Fear & Greed + BTC Dominance)
        """
        # Cache kontrolü (5 dakikada bir güncelle)
        if self.cached_data['last_update']:
            time_diff = (datetime.now() - datetime.fromisoformat(self.cached_data['last_update'])).seconds
            if time_diff < 300:  # 5 dakika
                logger.debug("📊 Market sentiment cache'den alındı")
                return self.cached_data

        fear_greed = self.get_fear_greed_index()
        btc_dom = self.get_btc_dominance()
        macro_data = self.macro_analyzer.get_macro_data()

        # Birleşik analiz
        combined_advice = []
        total_score = 0

        # Makro Etkiyi ekle
        if macro_data:
            dxy_trend = macro_data.get('DXY', {}).get('trend', 'NEUTRAL')
            if dxy_trend == 'DOWNTREND':
                total_score += 10 # Dolar düşüşü pozitiftir
            elif dxy_trend == 'UPTREND':
                total_score -= 10 # Dolar artışı negatiftir

        if fear_greed:
            combined_advice.append(f"Açgözlülük: {fear_greed['turkish_class']} - {fear_greed['advice']}")
            total_score += fear_greed['score']

        if btc_dom:
            combined_advice.append(f"BTC Dominance: {btc_dom['btc']}% - {btc_dom['advice']}")

        # Genel piyasa duygusu
        if total_score >= 20:
            overall = "BULLISH - Piyasa yükseliş eğiliminde"
        elif total_score >= 10:
            overall = "SLIGHTLY BULLISH - Hafif yükseliş"
        elif total_score <= -20:
            overall = "BEARISH - Piyasa düşüş eğiliminde"
        elif total_score <= -10:
            overall = "SLIGHTLY BEARISH - Hafif düşüş"
        else:
            overall = "NEUTRAL - Belirsiz piyasa"

        result = {
            'fear_greed': fear_greed,
            'btc_dominance': btc_dom.get('btc', 0) if btc_dom else 0, # compatibility
            'btc_dom_data': btc_dom,
            'macro_data': macro_data,
            'combined_advice': combined_advice,
            'overall_sentiment': overall,
            'sentiment_score': total_score,
            'last_update': datetime.now().isoformat()
        }

        # Cache'e kaydet
        self.cached_data = result

        return result

    def format_for_ai(self, market_data: Dict) -> str:
        """AI için market sentiment formatla"""
        lines = []
        
        # 1. MAKRO VERİLER (Büyük Resim)
        if market_data.get('macro_data'):
             lines.append(self.macro_analyzer.format_for_ai(market_data['macro_data']))
             lines.append("-" * 40)

        lines.append("📊 PİYASA DUYGUSU VE DOMINANCE:")

        if market_data.get('fear_greed'):
            fg = market_data['fear_greed']
            lines.append(f"\n🎭 FEAR & GREED INDEX: {fg['value']}/100 ({fg['turkish_class']})")
            lines.append(f"   Tavsiye: {fg['advice']}")

        if market_data.get('btc_dom_data'):
            dom = market_data['btc_dom_data']
            lines.append(f"\n🪙 BTC DOMINANCE: {dom.get('btc', 0)}%")
            lines.append(f"   ETH: {dom.get('eth', 0)}% | Others: {dom.get('others', 0)}%")
            lines.append(f"   Trend: {dom.get('trend', 'N/A')}")
            lines.append(f"   Tavsiye: {dom.get('advice', 'N/A')}")

        if market_data.get('overall_sentiment'):
            lines.append(f"\n🎯 GENEL DURUM: {market_data['overall_sentiment']}")
            lines.append(f"   Sentiment Score: {market_data['sentiment_score']:+d}/100")

        return "\n".join(lines)


if __name__ == "__main__":
    # Test
    logging.basicConfig(level=logging.INFO)
    sentiment = MarketSentiment()

    print("\n" + "="*80)
    print("MARKET SENTIMENT TESTİ")
    print("="*80)

    overview = sentiment.get_market_overview()
    print(sentiment.format_for_ai(overview))
    print("="*80)
