"""
GROQ AI Decision Engine - ÜCRETSIZ & ÇOK HIZLI
Llama 3.1 70B model ile trading kararları
API: https://console.groq.com (Ücretsiz)
"""

import sys
import os
import json
import logging
from typing import Dict, Optional

# Parent directory for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from ai_assistant import AIAssistant
except ImportError:
    # Fallback for direct execution
    sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
    from ai_assistant import AIAssistant

logger = logging.getLogger(__name__)


class GroqDecisionEngine:
    """Groq AI ile trading kararları (ÜCRETSIZ & HIZLI)"""

    def __init__(self):
        try:
            self.ai = AIAssistant()
            # Check if any Groq keys are available
            if not self.ai.groq_keys:
                 logger.warning("[GROQ AI] No Groq API keys found!")
        except Exception as e:
            logger.error(f"[GROQ AI] Failed to initialize AIAssistant: {e}")
            raise e
            
        # Model is handled by AIAssistant but we can log it
        self.model = self.ai.groq_model
        logger.info(f"[GROQ AI] Initialized via AIAssistant with model: {self.model}")

    def make_trading_decision(
        self,
        symbol: str,
        current_price: float,
        indicators: Dict,
        market_context: Dict,
        portfolio_state: Dict
    ) -> Optional[Dict]:
        """Ana trading kararı"""

        try:
            # System prompt - finansal analiz için optimize edilmiş
            system_prompt = """Sen agresif ve kararlı bir kripto trading AI'sısın.
Veriler net bir yön gösteriyorsa KARARSIZ KALMA, pozisyon aç.
Teknik analiz, chart formasyonları, hacim analizi ve risk yönetimi konusunda uzmansın.
MACD, RSI, Bollinger Bands, Stochastic ve SMA crossover gibi göstergeleri birlikte değerlendirirsin.
3+ gösterge aynı yönü gösteriyorsa bu GÜÇLÜ SİNYAL demektir.
Geçmiş trade performansından ders çıkar: kaybettiren patternlerden kaçın, kazandıranları tercih et.
JSON formatında yanıt ver.
"monitoring" alanı ÇOK ÖNEMLİ: Gelecek taramalar için bu coini izleyelim mi?"""

            # FORMASYON ANALİZİ EKLE
            pattern_info = ""
            if 'patterns' in indicators and indicators['patterns']:
                patterns = indicators['patterns']
                pattern_info = f"""
📊 TRADINGVIEW FORMASYONLARI (Pattern Score: {patterns.get('score', 0):+d}/100):
"""
                if patterns.get('bullish'):
                    pattern_info += f"🟢 YUKARIŞ FORMASYONLARI:\n"
                    for p in patterns['bullish']:
                        pattern_info += f"  ✓ {p}\n"

                if patterns.get('bearish'):
                    pattern_info += f"🔴 DÜŞÜŞ FORMASYONLARI:\n"
                    for p in patterns['bearish']:
                        pattern_info += f"  ✓ {p}\n"

                if patterns.get('neutral'):
                    pattern_info += f"⚪ NÖTR FORMASYONLAR:\n"
                    for p in patterns['neutral']:
                        pattern_info += f"  ✓ {p}\n"

                if not patterns.get('bullish') and not patterns.get('bearish'):
                    pattern_info += "⚪ Güçlü formasyon tespit edilemedi\n"

            # MARKET SENTIMENT & MACRO (Fear & Greed + BTC Dominance + DXY/US10Y)
            sentiment_info = ""
            if 'market_sentiment' in indicators and indicators['market_sentiment']:
                ms = indicators['market_sentiment']
                
                # 1. MAKRO VERİLER (YENİ)
                macro_info = ""
                if ms.get('macro_data'):
                    md = ms['macro_data']
                    macro_info = "🌍 MAKRO EKONOMİK GÖRÜNÜM:\n"
                    if 'DXY' in md: macro_info += f"  - DXY (Dolar): {md['DXY']['value']} ({md['DXY']['change_pct']:+.2f}%) -> {md['DXY']['effect']}\n"
                    if 'US10Y' in md: macro_info += f"  - US10Y (Faiz): {md['US10Y']['value']}% ({md['US10Y']['change_pct']:+.2f}%) -> {md['US10Y']['effect']}\n"
                    if 'SPX' in md: macro_info += f"  - S&P 500: {md['SPX']['value']} ({md['SPX']['change_pct']:+.2f}%) -> {md['SPX']['effect']}\n"
                    macro_info += "\n"

                sentiment_info = f"""
{macro_info}🎭 MARKET SENTIMENT:
"""
                if ms.get('fear_greed'):
                    fg = ms['fear_greed']
                    sentiment_info += f"Fear & Greed Index: {fg['value']}/100 ({fg['turkish_class']})\n"
                    sentiment_info += f"  Sentiment Score: {fg['score']:+d} - {fg['advice']}\n"

                if ms.get('btc_dom_data'):
                    dom = ms['btc_dom_data']
                    sentiment_info += f"BTC Dominance: {dom.get('btc', 0)}% ({dom.get('trend', 'Neutral')})\n"
                    sentiment_info += f"  {dom.get('advice', '')}\n"
                elif ms.get('btc_dominance'):
                    sentiment_info += f"BTC Dominance: {ms['btc_dominance']}%\n"

                if ms.get('overall_sentiment'):
                    sentiment_info += f"Overall: {ms['overall_sentiment']}\n"

            # EKONOMİK TAKVİM (YENİ)
            calendar_info = ""
            if 'economic_calendar' in indicators and indicators['economic_calendar']:
                events = indicators['economic_calendar']
                if events:
                    calendar_info = "\n📅 KRİTİK EKONOMİK TAKVİM (Yaklaşan Olaylar):\n"
                    for e in events[:3]: # İlk 3 önemli olay
                        calendar_info += f"  - {e['title']} ({e['date']})\n"
                    calendar_info += "  ⚠️ DİKKAT: Kritik olay zamanlarında piyasa volatilitesi artabilir.\n"

            # WHALE ACTIVITY
            whale_info = ""
            if 'whale_activity' in indicators and indicators['whale_activity']:
                whale = indicators['whale_activity']
                if whale.get('has_whale_activity'):
                    whale_info = f"""
🐋 WHALE (BALINA) AKTİVİTESİ:
Sinyal: {whale['signal']} (Score: {whale['score']:+d})
Sebep: {whale['reason']}
"""

            # CANDLESTICK PATTERNS (Grafik Okuma)
            candle_info = ""
            if 'candlestick_patterns' in indicators and indicators['candlestick_patterns']:
                candle = indicators['candlestick_patterns']
                if candle.get('patterns'):
                    candle_info = f"""
📊 CANDLESTICK PATTERNS (GRAFİK OKUMA):
Tespit Edilen Patternler: {', '.join(candle['patterns'])}
Sinyal: {candle['signal']} (Güç: {candle['strength']}%)
Açıklama: {candle.get('reasoning', 'N/A')}
"""

            # NEWS SENTIMENT (Haber Analizi)
            news_info = ""
            if 'news_sentiment' in indicators and indicators['news_sentiment']:
                news = indicators['news_sentiment']
                score = news.get('score', 0)
                if score != 0:
                    news_info = f"""
📰 NEWS SENTIMENT (HABER ANALİZİ):
Sentiment Score: {score:+.1f}/100 ({news.get('reasoning', 'N/A')})
Bullish News: {news.get('bullish_count', 0)}, Bearish News: {news.get('bearish_count', 0)}
Sinyal: {'BULLISH' if score > 30 else 'BEARISH' if score < -30 else 'NEUTRAL'}
"""

            # CHART ANALYSIS (Destek/Direnç)
            chart_info = ""
            if 'chart_analysis' in indicators and indicators['chart_analysis']:
                chart = indicators['chart_analysis']
                support = chart.get('support_levels', [])
                resistance = chart.get('resistance_levels', [])
                signals = chart.get('signals', [])

                if support or resistance:
                    chart_info = f"""
📊 CHART ANALYSIS (DESTEK/DİRENÇ):
Current Price: ${chart.get('current_price', current_price):,.2f}
"""
                    if support:
                        support_str = ', '.join([f"${s:,.2f}" for s in support])
                        chart_info += f"Support Levels: {support_str}\n"
                        nearest_support = support[0]
                        distance = ((current_price - nearest_support) / current_price) * 100
                        chart_info += f"  → Nearest Support: ${nearest_support:,.2f} ({distance:.1f}% away)\n"

                    if resistance:
                        resistance_str = ', '.join([f"${r:,.2f}" for r in resistance])
                        chart_info += f"Resistance Levels: {resistance_str}\n"
                        nearest_resistance = resistance[0]
                        distance = ((nearest_resistance - current_price) / current_price) * 100
                        chart_info += f"  → Nearest Resistance: ${nearest_resistance:,.2f} (+{distance:.1f}% away)\n"

                    if signals:
                        chart_info += f"Trading Signals: {len(signals)} opportunities\n"
                        for sig in signals[:2]:
                            chart_info += f"  • {sig['type']}: {sig['reason']} (Confidence: {sig['confidence']:.0%})\n"

            # User prompt - detaylı market data
            user_prompt = f"""Aşağıdaki coin için trading kararı ver:

COIN: {symbol}
PRICE: ${current_price:.8f}

INDICATORS:
- RSI: {indicators.get('rsi', 0):.2f}
- SMA 20: ${indicators.get('sma_20', 0):.8f}
- SMA 50: ${indicators.get('sma_50', 0):.8f}
- MACD Histogram: {indicators.get('macd_hist', 0):.6f} ({'YUKARI' if indicators.get('macd_hist', 0) > 0 else 'AŞAĞI'})
- MACD Line: {indicators.get('macd_line', 0):.6f} | Signal: {indicators.get('macd_signal', 0):.6f}
- Bollinger Upper: ${indicators.get('bb_upper', 0):.8f}
- Bollinger Lower: ${indicators.get('bb_lower', 0):.8f}
- Fiyat Bollinger Pozisyonu: {'ÜST BANTTA (Aşırı Alım)' if current_price > indicators.get('bb_upper', current_price) else 'ALT BANTTA (Aşırı Satım)' if current_price < indicators.get('bb_lower', current_price) else 'ORTA BANTTA'}
- Stochastic K: {indicators.get('stoch_k', 50):.1f} ({'Aşırı Alım' if indicators.get('stoch_k', 50) > 80 else 'Aşırı Satım' if indicators.get('stoch_k', 50) < 20 else 'Normal'})
- 24h Change: {indicators.get('price_change_24h_pct', 0):+.2f}%
- Volume Spike: {indicators.get('volume_spike', 1.0):.1f}x (ortalamaya göre)
{pattern_info}{candle_info}{sentiment_info}{calendar_info}{whale_info}{news_info}{chart_info}
PORTFOLIO:
- Balance: ${portfolio_state.get('balance_usd', 0):.2f}
- Open Positions: {portfolio_state.get('open_positions', 0)}/{portfolio_state.get('max_positions', 5)}

GEÇMİŞ TRADE PERFORMANSI:
- Toplam İşlem: {portfolio_state.get('total_trades', 0)}, Win Rate: {portfolio_state.get('win_rate', 0):.0f}%
- Toplam PnL: ${portfolio_state.get('total_pnl_usd', 0):.2f}
- Son Kazanan Pattern: {portfolio_state.get('last_winning_pattern', 'N/A')}
- Son Kaybeden Pattern: {portfolio_state.get('last_losing_pattern', 'N/A')}
- Bu coin ile geçmiş: {portfolio_state.get('coin_history', 'İlk analiz')}

SİNYAL ONAY TABLOSU (Kaç gösterge aynı yönü gösteriyor?):
✅ RSI {indicators.get('rsi', 50):.0f} → {'AL' if indicators.get('rsi', 50) < 35 else 'SAT' if indicators.get('rsi', 50) > 65 else 'NÖTR'}
✅ MACD Hist → {'AL' if indicators.get('macd_hist', 0) > 0 else 'SAT'}
✅ Bollinger → {'AL (Alt bant)' if current_price < indicators.get('bb_lower', current_price) else 'SAT (Üst bant)' if current_price > indicators.get('bb_upper', current_price) else 'NÖTR'}
✅ Stochastic → {'AL' if indicators.get('stoch_k', 50) < 20 else 'SAT' if indicators.get('stoch_k', 50) > 80 else 'NÖTR'}
✅ SMA Cross → {'AL (SMA20>SMA50)' if indicators.get('sma_20', 0) > indicators.get('sma_50', 0) else 'SAT (SMA20<SMA50)'}

KARAR VER:
1. BUY/SELL/HOLD: %75+ güven ve 3+ gösterge aynı yönü gösteriyorsa İŞLEM AÇ.
2. MONITORING (Çok Önemli):
   - "WATCH": Coin potansiyelli, yakında fırsat verebilir (%50-%75 arası güven). Bunu SIK listeye al.
   - "IGNORE": Coin kötü, hacimsiz veya düşüş trendi çok net. Bunu 1 saat yok say.
   - "NORMAL": Standart döngüde kalsın.

KURALLAR:
✅ 3+ gösterge aynı yönü gösteriyorsa -> güveni %80+ yap ve işlem aç!
✅ RSI<30 + MACD yukarı + Bollinger alt bant = GÜÇLÜ ALIŞ fırsatı
✅ RSI>70 + MACD aşağı + Bollinger üst bant = GÜÇLÜ SATIŞ fırsatı
✅ Geçmiş trade'lerde kaybettiren pattern tekrar geliyorsa -> HOLD yap
✅ Volume spike 2x+ ise sinyal daha güvenilir
❌ Sadece 1 gösterge sinyali varsa HOLD yap
❌ Geçmişte bu coin'de zarar ettiysek ekstra dikkatli ol

SADECE JSON DÖNDÜR:
{{
  "action": "BUY/SELL/HOLD",
  "confidence": 0.80,
  "monitoring": "WATCH",
  "reasoning": "3/5 gösterge AL diyor: RSI 28 (aşırı satım) + MACD yukarı dönüş + Stoch 15 (aşırı satım). Volume 2.3x spike.",
  "position_size_pct": 10,
  "stop_loss_pct": 3,
  "take_profit_pct": 4.5,
  "leverage": 3
}}"""

            # Groq API call via AIAssistant (Handles rotation)
            response_text = self.ai._call_groq(
                prompt=user_prompt,
                system_prompt=system_prompt,
                temperature=0.3
            )

            # Parse response
            # response_text is already the content string
            decision = json.loads(response_text)

            # Add symbol
            decision['symbol'] = symbol

            # Normalize
            if isinstance(decision.get('confidence'), (int, float)):
                decision['confidence'] = float(decision['confidence'])
            else:
                decision['confidence'] = 0.5

            logger.info(
                f"[GROQ AI] {symbol}: {decision['action']} "
                f"(confidence: {decision['confidence']*100:.1f}%)"
            )
            logger.info(f"[REASONING] {decision.get('reasoning', 'N/A')}")

            return decision

        except json.JSONDecodeError as e:
            logger.error(f"[GROQ AI] JSON parse error: {e}")
            return None
        except Exception as e:
            logger.error(f"[GROQ AI] Error: {e}")
            return None

    def evaluate_sell_signal(
        self,
        symbol: str,
        entry_price: float,
        current_price: float,
        indicators: Dict,
        hold_hours: float
    ) -> Optional[Dict]:
        """Mevcut pozisyon için satış kararı"""

        try:
            profit_pct = ((current_price - entry_price) / entry_price) * 100

            system_prompt = """Sen profesyonel bir kripto trader AI'sısın.
Mevcut pozisyonlar için SELL/HOLD kararı veriyorsun.
Kar al veya zararı kes kararları veriyorsun."""

            user_prompt = f"""Mevcut pozisyon için karar ver:

COIN: {symbol}
ENTRY: ${entry_price:.8f}
CURRENT: ${current_price:.8f}
PROFIT: {profit_pct:+.2f}%
HOLD TIME: {hold_hours:.1f} hours

INDICATORS:
- RSI: {indicators.get('rsi', 0):.2f}
- SMA 20: ${indicators.get('sma_20', 0):.8f}
- SMA 50: ${indicators.get('sma_50', 0):.8f}

KARAR: SELL (sat) veya HOLD (tut)?

JSON FORMAT:
{{
  "action": "SELL/HOLD",
  "confidence": 0.75,
  "reasoning": "Sebep"
}}"""

            response_text = self.ai._call_groq(
                prompt=user_prompt,
                system_prompt=system_prompt,
                temperature=0.3
            )

            # Parse response
            # response_text is already the content string
            decision = json.loads(response_text)
            decision['symbol'] = symbol

            if isinstance(decision.get('confidence'), (int, float)):
                decision['confidence'] = float(decision['confidence'])
            else:
                decision['confidence'] = 0.5

            logger.info(
                f"[GROQ AI] {symbol} SELL check: {decision['action']} "
                f"(confidence: {decision['confidence']*100:.1f}%)"
            )

            return decision

        except Exception as e:
            logger.error(f"[GROQ AI] Sell signal error: {e}")
            return None

    def evaluate_open_position(
        self,
        symbol: str,
        entry_price: float,
        current_price: float,
        indicators: Dict,
        hold_time_minutes: float,
        macro_context: Dict = None,
        side: str = 'BUY'
    ) -> Optional[Dict]:
        """Açık pozisyonu değerlendir (Akıllı Çıkış - Smart Exit)"""
        if macro_context is None:
            macro_context = {}
        try:
            pnl_pct = ((current_price - entry_price) / entry_price) * 100
            if side == 'SELL':
                pnl_pct = -pnl_pct

            system_prompt = """Sen risk yönetimi uzmanı bir trading asistanısın.
Görevin açık bir pozisyonu "Akıllı Çıkış" (Smart Exit) açısından değerlendirmek.
TP/SL seviyelerini beklemeden, eğer piyasa koşulları veya makro veriler aleyhimize döndüyse ERKEN ÇIKIŞ (CLOSE) kararı vermelisin.
Eğer trend hala güçlüyse ve risk yoksa POZİSYONU TUT (HOLD).
Yanıtın SADECE JSON formatında olmalı."""

            # Makro veriyi prompta ekle
            macro_text = ""
            if macro_context:
                macro_text = "MAKRO EKONOMİK DURUM:\n"
                for k, v in macro_context.items():
                    if isinstance(v, dict) and 'effect' in v:
                        macro_text += f"- {k}: {v.get('effect', 'N/A')}\n"

            sma_trend = "SMA20 üstünde" if current_price > indicators.get('sma_20', 0) else "SMA20 altında"
            user_message = f"""
Coin: {symbol}
Pozisyon Yönü: {side}
Giriş: ${entry_price}
Anlık: ${current_price}
Kar/Zarar: %{pnl_pct:.2f}
Süre: {hold_time_minutes:.1f} dakika

{macro_text}

TEKNİK GÖSTERGELER:
RSI: {indicators.get('rsi', 50):.1f}
MACD: {indicators.get('macd_line', 0):.4f} (Signal: {indicators.get('macd_signal', 0):.4f})
Bollinger: {indicators.get('bb_upper', 0):.2f} / {indicators.get('bb_lower', 0):.2f}
Trend (SMA): Fiyat {sma_trend}

KARAR KRİTERLERİ:
1. Trend tersine döndü mü? (Örn: Long pozisyonda fiyat SMA20 altına indi mi?)
2. Makro veri çok mu kötü? (Örn: VIX fırladı mı?)
3. RSI aşırı şişti mi (veya dip yaptı mı)?
4. Momentum kaybı var mı?

KARARIN NEDİR? (HOLD veya CLOSE)

JSON YANIT FORMATI:
{{
  "action": "HOLD",
  "confidence": 0.0,
  "reason": "Kısa açıklama (Türkçe)"
}}
"""
            response_text = self.ai._call_groq(
                prompt=user_message,
                system_prompt=system_prompt,
                temperature=0.2
            )

            if not response_text:
                return None

            # Clean response
            response_text = response_text.replace('```json', '').replace('```', '').strip()

            try:
                decision = json.loads(response_text)
            except json.JSONDecodeError:
                # Basit parse denemesi
                if '"action": "CLOSE"' in response_text:
                    decision = {"action": "CLOSE", "confidence": 0.8, "reason": "AI parse hatası ama CLOSE algılandı"}
                else:
                    decision = {"action": "HOLD", "confidence": 0.5, "reason": "Emin değilim (Parse hatası)"}

            logger.info(
                f"[GROQ AI] {symbol} Smart Exit: {decision.get('action')} "
                f"(confidence: {decision.get('confidence', 0)*100:.1f}%) - {decision.get('reason', '')}"
            )
            return decision

        except Exception as e:
            logger.error(f"[GROQ AI] Smart Exit error for {symbol}: {e}")
            return None


# Test function
if __name__ == '__main__':
    from dotenv import load_dotenv
    load_dotenv('../config/.env')

    engine = GroqDecisionEngine()

    # Test decision
    decision = engine.make_trading_decision(
        symbol='BTC/USDT',
        current_price=42000.0,
        indicators={
            'rsi': 65.5,
            'sma_20': 41500.0,
            'sma_50': 40000.0,
            'price_change_24h_pct': 2.5
        },
        market_context={},
        portfolio_state={
            'balance_usd': 10000.0,
            'open_positions': 2,
            'max_positions': 5
        }
    )
    print("Test decision:", decision)
