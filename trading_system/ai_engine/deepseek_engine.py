"""
DeepSeek Local AI Decision Engine
Ollama üzerinden yerel DeepSeek modeli ile trading kararları
Kurulum: ollama pull deepseek-r1:7b  (veya 1.5b, 14b, 32b)

Avantajlar:
- 100% ücretsiz, sınırsız istek
- İnternet bağlantısı gerektirmez
- Veri gizliliği (hiçbir şey dışarıya gitmez)
- Düşük gecikme (lokal CPU/GPU)
"""

import json
import logging
import urllib.request
import urllib.error
from typing import Dict, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

# Ollama default endpoint
OLLAMA_BASE_URL = "http://localhost:11434"

# Desteklenen DeepSeek modelleri (boyuta göre sıralı)
DEEPSEEK_MODELS = [
    "deepseek-r1:1.5b",   # En hızlı, en az RAM
    "deepseek-r1:7b",     # Önerilen denge
    "deepseek-r1:14b",    # Daha iyi analiz
    "deepseek-r1:32b",    # En güçlü (16GB+ RAM)
    "deepseek-r1:70b",    # Maksimum (40GB+ RAM)
    "deepseek-v3",        # DeepSeek V3 (eğer yüklüyse)
    "deepseek-coder-v2",  # Kod odaklı alternatif
]


def _check_ollama() -> bool:
    """Ollama servisinin çalışıp çalışmadığını kontrol et."""
    try:
        req = urllib.request.urlopen(f"{OLLAMA_BASE_URL}/api/tags", timeout=3)
        return req.status == 200
    except Exception:
        return False


def _get_available_model() -> Optional[str]:
    """Yüklü DeepSeek modellerinden birini döndür."""
    try:
        req = urllib.request.urlopen(f"{OLLAMA_BASE_URL}/api/tags", timeout=5)
        data = json.loads(req.read().decode())
        installed = [m['name'] for m in data.get('models', [])]
        # Önce tercih ettiğimiz modeli ara
        for preferred in DEEPSEEK_MODELS:
            for inst in installed:
                if inst.lower().startswith(preferred.lower().split(':')[0]):
                    return inst
        # Herhangi bir deepseek modeli
        for inst in installed:
            if 'deepseek' in inst.lower():
                return inst
        # Son çare: herhangi bir model
        if installed:
            logger.warning(f"[DEEPSEEK] No DeepSeek model found, using: {installed[0]}")
            return installed[0]
    except Exception as e:
        logger.debug(f"[DEEPSEEK] Model listing failed: {e}")
    return None


class DeepSeekEngine:
    """
    Yerel DeepSeek AI Decision Engine (Ollama üzerinden)

    Kullanım:
        engine = DeepSeekEngine()
        decision = engine.make_trading_decision(symbol, price, indicators, ctx, portfolio)
    """

    def __init__(self, model: str = None, base_url: str = None):
        self.base_url = (base_url or OLLAMA_BASE_URL).rstrip('/')
        self.model = model
        self.available = False
        self._init_model()

    def _init_model(self):
        """Ollama ve model kontrolü."""
        if not _check_ollama():
            logger.warning(
                "[DEEPSEEK] Ollama servisi bulunamadı! "
                "Başlatmak için: 'ollama serve' komutunu çalıştırın."
            )
            return

        if self.model:
            self.available = True
            logger.info(f"[DEEPSEEK] Kullanılacak model: {self.model}")
            return

        model = _get_available_model()
        if model:
            self.model = model
            self.available = True
            logger.info(f"[DEEPSEEK] Yerel model bulundu: {self.model}")
        else:
            logger.warning(
                "[DEEPSEEK] Yüklü DeepSeek modeli bulunamadı! "
                "Yüklemek için: 'ollama pull deepseek-r1:7b'"
            )

    def _call_ollama(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: float = 0.3,
        max_tokens: int = 512,
    ) -> Optional[str]:
        """Ollama API'ye istek gönder ve yanıtı al."""
        if not self.available:
            return None

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
                "top_p": 0.9,
            },
        }

        try:
            data = json.dumps(payload).encode('utf-8')
            req = urllib.request.Request(
                f"{self.base_url}/api/chat",
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=60) as resp:
                result = json.loads(resp.read().decode('utf-8'))
                content = result.get('message', {}).get('content', '')
                return content.strip()
        except urllib.error.URLError as e:
            logger.error(f"[DEEPSEEK] Ollama bağlantı hatası: {e}")
            return None
        except Exception as e:
            logger.error(f"[DEEPSEEK] API hatası: {e}")
            return None

    def _parse_json_response(self, text: str) -> Optional[Dict]:
        """Model yanıtından JSON çıkar (düşünce bloklarını temizle)."""
        if not text:
            return None

        # DeepSeek-R1 <think>...</think> bloklarını temizle
        import re
        text = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL).strip()

        # JSON bloğu ara
        json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', text, re.DOTALL)
        if json_match:
            text = json_match.group(1)
        else:
            # Doğrudan JSON objesini bul
            obj_match = re.search(r'\{[^{}]*\}', text, re.DOTALL)
            if obj_match:
                text = obj_match.group(0)

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            # Son çare: sadece action ve confidence çıkar
            action = "HOLD"
            confidence = 0.5
            if '"action": "BUY"' in text or "'action': 'BUY'" in text:
                action = "BUY"
            elif '"action": "SELL"' in text or "'action': 'SELL'" in text:
                action = "SELL"
            conf_match = re.search(r'"confidence":\s*([\d.]+)', text)
            if conf_match:
                confidence = float(conf_match.group(1))
            logger.warning(f"[DEEPSEEK] JSON parse kısmi: action={action}")
            return {"action": action, "confidence": confidence, "reasoning": "Parse hatası - kısmi"}

    def make_trading_decision(
        self,
        symbol: str,
        current_price: float,
        indicators: Dict,
        market_context: Dict,
        portfolio_state: Dict,
    ) -> Optional[Dict]:
        """Ana trading karar fonksiyonu."""
        if not self.available:
            return None

        try:
            system_prompt = """Sen uzman bir kripto para trader AI'sısın.
Görevin: Teknik analiz verilerine dayanarak BUY/SELL/HOLD kararı vermek.
Kurallar:
- 3+ gösterge aynı yönü gösteriyorsa işlem aç (confidence >= 0.75)
- RSI<30 + MACD yukari + BB alt bant = GÜÇLÜ ALIŞ
- RSI>70 + MACD asagi + BB üst bant = GÜÇLÜ SATIŞ
- Belirsiz sinyallerde HOLD
- SADECE JSON formatında yanıt ver, başka hiçbir şey yazma"""

            # Formasyon bilgisi
            pattern_info = ""
            patterns = indicators.get('patterns', {})
            if patterns:
                bullish = patterns.get('bullish', [])
                bearish = patterns.get('bearish', [])
                if bullish or bearish:
                    pattern_info = f"\nFORMASYONLAR: Bullish={bullish[:3]}, Bearish={bearish[:3]}"

            # Haber duyarlılığı
            news_score = indicators.get('news_sentiment', {}).get('score', 0)
            news_info = ""
            if abs(news_score) > 20:
                news_info = f"\nHABER SKORU: {news_score:+.0f}/100"

            # Whale
            whale_sig = indicators.get('whale_activity', {}).get('signal', 'NEUTRAL')
            whale_info = f"\nWHALE: {whale_sig}" if whale_sig != 'NEUTRAL' else ""

            # Fear & Greed
            fg = market_context.get('fear_greed', indicators.get('fear_greed', 0))
            fg_info = f"\nFEAR&GREED: {fg}/100" if fg else ""

            rsi = indicators.get('rsi', 50)
            sma20 = indicators.get('sma_20', current_price)
            sma50 = indicators.get('sma_50', current_price)
            macd_hist = indicators.get('macd_hist', 0)
            bb_upper = indicators.get('bb_upper', current_price * 1.02)
            bb_lower = indicators.get('bb_lower', current_price * 0.98)
            stoch_k = indicators.get('stoch_k', 50)
            volume_spike = indicators.get('volume_spike', 1.0)
            atr_pct = indicators.get('atr_pct', 2.0)
            price_chg = indicators.get('price_change_24h_pct', 0)

            # Sinyal özeti
            bull_count = 0
            bear_count = 0
            rsi_signal = "NÖTR"
            if rsi < 35: bull_count += 1; rsi_signal = "AL (Aşırı Satım)"
            elif rsi > 65: bear_count += 1; rsi_signal = "SAT (Aşırı Alım)"
            macd_signal = "AL" if macd_hist > 0 else "SAT"
            if macd_hist > 0: bull_count += 1
            else: bear_count += 1
            bb_pos = "ORTA"
            if current_price < bb_lower: bull_count += 1; bb_pos = "ALT (AL)"
            elif current_price > bb_upper: bear_count += 1; bb_pos = "ÜST (SAT)"
            stoch_signal = "NÖTR"
            if stoch_k < 20: bull_count += 1; stoch_signal = "AL"
            elif stoch_k > 80: bear_count += 1; stoch_signal = "SAT"
            sma_signal = "AL (SMA20>SMA50)" if sma20 > sma50 else "SAT (SMA20<SMA50)"
            if sma20 > sma50: bull_count += 1
            else: bear_count += 1

            user_prompt = f"""Trading kararı ver:

COIN: {symbol}
FİYAT: ${current_price:.6f}
24h Değişim: {price_chg:+.2f}%

TEKNİK GÖSTERGELER:
- RSI: {rsi:.1f} → {rsi_signal}
- MACD Histogram: {macd_hist:.6f} → {macd_signal}
- Bollinger Pozisyon: {bb_pos}
- Stochastic K: {stoch_k:.1f} → {stoch_signal}
- SMA Cross: {sma_signal}
- Volume Spike: {volume_spike:.1f}x
- ATR: {atr_pct:.2f}%
{pattern_info}{news_info}{whale_info}{fg_info}

ÖZET: {bull_count} AL / {bear_count} SAT sinyali

PORTFÖY:
- Bakiye: ${portfolio_state.get('balance_usd', 0):.2f}
- Açık Pozisyon: {portfolio_state.get('open_positions', 0)}/{portfolio_state.get('max_positions', 3)}
- Toplam PnL: ${portfolio_state.get('total_pnl_usd', 0):.2f}

SADECE bu JSON formatında yanıt ver:
{{
  "action": "BUY",
  "confidence": 0.80,
  "reasoning": "3/5 gösterge AL: RSI {rsi:.0f} (oversold) + MACD yukari + Stoch {stoch_k:.0f} (oversold)",
  "position_size_pct": 10,
  "stop_loss_pct": 3,
  "take_profit_pct": 5,
  "leverage": 3,
  "monitoring": "NORMAL"
}}"""

            response_text = self._call_ollama(
                prompt=user_prompt,
                system_prompt=system_prompt,
                temperature=0.3,
                max_tokens=400,
            )

            decision = self._parse_json_response(response_text)
            if not decision:
                return None

            # Normalize ve doğrula
            action = decision.get('action', 'HOLD').upper()
            if action not in ('BUY', 'SELL', 'HOLD'):
                action = 'HOLD'
            decision['action'] = action
            decision['symbol'] = symbol
            decision['confidence'] = float(decision.get('confidence', 0.5))
            decision['model'] = f'deepseek_local({self.model})'
            decision['timestamp'] = datetime.now().isoformat()

            logger.info(
                f"[DEEPSEEK] {symbol}: {action} "
                f"(conf={decision['confidence']:.0%}) – "
                f"{decision.get('reasoning', '')[:80]}"
            )
            return decision

        except Exception as e:
            logger.error(f"[DEEPSEEK] make_trading_decision hatası: {e}")
            return None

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
        if not self.available:
            return None

        try:
            if side == 'BUY':
                profit_pct = (current_price - entry_price) / entry_price * 100
            else:
                profit_pct = (entry_price - current_price) / entry_price * 100

            system_prompt = """Sen risk yönetimi uzmanı bir trading AI'sısın.
Açık pozisyon için SELL veya HOLD kararı ver.
SADECE JSON formatında yanıt ver."""

            rsi = indicators.get('rsi', 50)
            macd_hist = indicators.get('macd_hist', 0)
            sma20 = indicators.get('sma_20', current_price)

            user_prompt = f"""Açık pozisyon değerlendirmesi:

COIN: {symbol} | Yön: {side}
Giriş: ${entry_price:.6f} | Anlık: ${current_price:.6f}
Kar/Zarar: {profit_pct:+.2f}% | Süre: {hold_hours:.1f} saat

GÖSTERGELER:
- RSI: {rsi:.1f} ({'Aşırı Alım' if rsi > 70 else 'Aşırı Satım' if rsi < 30 else 'Normal'})
- MACD: {'Yukari' if macd_hist > 0 else 'Asagi'}
- Fiyat vs SMA20: {'Üstünde' if current_price > sma20 else 'Altında'}

KARAR: SELL (sat) veya HOLD (tut)?

{{
  "action": "HOLD",
  "confidence": 0.6,
  "reasoning": "Kısa neden"
}}"""

            response_text = self._call_ollama(
                prompt=user_prompt,
                system_prompt=system_prompt,
                temperature=0.2,
                max_tokens=200,
            )

            decision = self._parse_json_response(response_text)
            if not decision:
                return None

            decision['symbol'] = symbol
            decision['profit_pct'] = round(profit_pct, 4)
            decision['model'] = f'deepseek_local({self.model})'
            return decision

        except Exception as e:
            logger.error(f"[DEEPSEEK] evaluate_sell_signal hatası: {e}")
            return None

    def evaluate_open_position(
        self,
        symbol: str,
        entry_price: float,
        current_price: float,
        indicators: Dict,
        hold_time_minutes: float,
        macro_context: Dict = None,
        side: str = 'BUY',
    ) -> Optional[Dict]:
        """Akıllı çıkış (Smart Exit) değerlendirmesi."""
        if not self.available:
            return None
        if macro_context is None:
            macro_context = {}

        try:
            pnl_pct = (current_price - entry_price) / entry_price * 100
            if side == 'SELL':
                pnl_pct = -pnl_pct

            system_prompt = """Sen risk yönetimi uzmanısın.
Açık pozisyon için HOLD veya CLOSE kararı ver.
Erken çıkış koşulları: trend tersine döndü, RSI aşırı, makro kötü.
SADECE JSON formatında yanıt ver."""

            macro_text = ""
            for k, v in macro_context.items():
                if isinstance(v, dict) and 'effect' in v:
                    macro_text += f"- {k}: {v['effect']}\n"

            rsi = indicators.get('rsi', 50)
            macd_hist = indicators.get('macd_hist', 0)
            sma20 = indicators.get('sma_20', current_price)

            user_prompt = f"""Akıllı çıkış değerlendirmesi:

COIN: {symbol} | Yön: {side}
Giriş: ${entry_price} | Anlık: ${current_price}
Kar/Zarar: {pnl_pct:+.2f}% | Süre: {hold_time_minutes:.0f} dakika

TEKNİK:
- RSI: {rsi:.1f}
- MACD: {'Yukari' if macd_hist > 0 else 'Asagi'}
- Fiyat vs SMA20: {'Üstünde' if current_price > sma20 else 'Altında'}

MAKRO:
{macro_text if macro_text else 'Veri yok'}

KARAR:
{{
  "action": "HOLD",
  "confidence": 0.6,
  "reason": "Neden"
}}"""

            response_text = self._call_ollama(
                prompt=user_prompt,
                system_prompt=system_prompt,
                temperature=0.2,
                max_tokens=200,
            )

            decision = self._parse_json_response(response_text)
            if not decision:
                return None

            decision['symbol'] = symbol
            decision['model'] = f'deepseek_local({self.model})'
            return decision

        except Exception as e:
            logger.error(f"[DEEPSEEK] evaluate_open_position hatası: {e}")
            return None

    def get_status(self) -> Dict:
        """Engine durumunu döndür."""
        return {
            'available': self.available,
            'model': self.model,
            'ollama_url': self.base_url,
            'engine': 'deepseek_local',
        }


# Test
if __name__ == '__main__':
    import logging
    logging.basicConfig(level=logging.INFO)

    print("=" * 60)
    print("DeepSeek Local Engine Test")
    print("=" * 60)

    engine = DeepSeekEngine()
    print(f"\nStatus: {engine.get_status()}")

    if engine.available:
        decision = engine.make_trading_decision(
            symbol='BTC/USDT',
            current_price=84000.0,
            indicators={
                'rsi': 32.5,
                'sma_20': 85000,
                'sma_50': 82000,
                'macd_hist': 0.0015,
                'bb_upper': 88000,
                'bb_lower': 80000,
                'stoch_k': 18.0,
                'volume_spike': 2.1,
                'atr_pct': 2.5,
                'price_change_24h_pct': -3.2,
            },
            market_context={'fear_greed': 28},
            portfolio_state={
                'balance_usd': 10000,
                'open_positions': 1,
                'max_positions': 3,
                'total_pnl_usd': -120,
            },
        )
        print(f"\nKarar: {decision}")
    else:
        print("\n[!] DeepSeek mevcut değil.")
        print("Çözüm:")
        print("  1. Ollama yükleyin: https://ollama.ai")
        print("  2. Model çekin: ollama pull deepseek-r1:7b")
        print("  3. Servisi başlatın: ollama serve")
