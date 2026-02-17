"""
Claude AI Decision Engine
Anthropic Claude kullanarak trading kararları verir
Geliştirilmiş: tam indikatör seti, robust JSON parse, fallback
"""

import os
import re
import json
import logging
from typing import Dict, Optional
from datetime import datetime
import anthropic

logger = logging.getLogger(__name__)


class ClaudeDecisionEngine:
    """
    Claude AI kullanarak trading kararları veren motor.
    Tam indikatör seti ile prompt, robust JSON parse, HOLD fallback.
    """

    def __init__(self):
        api_key = os.getenv('ANTHROPIC_API_KEY')
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY not found in environment")

        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = "claude-3-5-sonnet-20241022"

        # Decision history for learning
        self.decision_history = []

    def make_trading_decision(
        self,
        symbol: str,
        current_price: float,
        indicators: Dict,
        market_context: Dict,
        portfolio_state: Dict
    ) -> Optional[Dict]:
        """
        Claude AI ile trading kararı al.

        Returns:
            {
                'action': 'BUY'/'SELL'/'HOLD',
                'confidence': float (0-1),
                'reasoning': str,
                'position_size_pct': float,
                'stop_loss_pct': float,
                'take_profit_pct': float,
                'leverage': float,
                'risk_score': float (0-10)
            }
        """

        try:
            prompt = self._build_analysis_prompt(
                symbol, current_price, indicators, market_context, portfolio_state
            )

            response = self.client.messages.create(
                model=self.model,
                max_tokens=1500,
                temperature=0.3,
                system=(
                    "Sen profesyonel bir kripto para trader AI'sısın. "
                    "Teknik analiz ve risk yönetimi konusunda uzmansın. "
                    "Kararlarını sadece JSON formatında ver, başka hiçbir metin ekleme."
                ),
                messages=[{"role": "user", "content": prompt}]
            )

            response_text = response.content[0].text
            decision = self._parse_decision(response_text)

            if decision:
                decision['symbol'] = symbol
                decision['timestamp'] = datetime.now().isoformat()
                decision['model'] = self.model
                self.decision_history.append(decision)
                logger.info(
                    f"[CLAUDE AI] {symbol}: {decision['action']} "
                    f"(conf={decision['confidence']:.0%}) | {decision['reasoning'][:100]}"
                )
            else:
                # Fallback: HOLD
                decision = self._hold_fallback(symbol, current_price, "Parse hatası")

            return decision

        except anthropic.RateLimitError:
            logger.warning(f"[CLAUDE AI] Rate limit reached for {symbol}")
            return None
        except anthropic.APIConnectionError as e:
            logger.error(f"[CLAUDE AI] Connection error: {e}")
            return None
        except Exception as e:
            logger.error(f"[CLAUDE AI] Error for {symbol}: {e}")
            return None

    def _build_analysis_prompt(
        self,
        symbol: str,
        current_price: float,
        indicators: Dict,
        market_context: Dict,
        portfolio_state: Dict
    ) -> str:
        """Kapsamlı analiz prompt'u - tüm indikatörler dahil."""

        rsi         = indicators.get('rsi', 50)
        sma20       = indicators.get('sma_20', current_price)
        sma50       = indicators.get('sma_50', current_price)
        macd_line   = indicators.get('macd_line', 0)
        macd_sig    = indicators.get('macd_signal', 0)
        macd_hist   = indicators.get('macd_hist', 0)
        bb_upper    = indicators.get('bb_upper', current_price * 1.02)
        bb_lower    = indicators.get('bb_lower', current_price * 0.98)
        bb_mid      = indicators.get('bb_mid', current_price)
        stoch_k     = indicators.get('stoch_k', 50)
        stoch_d     = indicators.get('stoch_d', 50)
        atr_pct     = indicators.get('atr_pct', 2.0)
        volume_spike = indicators.get('volume_spike', 1.0)
        price_chg   = indicators.get('price_change_24h_pct', 0)
        vwap        = indicators.get('vwap', current_price)
        cci         = indicators.get('cci', 0)
        williams_r  = indicators.get('williams_r', -50)
        obv_trend   = indicators.get('obv_trend', 'neutral')

        # Multi-timeframe
        mtf_4h  = indicators.get('mtf_4h', {})
        mtf_15m = indicators.get('mtf_15m', {})
        mtf_str = ""
        if mtf_4h:
            mtf_str += f"\n- 4h RSI: {mtf_4h.get('rsi', 'N/A')}, MACD: {'Yukari' if mtf_4h.get('macd_hist', 0) > 0 else 'Asagi'}"
        if mtf_15m:
            mtf_str += f"\n- 15m RSI: {mtf_15m.get('rsi', 'N/A')}"

        # Patterns
        patterns = indicators.get('patterns', {})
        pattern_str = ""
        if patterns:
            bullish = patterns.get('bullish', [])
            bearish = patterns.get('bearish', [])
            score   = patterns.get('score', 0)
            pattern_str = f"\n**Candlestick Patterns (score {score:+d}/100):**"
            if bullish:
                pattern_str += f"\n- Bullish: {', '.join(bullish[:4])}"
            if bearish:
                pattern_str += f"\n- Bearish: {', '.join(bearish[:4])}"

        # SMC / Order Blocks
        smc = indicators.get('smc', {})
        smc_str = ""
        if smc:
            smc_str = f"\n**Smart Money Concepts:**\n- Signal: {smc.get('signal', 'N/A')}, FVG: {smc.get('fvg_signal', 'N/A')}, Confidence: {smc.get('confidence', 0):.0%}"

        # Fibonacci
        fib = indicators.get('fibonacci', {})
        fib_str = ""
        if fib:
            fib_str = f"\n**Fibonacci:** {fib.get('signal', 'N/A')} at {fib.get('nearest_level', 'N/A')} ({fib.get('distance_pct', 0):.1f}% away)"

        # News sentiment
        news = indicators.get('news_sentiment', {})
        news_str = ""
        if news:
            news_str = f"\n**News Sentiment:** Score {news.get('score', 0):+.0f}/100 | {news.get('reasoning', 'N/A')}"

        # Whale activity
        whale = indicators.get('whale_activity', {})
        whale_str = ""
        if whale and whale.get('has_whale_activity'):
            whale_str = f"\n**Whale Activity:** {whale.get('signal', 'N/A')} (score {whale.get('score', 0):+d})"

        # Fear & Greed
        fg = market_context.get('fear_greed', indicators.get('fear_greed', 0))
        fg_str = f"\n- Fear & Greed: {fg}/100" if fg else ""

        # BTC Dominance
        btc_dom = market_context.get('btc_dominance', 0)
        dom_str = f"\n- BTC Dominance: {btc_dom:.1f}%" if btc_dom else ""

        # Performance memory
        perf_str = ""
        perf = portfolio_state.get('performance_memory', {})
        if perf:
            total_t = perf.get('total_wins', 0) + perf.get('total_losses', 0)
            if total_t > 0:
                wr = perf.get('total_wins', 0) / total_t
                perf_str = (
                    f"\n**Bu coinde geçmiş:** {total_t} işlem, "
                    f"WR={wr:.0%}, Streak={perf.get('win_streak', 0)}W/{perf.get('loss_streak', 0)}L"
                )
            lessons = perf.get('lessons', [])
            if lessons:
                last = lessons[-1].get('lesson', '')
                perf_str += f"\nSon ders: {last[:100]}"

        # Bollinger pozisyonu
        bb_range = bb_upper - bb_lower if bb_upper > bb_lower else 1
        bb_pos_pct = (current_price - bb_lower) / bb_range * 100
        bb_pos_desc = (
            "ALT BANTTA (Aşırı Satım)" if bb_pos_pct < 15
            else "ÜST BANTTA (Aşırı Alım)" if bb_pos_pct > 85
            else f"ORTA BANT (%{bb_pos_pct:.0f})"
        )

        # Sinyal sayımı
        bull_c = sum([
            rsi < 35, macd_hist > 0,
            current_price < bb_lower, stoch_k < 20,
            sma20 > sma50, volume_spike > 2.0 and price_chg > 0,
            obv_trend == 'bullish'
        ])
        bear_c = sum([
            rsi > 65, macd_hist < 0,
            current_price > bb_upper, stoch_k > 80,
            sma20 < sma50, volume_spike > 2.0 and price_chg < 0,
            obv_trend == 'bearish'
        ])

        prompt = f"""Şu kripto para çifti için trading kararı ver:

**{symbol}** | Fiyat: ${current_price:,.6f} | 24h: {price_chg:+.2f}%

**Teknik Göstergeler:**
- RSI(14): {rsi:.1f} ({'Aşırı Satım' if rsi < 30 else 'Aşırı Alım' if rsi > 70 else 'Normal'})
- MACD: Line={macd_line:.6f}, Signal={macd_sig:.6f}, Hist={macd_hist:.6f} ({'Yukari' if macd_hist > 0 else 'Asagi'})
- Bollinger: Upper=${bb_upper:,.6f} / Mid=${bb_mid:,.6f} / Lower=${bb_lower:,.6f} | Pozisyon: {bb_pos_desc}
- Stochastic: K={stoch_k:.1f} D={stoch_d:.1f} ({'Aşırı Alım' if stoch_k > 80 else 'Aşırı Satım' if stoch_k < 20 else 'Normal'})
- SMA 20/50: ${sma20:,.6f} / ${sma50:,.6f} ({'SMA20>SMA50 (BULLISH)' if sma20 > sma50 else 'SMA20<SMA50 (BEARISH)'})
- ATR: {atr_pct:.2f}% | Volume Spike: {volume_spike:.1f}x | VWAP: ${vwap:,.6f}
- CCI: {cci:.1f} | Williams %R: {williams_r:.1f} | OBV Trend: {obv_trend}
{mtf_str}
{pattern_str}
{smc_str}
{fib_str}
{news_str}
{whale_str}

**Market Context:**{fg_str}{dom_str}
- BTC Fiyatı: ${market_context.get('btc_price', 0):,.2f}

**Portfolio:**
- Bakiye: ${portfolio_state.get('balance_usd', 0):,.2f}
- Açık Pozisyon: {portfolio_state.get('open_positions', 0)}/{portfolio_state.get('max_positions', 3)}
- Toplam PnL: ${portfolio_state.get('total_pnl_usd', 0):,.2f}
{perf_str}

**Sinyal Özeti:** {bull_c} AL / {bear_c} SAT sinyali

**Karar Kriterleri:**
- 3+ gösterge aynı yönü → işlem aç (confidence ≥ 0.75)
- RSI<30 + MACD yukari + BB alt = GÜÇLÜ ALIŞ
- RSI>70 + MACD asagi + BB üst = GÜÇLÜ SATIŞ
- Whale/news sinyalleri tie-breaker olarak kullan
- ATR>4%: leverage'ı düşür, pozisyon küçült
- Sadece 1-2 gösterge aynı yön: HOLD

**YANIT (sadece JSON, başka hiçbir şey):**
{{
  "action": "BUY",
  "confidence": 0.80,
  "reasoning": "3+ gösterge AL: RSI {rsi:.0f} + MACD yukari + Bollinger alt bant. Volume {volume_spike:.1f}x.",
  "position_size_pct": 10,
  "stop_loss_pct": 3,
  "take_profit_pct": 6,
  "leverage": 3,
  "risk_score": 4,
  "monitoring": "NORMAL"
}}"""

        return prompt

    def _parse_decision(self, response_text: str) -> Optional[Dict]:
        """Claude yanıtından JSON çıkar - güçlendirilmiş parse."""
        if not response_text:
            return None

        try:
            # Markdown kod bloğu varsa temizle
            cleaned = re.sub(r'```(?:json)?\s*', '', response_text)
            cleaned = re.sub(r'```', '', cleaned).strip()

            # JSON objesini bul (en geniş eşleşme)
            json_match = re.search(r'\{[\s\S]*\}', cleaned)
            if not json_match:
                logger.error(f"[CLAUDE AI] JSON bulunamadı: {response_text[:200]}")
                return None

            decision = json.loads(json_match.group(0))

            # Validasyon
            action = decision.get('action', '').upper()
            if action not in ('BUY', 'SELL', 'HOLD'):
                logger.warning(f"[CLAUDE AI] Geçersiz action: {action}, HOLD'a çevriliyor")
                action = 'HOLD'
            decision['action'] = action

            decision['confidence'] = float(decision.get('confidence', 0.5))
            decision.setdefault('position_size_pct', 10.0)
            decision.setdefault('stop_loss_pct', 2.5)
            decision.setdefault('take_profit_pct', 5.0)
            decision.setdefault('leverage', 2.0)
            decision.setdefault('risk_score', 5.0)
            decision.setdefault('monitoring', 'NORMAL')

            return decision

        except json.JSONDecodeError as e:
            logger.error(f"[CLAUDE AI] JSON parse hatası: {e} | Yanıt: {response_text[:300]}")
            return None
        except Exception as e:
            logger.error(f"[CLAUDE AI] Parse hatası: {e}")
            return None

    def _hold_fallback(self, symbol: str, price: float, reason: str) -> Dict:
        """Parse başarısız olduğunda güvenli HOLD döndür."""
        return {
            'symbol':           symbol,
            'action':           'HOLD',
            'confidence':       0.50,
            'reasoning':        f"Fallback HOLD: {reason}",
            'position_size_pct': 0,
            'stop_loss_pct':    2.5,
            'take_profit_pct':  5.0,
            'leverage':         1.0,
            'risk_score':       5.0,
            'monitoring':       'NORMAL',
            'timestamp':        datetime.now().isoformat(),
            'model':            self.model,
        }

    def evaluate_sell_signal(
        self,
        symbol: str,
        entry_price: float,
        current_price: float,
        indicators: Dict,
        hold_hours: float,
        side: str = 'BUY',
    ) -> Optional[Dict]:
        """Açık pozisyon için çıkış kararı."""
        try:
            if side == 'BUY':
                profit_pct = (current_price - entry_price) / entry_price * 100
            else:
                profit_pct = (entry_price - current_price) / entry_price * 100

            rsi      = indicators.get('rsi', 50)
            macd_h   = indicators.get('macd_hist', 0)
            sma20    = indicators.get('sma_20', current_price)
            atr_pct  = indicators.get('atr_pct', 2.0)
            stoch_k  = indicators.get('stoch_k', 50)

            prompt = f"""Açık pozisyon değerlendirmesi:

COIN: {symbol} | Yön: {side}
Giriş: ${entry_price:,.6f} | Anlık: ${current_price:,.6f}
Kar/Zarar: {profit_pct:+.2f}% | Süre: {hold_hours:.1f} saat

GÖSTERGELER:
- RSI: {rsi:.1f} | MACD: {'Yukari' if macd_h > 0 else 'Asagi'}
- Stochastic K: {stoch_k:.1f} | ATR: {atr_pct:.2f}%
- Fiyat vs SMA20: {'Üstünde' if current_price > sma20 else 'Altında'}

KARAR: SELL (sat) veya HOLD (tut)?

{{
  "action": "HOLD",
  "confidence": 0.6,
  "reasoning": "Kısa sebep"
}}"""

            response = self.client.messages.create(
                model=self.model,
                max_tokens=300,
                temperature=0.2,
                messages=[{"role": "user", "content": prompt}]
            )

            decision = self._parse_decision(response.content[0].text)
            if not decision:
                decision = self._hold_fallback(symbol, current_price, "Exit parse hatası")
            decision['symbol']     = symbol
            decision['profit_pct'] = round(profit_pct, 4)
            return decision

        except Exception as e:
            logger.error(f"[CLAUDE AI] evaluate_sell_signal hatası: {e}")
            return None

    def get_market_summary(self, trades_completed: int, win_rate: float, total_pnl_pct: float) -> str:
        """Genel performans analizi."""
        try:
            prompt = f"""Trading performansını kısaca analiz et:

- Tamamlanan İşlem: {trades_completed}
- Win Rate: {win_rate:.1%}
- Toplam PnL: {total_pnl_pct:+.2f}%

2-3 cümlelik analiz ve iyileştirme önerileri."""

            response = self.client.messages.create(
                model=self.model,
                max_tokens=300,
                messages=[{"role": "user", "content": prompt}]
            )
            return response.content[0].text

        except Exception as e:
            logger.error(f"[CLAUDE AI] Market summary hatası: {e}")
            return "Performans özeti oluşturulamadı."


# Test
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    engine = ClaudeDecisionEngine()

    decision = engine.make_trading_decision(
        symbol='BTC/USDT',
        current_price=84000.0,
        indicators={
            'rsi': 32.5,
            'sma_20': 85000.0,
            'sma_50': 82000.0,
            'macd_hist': 0.0012,
            'macd_line': 0.0015,
            'macd_signal': 0.0003,
            'bb_upper': 90000.0,
            'bb_lower': 78000.0,
            'stoch_k': 18.0,
            'stoch_d': 22.0,
            'atr_pct': 2.8,
            'volume_spike': 2.1,
            'price_change_24h_pct': -3.5,
        },
        market_context={
            'btc_price': 84000.0,
            'sentiment': 'FEAR',
            'fear_greed': 28,
        },
        portfolio_state={
            'balance_usd': 10000.0,
            'open_positions': 1,
            'max_positions': 3,
            'total_pnl_usd': -150.0,
        }
    )

    print("\n" + "=" * 80)
    print("CLAUDE AI DECISION:")
    print("=" * 80)
    print(json.dumps(decision, indent=2, ensure_ascii=False))
