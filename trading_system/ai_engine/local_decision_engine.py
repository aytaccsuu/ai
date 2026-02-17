"""
PROFESSIONAL TRADER AI - Human-Like Decision Engine v4
Gerçek trader gibi düşünür:
- Multi-timeframe analiz (4h trend, 1h timing, 15m trigger)   [FIX 1]
- Dinamik pozisyon büyüklüğü (risk-based sizing)              [FIX 2]
- Cooldown kalıcı (JSON'a kaydedilir, restart'ta korunur)     [FIX 3]
- Volume spike yön kontrolü                                    [FIX 4]
- Erken tez bozulması tespiti (1h)                            [FIX 5]
- Kaldıraç risk yönetimi (drawdown, portföy riski)            [FIX 6]
- Trend çakışması bloğu                                        [FIX 7]
- Performans hafızası (coin bazlı geçmiş)                     [FIX 8]
- BB Squeeze tespiti                                           [FIX 9]
- RSI/MACD Divergence tespiti                                  [FIX 10]
- Volume Profile POC / Value Area kullanımı                   [FIX 11]
- Stagnation eşiği 12h                                        [FIX 12]
- Kalıcı öğrenme (50 ders / sembol, restart'ta yüklenir)      [FIX 13]
- RegimeDetector entegrasyonu (risk/leverage çarpanı)         [FIX 14]
- SignalValidationEngine entegrasyonu (confluence filtresi)   [FIX 15]
- ConfidenceCalibrator entegrasyonu (geçmişe göre kalibrasyon)[FIX 16]
- Confirmation counter aktif (2. onayda güven +3%)            [FIX 17]
"""

import json
import os
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

COOLDOWN_FILE = os.path.join(os.path.dirname(__file__), '..', 'data', 'cooldowns.json')
MEMORY_FILE   = os.path.join(os.path.dirname(__file__), '..', 'data', 'performance_memory.json')

# FIX 14-16: Optional enhancement components
_regime_detector = None
_validation_engine = None
_calibrator = None

try:
    try:
        from .regime_detector import RegimeDetector
    except ImportError:
        from regime_detector import RegimeDetector
    _regime_detector = RegimeDetector()
    logger.info("[LOCAL AI] RegimeDetector loaded")
except Exception as _e:
    logger.debug(f"[LOCAL AI] RegimeDetector not available: {_e}")

try:
    try:
        from .validation_engine import SignalValidationEngine
    except ImportError:
        from validation_engine import SignalValidationEngine
    _validation_engine = SignalValidationEngine()
    logger.info("[LOCAL AI] SignalValidationEngine loaded")
except Exception as _e:
    logger.debug(f"[LOCAL AI] ValidationEngine not available: {_e}")

try:
    try:
        from .confidence_calibrator import ConfidenceCalibrator
    except ImportError:
        from confidence_calibrator import ConfidenceCalibrator
    _calibrator = ConfidenceCalibrator()
    logger.info("[LOCAL AI] ConfidenceCalibrator loaded")
except Exception as _e:
    logger.debug(f"[LOCAL AI] ConfidenceCalibrator not available: {_e}")


class LocalAIDecisionEngine:
    """
    Human-Like Professional Trader AI v4
    - Multi-timeframe confluence (4h / 1h / 15m)
    - Context-aware, contradiction-blocking
    - Dynamic position sizing based on confidence + drawdown
    - Persistent cooldowns (survives bot restart)
    - Performance memory per symbol (50 lessons)
    - BB squeeze, divergence, volume-direction awareness
    - RegimeDetector: piyasa rejimine göre risk çarpanı
    - SignalValidationEngine: confluence / conflict filtresi
    - ConfidenceCalibrator: geçmiş doğruluğa göre güven kalibrasyonu
    - Confirmation counter aktif: 2. onayda güven artar
    """

    def __init__(self):
        self.decision_history: List[Dict] = []
        # FIX 8: Performance memory - win/loss/streak per symbol
        self.performance_memory: Dict[str, Dict] = {}
        # FIX 3: Load cooldowns from disk
        self.symbol_cooldowns: Dict[str, datetime] = {}
        self._load_cooldowns()
        # Peak tracking for trailing TP
        self.position_peaks: Dict[str, float] = {}
        # FIX 17: Confirmation counter - aktif
        self._confirmation_counts: Dict[str, int] = {}
        # FIX 13: Load performance memory from disk (survives restart)
        self._load_memory()
        # FIX 14-16: Module-level singletons
        self._regime = _regime_detector
        self._validator = _validation_engine
        self._calibrator = _calibrator

    # ─────────────────────────────────────────────────────────────
    # FIX 3: PERSISTENT COOLDOWN MANAGEMENT
    # ─────────────────────────────────────────────────────────────
    def _load_cooldowns(self):
        """Load cooldowns from disk so they survive bot restarts."""
        try:
            if os.path.exists(COOLDOWN_FILE):
                with open(COOLDOWN_FILE, 'r') as f:
                    raw = json.load(f)
                now = datetime.now()
                for symbol, ts in raw.items():
                    expiry = datetime.fromisoformat(ts)
                    if expiry > now:
                        self.symbol_cooldowns[symbol] = expiry
                if self.symbol_cooldowns:
                    logger.info(f"[COOLDOWN] Loaded {len(self.symbol_cooldowns)} active cooldowns from disk")
        except Exception as e:
            logger.warning(f"[COOLDOWN] Could not load cooldowns: {e}")

    def _save_cooldowns(self):
        """Persist cooldowns to disk."""
        try:
            os.makedirs(os.path.dirname(COOLDOWN_FILE), exist_ok=True)
            raw = {sym: dt.isoformat() for sym, dt in self.symbol_cooldowns.items()}
            with open(COOLDOWN_FILE, 'w') as f:
                json.dump(raw, f, indent=2)
        except Exception as e:
            logger.warning(f"[COOLDOWN] Could not save cooldowns: {e}")

    # ─────────────────────────────────────────────────────────────
    # FIX 13: PERSISTENT PERFORMANCE MEMORY
    # ─────────────────────────────────────────────────────────────
    def _load_memory(self):
        """Load performance memory from disk so lessons survive bot restarts."""
        try:
            if os.path.exists(MEMORY_FILE):
                with open(MEMORY_FILE, 'r', encoding='utf-8') as f:
                    self.performance_memory = json.load(f)
                total_symbols = len(self.performance_memory)
                total_lessons = sum(len(m.get('lessons', [])) for m in self.performance_memory.values())
                if total_symbols > 0:
                    logger.info(f"[MEMORY] Loaded {total_symbols} symbols, {total_lessons} lessons from disk")
        except Exception as e:
            logger.warning(f"[MEMORY] Could not load performance memory: {e}")

    def _save_memory(self):
        """Persist performance memory to disk."""
        try:
            os.makedirs(os.path.dirname(MEMORY_FILE), exist_ok=True)
            with open(MEMORY_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.performance_memory, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.warning(f"[MEMORY] Could not save performance memory: {e}")

    def add_cooldown(self, symbol: str, hours: float = 4.0):
        """Block a symbol after a loss to avoid revenge trading."""
        self.symbol_cooldowns[symbol] = datetime.now() + timedelta(hours=hours)
        logger.info(
            f"[COOLDOWN] {symbol} blocked {hours}h "
            f"(until {self.symbol_cooldowns[symbol].strftime('%H:%M')})"
        )
        self._save_cooldowns()

        # FIX 8: Update performance memory loss streak
        mem = self._get_memory(symbol)
        mem['loss_streak'] += 1
        mem['win_streak'] = 0
        mem['total_losses'] += 1
        # Extend cooldown for repeat offenders
        if mem['loss_streak'] >= 3:
            extra = min(mem['loss_streak'] * 1.0, 12.0)
            self.symbol_cooldowns[symbol] = datetime.now() + timedelta(hours=hours + extra)
            logger.warning(
                f"[COOLDOWN] {symbol} extended to {hours + extra:.0f}h "
                f"(loss streak {mem['loss_streak']}x)"
            )
            self._save_cooldowns()

    def is_in_cooldown(self, symbol: str) -> bool:
        if symbol not in self.symbol_cooldowns:
            return False
        if datetime.now() > self.symbol_cooldowns[symbol]:
            del self.symbol_cooldowns[symbol]
            self._save_cooldowns()
            return False
        remaining = (self.symbol_cooldowns[symbol] - datetime.now()).total_seconds() / 60
        logger.debug(f"[COOLDOWN] {symbol} still blocked ({remaining:.0f} min remaining)")
        return True

    def record_win(self, symbol: str):
        """Call this from main bot after a profitable trade."""
        mem = self._get_memory(symbol)
        mem['win_streak'] += 1
        mem['loss_streak'] = 0
        mem['total_wins'] += 1
        self._save_memory()

    def record_trade_result(
        self,
        symbol: str,
        side: str,
        entry_price: float,
        exit_price: float,
        pnl_pct: float,
        hold_hours: float,
        exit_reason: str,
        entry_decision: Dict,
        exit_indicators: Dict = None,
    ):
        """
        Called after every closed trade.
        Analyzes what signals were correct/wrong and builds a lesson.
        Stores lessons in performance_memory[symbol]['lessons'].
        """
        mem = self._get_memory(symbol)

        # ── Basic outcome ──────────────────────────────────────────
        won = pnl_pct > 0
        if won:
            mem['win_streak']   = mem.get('win_streak', 0) + 1
            mem['loss_streak']  = 0
            mem['total_wins']   = mem.get('total_wins', 0) + 1
        else:
            mem['loss_streak']  = mem.get('loss_streak', 0) + 1
            mem['win_streak']   = 0
            mem['total_losses'] = mem.get('total_losses', 0) + 1

        # ── What signals drove the original decision ───────────────
        entry_reasoning = entry_decision.get('reasoning', '')
        entry_conf      = entry_decision.get('confidence', 0)
        entry_signals   = entry_decision.get('signal_counts', {})
        entry_mtf       = entry_decision.get('mtf', {})
        indicators_used = entry_decision.get('indicators_used', {})

        # ── Diagnose failure causes ────────────────────────────────
        lesson_parts = []

        if not won:
            # Classify the type of loss
            if 'STOP LOSS' in exit_reason.upper():
                loss_type = 'STOP LOSS'
                lesson_parts.append(f"Stop loss hit at {pnl_pct:+.1f}%")
            elif 'TRAILING' in exit_reason.upper():
                loss_type = 'TRAILING STOP'
                lesson_parts.append(f"Trailing stop: profit {pnl_pct:+.1f}% (peak reversed)")
            elif 'THESIS' in exit_reason.upper():
                loss_type = 'THESIS INVALID'
                lesson_parts.append(f"Thesis invalidated after {hold_hours:.0f}h")
            elif 'STAGNATION' in exit_reason.upper():
                loss_type = 'STAGNATION'
                lesson_parts.append(f"Stagnation exit: no movement in {hold_hours:.0f}h")
            else:
                loss_type = 'EXIT'
                lesson_parts.append(f"Closed at {pnl_pct:+.1f}% after {hold_hours:.1f}h")

            # Check if MTF was misaligned at entry
            bias_4h  = entry_mtf.get('4h', 'NEUTRAL')
            bias_1h  = entry_mtf.get('1h', 'NEUTRAL')
            bias_15m = entry_mtf.get('15m', 'NEUTRAL')
            if side == 'BUY' and bias_4h == 'BEAR':
                lesson_parts.append(f"⚠️ 4h was BEAR when we went LONG — MTF conflict ignored")
            if side == 'SELL' and bias_4h == 'BULL':
                lesson_parts.append(f"⚠️ 4h was BULL when we went SHORT — MTF conflict ignored")

            # Check RSI at entry
            rsi_at_entry = indicators_used.get('rsi', None)
            if rsi_at_entry is not None:
                if side == 'BUY' and rsi_at_entry > 70:
                    lesson_parts.append(f"⚠️ Bought overbought (RSI {rsi_at_entry:.0f} > 70)")
                if side == 'SELL' and rsi_at_entry < 35:
                    lesson_parts.append(f"⚠️ Shorted oversold (RSI {rsi_at_entry:.0f} < 35)")

            # Signal confidence was low?
            if entry_conf < 0.82:
                lesson_parts.append(f"⚠️ Low confidence entry ({entry_conf:.0%}) — skip borderline setups")

            # Signal imbalance was small?
            n_bull = entry_signals.get('bull', 0)
            n_bear = entry_signals.get('bear', 0)
            if abs(n_bull - n_bear) <= 1:
                lesson_parts.append(f"⚠️ Weak signal imbalance ({n_bull}B/{n_bear}S) — wait for clearer setup")

            # Short hold time + stop loss = likely fakeout
            if hold_hours < 1.0 and loss_type == 'STOP LOSS':
                lesson_parts.append("⚠️ Fakeout suspected: stopped out in < 1h")

            # Adjust future confidence modifier
            if loss_type in ('STOP LOSS', 'THESIS INVALID') and entry_conf >= 0.88:
                lesson_parts.append("→ Reduce confidence for similar high-conf setups on this coin")

        else:
            # Win: note what worked
            if hold_hours < 2.0:
                lesson_parts.append(f"✅ Quick win {pnl_pct:+.1f}% in {hold_hours:.1f}h")
            else:
                lesson_parts.append(f"✅ Held {hold_hours:.0f}h, closed {pnl_pct:+.1f}%")
            if entry_signals.get('bull', 0) >= 5 or entry_signals.get('bear', 0) >= 5:
                lesson_parts.append("✅ Strong signal count contributed to win")
            n_bull = entry_signals.get('bull', 0)
            n_bear = entry_signals.get('bear', 0)
            bias_4h = entry_mtf.get('4h', 'NEUTRAL')
            if (side == 'BUY' and bias_4h == 'BULL') or (side == 'SELL' and bias_4h == 'BEAR'):
                lesson_parts.append("✅ 4h MTF aligned — contributed to win")

        lesson_text = " | ".join(lesson_parts) if lesson_parts else "No specific lesson."

        # ── Store lesson in memory ─────────────────────────────────
        if 'lessons' not in mem:
            mem['lessons'] = []

        lesson_entry = {
            'timestamp':    datetime.now().isoformat(),
            'side':         side,
            'pnl_pct':      round(pnl_pct, 2),
            'hold_hours':   round(hold_hours, 1),
            'exit_reason':  exit_reason,
            'confidence':   entry_conf,
            'signals':      entry_signals,
            'mtf':          entry_mtf,
            'won':          won,
            'lesson':       lesson_text,
            'entry_price':  entry_price,
            'exit_price':   exit_price,
        }
        # FIX 13: Keep last 50 lessons per symbol (was 10)
        mem['lessons'].append(lesson_entry)
        if len(mem['lessons']) > 50:
            mem['lessons'] = mem['lessons'][-50:]

        logger.info(
            f"[LEARN] {symbol} {'WIN' if won else 'LOSS'} {pnl_pct:+.1f}% | {lesson_text[:80]}"
        )
        # FIX 13: Persist lessons to disk so they survive restarts
        self._save_memory()

    def get_symbol_lessons(self, symbol: str, limit: int = 3) -> List[str]:
        """Return recent lessons for display in dashboard."""
        mem = self.performance_memory.get(symbol, {})
        lessons = mem.get('lessons', [])
        return [l['lesson'] for l in lessons[-limit:]]

    def get_all_lessons_summary(self) -> List[Dict]:
        """Return summary of lessons for all symbols."""
        summary = []
        for symbol, mem in self.performance_memory.items():
            lessons = mem.get('lessons', [])
            if not lessons:
                continue
            last = lessons[-1]
            summary.append({
                'symbol':   symbol,
                'wins':     mem.get('total_wins', 0),
                'losses':   mem.get('total_losses', 0),
                'last_pnl': last.get('pnl_pct', 0),
                'lesson':   last.get('lesson', ''),
                'won':      last.get('won', False),
                'ts':       last.get('timestamp', ''),
            })
        summary.sort(key=lambda x: x['ts'], reverse=True)
        return summary[:20]

    # ─────────────────────────────────────────────────────────────
    # FIX 8: PERFORMANCE MEMORY
    # ─────────────────────────────────────────────────────────────
    def _get_memory(self, symbol: str) -> Dict:
        if symbol not in self.performance_memory:
            self.performance_memory[symbol] = {
                'total_wins': 0,
                'total_losses': 0,
                'win_streak': 0,
                'loss_streak': 0,
            }
        return self.performance_memory[symbol]

    def _memory_confidence_modifier(self, symbol: str) -> float:
        """
        Adjust confidence based on historical performance for this symbol.
        Returns a modifier: -0.15 to +0.07
        Also logs relevant lessons so the bot 'thinks about' past failures.
        """
        mem = self._get_memory(symbol)
        total = mem['total_wins'] + mem['total_losses']
        modifier = 0.0

        if total >= 3:
            win_rate = mem['total_wins'] / total
            if mem['loss_streak'] >= 3:
                modifier -= 0.10   # 3x losses in a row on this coin → be cautious
                logger.info(f"[LESSON] {symbol}: Loss streak {mem['loss_streak']}x → -10% confidence")
            elif mem['loss_streak'] == 2:
                modifier -= 0.05
            elif win_rate >= 0.65 and mem['win_streak'] >= 2:
                modifier += 0.05   # Coin has been performing well
            elif win_rate < 0.40:
                modifier -= 0.05   # Poor historical performance

        # FIX 13: Lesson-based modifier - check recent failure patterns
        lessons = mem.get('lessons', [])
        if lessons:
            recent_losses = [l for l in lessons[-5:] if not l.get('won', True)]
            # If last 3+ trades on this coin were losses, apply extra penalty
            last_3 = lessons[-3:]
            if len(last_3) >= 3 and all(not l.get('won', True) for l in last_3):
                modifier = min(modifier - 0.05, -0.10)
                last_lesson = lessons[-1].get('lesson', '')
                logger.info(f"[LESSON] {symbol}: 3 consecutive losses. Last lesson: {last_lesson[:80]}")

            # If the last loss was a fakeout (stopped < 1h), reduce confidence for quick entries
            last = lessons[-1]
            if not last.get('won', True) and last.get('hold_hours', 99) < 1.0:
                modifier -= 0.03
                logger.info(f"[LESSON] {symbol}: Last trade was a fakeout (< 1h) → extra caution")

        return max(-0.15, min(0.07, modifier))

    # ─────────────────────────────────────────────────────────────
    # FIX 1: MULTI-TIMEFRAME TREND ANALYSIS
    # ─────────────────────────────────────────────────────────────
    def _analyze_mtf(self, indicators: Dict) -> Dict:
        """
        Reads trend from 3 timeframes stored in indicators.
        main_full_autonomous should pass:
            indicators['mtf_4h'] = {'rsi': ..., 'sma_20': ..., 'sma_50': ..., 'macd_hist': ...}
            indicators['mtf_15m'] = {'rsi': ..., 'sma_20': ..., 'macd_hist': ...}
        Falls back gracefully if not present.
        """
        price = indicators.get('current_price', 0) or 0

        def _tf_bias(tf_data: Dict, tf_price: float) -> str:
            if not tf_data:
                return 'NEUTRAL'
            rsi = tf_data.get('rsi', 50)
            sma20 = tf_data.get('sma_20', tf_price)
            sma50 = tf_data.get('sma_50', tf_price)
            macd = tf_data.get('macd_hist', 0)
            bull = 0
            bear = 0
            if tf_price > sma20: bull += 1
            else: bear += 1
            if sma20 > sma50: bull += 1
            else: bear += 1
            if macd > 0: bull += 1
            else: bear += 1
            if rsi > 55: bull += 1
            elif rsi < 45: bear += 1
            if bull > bear: return 'BULL'
            if bear > bull: return 'BEAR'
            return 'NEUTRAL'

        tf_4h  = indicators.get('mtf_4h', {})
        tf_15m = indicators.get('mtf_15m', {})
        tf_1h  = indicators   # current timeframe is 1h

        bias_4h  = _tf_bias(tf_4h,  tf_4h.get('current_price', price))
        bias_1h  = _tf_bias(tf_1h,  price)
        bias_15m = _tf_bias(tf_15m, tf_15m.get('current_price', price))

        # Full alignment = strongest signal
        all_bull = (bias_4h == 'BULL' and bias_1h == 'BULL' and bias_15m == 'BULL')
        all_bear = (bias_4h == 'BEAR' and bias_1h == 'BEAR' and bias_15m == 'BEAR')

        # FIX 7: Conflict = 4h and 1h disagree → avoid entry
        trend_conflict = (bias_4h != 'NEUTRAL' and bias_1h != 'NEUTRAL' and bias_4h != bias_1h)

        return {
            'bias_4h':        bias_4h,
            'bias_1h':        bias_1h,
            'bias_15m':       bias_15m,
            'all_bull':       all_bull,
            'all_bear':       all_bear,
            'trend_conflict': trend_conflict,
            'has_4h_data':    bool(tf_4h),
            'has_15m_data':   bool(tf_15m),
        }

    # ─────────────────────────────────────────────────────────────
    # INDICATOR HELPERS
    # ─────────────────────────────────────────────────────────────
    def _check_trend(self, indicators: Dict, current_price: float) -> Dict:
        sma_20  = indicators.get('sma_20',  current_price)
        sma_50  = indicators.get('sma_50',  current_price)
        sma_200 = indicators.get('sma_200', current_price)

        short_trend = "UP" if current_price > sma_20 else "DOWN"
        mid_trend   = "UP" if sma_20 > sma_50          else "DOWN"
        long_trend  = "UP" if sma_50 > sma_200         else "DOWN"

        strong_uptrend   = (short_trend == "UP"   and mid_trend == "UP")
        strong_downtrend = (short_trend == "DOWN" and mid_trend == "DOWN")

        return {
            'short_trend':      short_trend,
            'mid_trend':        mid_trend,
            'long_trend':       long_trend,
            'strong_uptrend':   strong_uptrend,
            'strong_downtrend': strong_downtrend,
            'trend_aligned':    (short_trend == mid_trend),
            'with_long_trend':  (mid_trend == long_trend),
        }

    def _support_resistance(self, current_price: float, indicators: Dict) -> Dict:
        levels     = indicators.get('patterns', {}).get('levels', {})
        sma_50     = indicators.get('sma_50', current_price)
        resistance = levels.get('resistance') or max(current_price * 1.03, sma_50 * 1.02)
        support    = levels.get('support')    or min(current_price * 0.97, sma_50 * 0.98)
        return {
            'resistance':         resistance,
            'support':            support,
            'dist_to_resistance': ((resistance - current_price) / current_price) * 100,
            'dist_to_support':    ((current_price - support)    / current_price) * 100,
        }

    def _risk_reward(self, entry: float, sl: float, tp: float) -> float:
        risk   = abs(entry - sl)
        reward = abs(tp - entry)
        return reward / risk if risk > 0 else 0

    # ─────────────────────────────────────────────────────────────
    # FIX 9: BB SQUEEZE DETECTION
    # ─────────────────────────────────────────────────────────────
    def _detect_bb_squeeze(self, indicators: Dict, current_price: float) -> Dict:
        """
        BB squeeze = bands are narrower than usual → volatility explosion incoming.
        Compares current band width to average band width.
        """
        bb_upper = indicators.get('bb_upper', current_price * 1.02)
        bb_lower = indicators.get('bb_lower', current_price * 0.98)
        bb_width = (bb_upper - bb_lower) / current_price * 100

        # Historical widths stored in indicators by main bot (optional)
        avg_bb_width = indicators.get('avg_bb_width_pct', bb_width * 1.2)

        squeeze = bb_width < avg_bb_width * 0.75  # Band is 25% narrower than normal
        expansion = bb_width > avg_bb_width * 1.5  # Band is 50% wider = already expanded

        return {
            'squeeze':      squeeze,
            'expansion':    expansion,
            'bb_width_pct': bb_width,
            'avg_width_pct': avg_bb_width,
        }

    # ─────────────────────────────────────────────────────────────
    # FIX 10: DIVERGENCE DETECTION
    # ─────────────────────────────────────────────────────────────
    def _detect_divergence(self, indicators: Dict) -> Dict:
        """
        Bearish divergence: price makes higher high, RSI makes lower high → reversal warning.
        Bullish divergence: price makes lower low, RSI makes higher low → reversal opportunity.

        Requires: indicators['price_highs'] / ['price_lows'] and ['rsi_highs'] / ['rsi_lows']
        These are lists of recent swing points that main_full_autonomous should calculate and pass.
        Falls back gracefully if not present.
        """
        price_highs = indicators.get('price_highs', [])  # list of recent high prices
        price_lows  = indicators.get('price_lows', [])
        rsi_highs   = indicators.get('rsi_highs', [])    # RSI value at those highs
        rsi_lows    = indicators.get('rsi_lows', [])

        bearish_div = False
        bullish_div = False

        # Need at least 2 swing points to compare
        if len(price_highs) >= 2 and len(rsi_highs) >= 2:
            # Bearish: price made new high but RSI did not
            if price_highs[-1] > price_highs[-2] and rsi_highs[-1] < rsi_highs[-2] - 3:
                bearish_div = True
                logger.debug(f"[DIVERGENCE] Bearish: price {price_highs[-2]:.4f}→{price_highs[-1]:.4f} "
                             f"but RSI {rsi_highs[-2]:.1f}→{rsi_highs[-1]:.1f}")

        if len(price_lows) >= 2 and len(rsi_lows) >= 2:
            # Bullish: price made new low but RSI did not
            if price_lows[-1] < price_lows[-2] and rsi_lows[-1] > rsi_lows[-2] + 3:
                bullish_div = True
                logger.debug(f"[DIVERGENCE] Bullish: price {price_lows[-2]:.4f}→{price_lows[-1]:.4f} "
                             f"but RSI {rsi_lows[-2]:.1f}→{rsi_lows[-1]:.1f}")

        # Also check MACD divergence if available
        macd_highs = indicators.get('macd_highs', [])
        macd_lows  = indicators.get('macd_lows', [])
        macd_bearish = False
        macd_bullish = False

        if len(price_highs) >= 2 and len(macd_highs) >= 2:
            if price_highs[-1] > price_highs[-2] and macd_highs[-1] < macd_highs[-2]:
                macd_bearish = True
        if len(price_lows) >= 2 and len(macd_lows) >= 2:
            if price_lows[-1] < price_lows[-2] and macd_lows[-1] > macd_lows[-2]:
                macd_bullish = True

        return {
            'bearish_divergence': bearish_div or macd_bearish,
            'bullish_divergence': bullish_div or macd_bullish,
            'rsi_bearish':        bearish_div,
            'rsi_bullish':        bullish_div,
            'macd_bearish':       macd_bearish,
            'macd_bullish':       macd_bullish,
        }

    # ─────────────────────────────────────────────────────────────
    # MARKET CONTEXT READER
    # ─────────────────────────────────────────────────────────────
    def _safe_get_value(self, data, key='value', default=0):
        """
        Safely extracts value from data that might be a dict or a direct number.
        """
        if isinstance(data, dict):
            return data.get(key, default)
        elif isinstance(data, (int, float)):
            return data
        return default

    def _read_market_context(self, indicators: Dict, current_price: float) -> Dict:
        """
        Reads overall market temperature.
        FIX 4: Volume spike now direction-aware (bull spike vs bear spike).
        """
        market_sentiment = indicators.get('market_sentiment', {})
        
        fear_greed = self._safe_get_value(market_sentiment.get('fear_greed'), default=50)
        btc_dom    = self._safe_get_value(market_sentiment.get('btc_dominance'), default=50)
        
        whale        = indicators.get('whale_activity', {}).get('signal', 'NEUTRAL')
        news_score   = self._safe_get_value(indicators.get('news_sentiment'), key='score', default=0)
        macd_hist    = indicators.get('macd_hist', 0)
        volume_spike = indicators.get('volume_spike', 1.0)
        sma_20       = indicators.get('sma_20', current_price)

        bull_points = 0
        bear_points = 0

        # Fear & Greed - contrarian
        if fear_greed < 20:
            bull_points += 2   # Extreme fear = best buying opportunity
        elif fear_greed < 35:
            bull_points += 1
        elif fear_greed > 80:
            bear_points += 2   # Extreme greed = sell
        elif fear_greed > 65:
            bear_points += 1

        if whale in ['BUY', 'STRONG_BUY']:     bull_points += 2
        elif whale in ['SELL', 'STRONG_SELL']: bear_points += 2

        if news_score > 30:    bull_points += 1
        elif news_score < -30: bear_points += 1

        if macd_hist > 0:  bull_points += 1
        elif macd_hist < 0: bear_points += 1

        # FIX 4: Volume spike is direction-aware
        if volume_spike > 1.8:
            if current_price >= sma_20:
                bull_points += 1   # High volume on upward price = bullish momentum
            else:
                bear_points += 1   # High volume on downward price = bearish momentum

        # BTC dominance: only relevant for altcoins, not BTC itself
        symbol_is_btc = indicators.get('symbol', '').startswith('BTC')
        if not symbol_is_btc:
            if btc_dom > 58:
                bear_points += 1   # Money flowing into BTC, away from alts

        bias = 'BULL'    if bull_points > bear_points + 1 else \
               'BEAR'    if bear_points > bull_points + 1 else 'NEUTRAL'

        return {
            'bias':         bias,
            'bull_points':  bull_points,
            'bear_points':  bear_points,
            'fear_greed':   fear_greed,
            'whale':        whale,
            'news_score':   news_score,
            'volume_spike': volume_spike,
            'macd_hist':    macd_hist,
        }

    # ─────────────────────────────────────────────────────────────
    # CONTRADICTION CHECKER
    # ─────────────────────────────────────────────────────────────
    def _has_contradiction(self, action: str, rsi: float, trend: Dict,
                           stoch_k: float, context: Dict,
                           mtf: Dict) -> Optional[str]:
        """
        Returns block reason if trade has a fatal contradiction.
        FIX 7: Trend conflict (4h vs 1h) now blocks entry.
        """
        # FIX 7: Multi-timeframe conflict block - sadece her iki TF kesin zıt ise
        # NEUTRAL olan TF için blok yok, gerçek çatışmayı yakala
        if mtf['trend_conflict'] and mtf['has_4h_data'] and mtf['has_15m_data']:
            # Tüm 3 TF tam çatışıyorsa engelle (2/3 uyum varsa geçir)
            all_conflict = (mtf['bias_4h'] != 'NEUTRAL' and mtf['bias_1h'] != 'NEUTRAL' and
                           mtf['bias_4h'] != mtf['bias_1h'])
            if all_conflict and mtf['bias_15m'] == mtf['bias_4h']:
                # 15m 4h ile uyumlu ama 1h farklı → güçlü çakışma
                return (f"BLOCKED: 4h {mtf['bias_4h']} vs 1h {mtf['bias_1h']} conflict - "
                        f"wait for alignment")

        if action == 'SELL':
            # if rsi < 28:  # DISABLED - bear market shorts allowed
                # REMOVED: RSI oversold short block - bear market shorts allowed
            # if stoch_k < 15:  # DISABLED
                # REMOVED: Stoch oversold short block
            if trend['long_trend'] == 'UP' and trend['mid_trend'] == 'UP' and rsi < 48:
                return f"BLOCKED: Short against strong uptrend (RSI {rsi:.0f})"
            if context['whale'] == 'STRONG_BUY':
                return "BLOCKED: Short against whale accumulation"
            # MTF: sadece güçlü 4h bull + tüm TF uyumlu ise engelle
            if mtf['has_4h_data'] and mtf['bias_4h'] == 'BULL' and mtf['bias_1h'] == 'BULL':
                return f"BLOCKED: Short against aligned 4h+1h BULL trend"

        elif action == 'BUY':
            if rsi > 85:
                return f"BLOCKED: Cannot long extreme overbought (RSI {rsi:.0f} > 85)"
            if stoch_k > 93:
                return f"BLOCKED: Stoch extreme overbought ({stoch_k:.0f}) - long rejected"
            if trend['long_trend'] == 'DOWN' and trend['mid_trend'] == 'DOWN' and rsi > 62:
                return f"BLOCKED: Long against strong downtrend (RSI {rsi:.0f})"
            if context['whale'] == 'STRONG_SELL':
                return "BLOCKED: Long against whale distribution"
            # MTF: sadece güçlü 4h bear + 1h bear ise engelle
            # if mtf["has_4h_data"] and mtf["bias_4h"] == "BEAR" and mtf["bias_1h"] == "BEAR":
            # REMOVED: Was blocking BUY on 4h+1h BEAR - oversold bounces missed

        return None

    # ─────────────────────────────────────────────────────────────
    # FIX 2 + FIX 6: DYNAMIC POSITION SIZING & LEVERAGE
    # ─────────────────────────────────────────────────────────────
    def _calculate_position_size(
        self,
        confidence: float,
        atr_pct: float,
        portfolio_state: Dict,
        symbol: str,
    ) -> Tuple[float, float]:
        """
        Returns (position_size_pct, leverage).

        Rules:
        - Base size = 12% of balance (agresif)
        - Confidence scales it: 0.80 → 12%, 0.88 → 16%, 0.92 → 20%
        - High volatility (ATR > 4%) cuts size in half
        - Account in drawdown → reduce size
        - Max open positions limits total exposure
        - FIX 8: Poor performance memory → reduce size
        - Leverage: dinamik, confidence-based, yüksek tutulur
        """
        balance      = portfolio_state.get('balance_usd', 100)
        start_bal    = portfolio_state.get('start_balance_usd', balance)
        open_pos     = portfolio_state.get('open_positions', 0)
        max_pos      = portfolio_state.get('max_positions', 3)
        total_pnl    = portfolio_state.get('total_pnl_usd', 0)

        # Drawdown vs starting balance
        drawdown_pct = ((start_bal - balance) / start_bal * 100) if start_bal > 0 else 0
        drawdown_pct = max(0, drawdown_pct)

        # Base size from confidence (daha agresif)
        if confidence >= 0.92:
            base_size = 20.0
        elif confidence >= 0.88:
            base_size = 16.0
        elif confidence >= 0.83:
            base_size = 13.0
        else:
            base_size = 12.0

        # Volatility penalty
        if atr_pct > 5.0:
            base_size *= 0.55   # Very volatile: slightly cut
        elif atr_pct > 3.5:
            base_size *= 0.75
        elif atr_pct > 2.5:
            base_size *= 0.90

        # Drawdown penalty
        if drawdown_pct > 20:
            base_size *= 0.40   # Account badly hurt, be careful
        elif drawdown_pct > 12:
            base_size *= 0.60
        elif drawdown_pct > 7:
            base_size *= 0.80

        # FIX 8: Performance memory modifier
        mem = self._get_memory(symbol)
        total_trades = mem['total_wins'] + mem['total_losses']
        if total_trades >= 3:
            win_rate = mem['total_wins'] / total_trades
            if mem['loss_streak'] >= 2:
                base_size *= 0.70
            elif win_rate < 0.35:
                base_size *= 0.85

        # Spread risk across positions: don't over-concentrate
        remaining_slots = max_pos - open_pos
        if remaining_slots <= 1:
            base_size = min(base_size, 12.0)  # Last slot: cap at 12%

        # Cap and floor
        size = max(8.0, min(base_size, 25.0))

        # FIX 6: Leverage hesaplama - AI yüksek tutar, bot ile çakışmaz
        # Yüksek confidence + düşük volatilite = yüksek leverage
        if drawdown_pct > 15 or atr_pct > 5.0:
            leverage = 2.0   # Çok tehlikeli: düşür
        elif drawdown_pct > 8 or atr_pct > 4.0:
            leverage = 3.0
        elif atr_pct > 2.5:
            leverage = 5.0
        elif confidence >= 0.92 and atr_pct < 1.5:
            leverage = 15.0  # En yüksek güven + düşük volatilite
        elif confidence >= 0.90 and atr_pct < 2.0:
            leverage = 10.0
        elif confidence >= 0.85:
            leverage = 8.0
        else:
            leverage = 5.0

        # Never increase leverage while in a loss streak
        if mem.get('loss_streak', 0) >= 3:
            leverage = min(leverage, 2.0)
        elif mem.get('loss_streak', 0) >= 2:
            leverage = min(leverage, 4.0)

        return round(size, 1), leverage

    # ─────────────────────────────────────────────────────────────
    # MAIN DECISION ENGINE
    # ─────────────────────────────────────────────────────────────
    def make_trading_decision(
        self,
        symbol: str,
        current_price: float,
        indicators: Dict,
        market_context: Dict,
        portfolio_state: Dict
    ) -> Optional[Dict]:

        try:
            # ── 0. COOLDOWN CHECK ─────────────────────────────
            if self.is_in_cooldown(symbol):
                return self._hold(symbol, current_price, f"COOLDOWN active for {symbol}")

            # ── 1. EXTRACT INDICATORS ─────────────────────────
            rsi             = indicators.get('rsi', 50)
            sma_20          = indicators.get('sma_20', current_price)
            sma_50          = indicators.get('sma_50', current_price)
            macd_hist       = indicators.get('macd_hist', 0)
            bb_upper        = indicators.get('bb_upper', current_price * 1.02)
            bb_lower        = indicators.get('bb_lower', current_price * 0.98)
            stoch_k         = indicators.get('stoch_k', 50)
            volume_spike    = indicators.get('volume_spike', 1.0)
            atr_pct         = indicators.get('atr_pct', 2.0)
            price_change_24h= indicators.get('price_change_24h_pct', 0)
            pattern_score   = indicators.get('patterns', {}).get('score', 0)

            candle         = indicators.get('candlestick_patterns', {})
            candle_signal  = candle.get('signal', 'NEUTRAL')
            candle_patterns= candle.get('patterns', [])
            candle_strength= candle.get('strength', 0)

            # Advanced signals
            fib = indicators.get('fibonacci', {}) or {}
            smc = indicators.get('smc', {})       or {}
            vp  = indicators.get('volume_profile', {}) or {}

            # Portfolio
            balance       = portfolio_state.get('balance_usd', 0)
            open_positions= portfolio_state.get('open_positions', 0)
            max_positions = portfolio_state.get('max_positions', 3)

            # ── 2. COMPUTED VALUES ────────────────────────────
            trend  = self._check_trend(indicators, current_price)
            sr     = self._support_resistance(current_price, indicators)
            ctx    = self._read_market_context(indicators, current_price)

            # FIX 1: Multi-timeframe analysis
            mtf    = self._analyze_mtf(indicators)
            # FIX 9: BB Squeeze
            bb_sq  = self._detect_bb_squeeze(indicators, current_price)
            # FIX 10: Divergence
            div    = self._detect_divergence(indicators)

            dist_to_support    = sr['dist_to_support']
            dist_to_resistance = sr['dist_to_resistance']
            support            = sr['support']
            resistance         = sr['resistance']

            bb_range = bb_upper - bb_lower
            bb_pos   = ((current_price - bb_lower) / bb_range * 100) if bb_range > 0 else 50

            # FIX 11: Volume Profile - use POC and Value Area
            vwap          = vp.get('vwap', current_price)
            vwap_dist_pct = vp.get('distance_to_vwap_pct', 0)
            poc_price     = vp.get('poc_price', 0)        # Point of Control
            vah           = vp.get('value_area_high', 0)  # Value Area High
            val           = vp.get('value_area_low', 0)   # Value Area Low

            # Dynamic TP/SL based on ATR
            base_sl = max(2.0, atr_pct * 1.5)
            base_tp = max(4.0, atr_pct * 3.0)

            # ── 3. COUNT SIGNALS ──────────────────────────────
            bull_signals = []
            bear_signals = []

            # Trend
            if trend['short_trend'] == 'UP':  bull_signals.append("short trend UP")
            else:                              bear_signals.append("short trend DOWN")
            if trend['mid_trend'] == 'UP':    bull_signals.append("mid trend UP")
            else:                              bear_signals.append("mid trend DOWN")
            if trend['long_trend'] == 'UP':   bull_signals.append("long trend UP")
            else:                             bear_signals.append("long trend DOWN")

            # FIX 1: MTF alignment bonus
            if mtf['all_bull']:    bull_signals.append("4h+1h+15m ALL BULL")
            elif mtf['all_bear']:  bear_signals.append("4h+1h+15m ALL BEAR")
            elif mtf['has_4h_data']:
                if mtf['bias_4h'] == 'BULL': bull_signals.append(f"4h BULL")
                elif mtf['bias_4h'] == 'BEAR': bear_signals.append(f"4h BEAR")
                if mtf['bias_15m'] == 'BULL': bull_signals.append("15m BULL trigger")
                elif mtf['bias_15m'] == 'BEAR': bear_signals.append("15m BEAR trigger")

            # Momentum
            if rsi < 35:                      bull_signals.append(f"RSI oversold {rsi:.0f}")
            elif rsi > 65:                    bear_signals.append(f"RSI overbought {rsi:.0f}")
            if stoch_k < 20:                  bull_signals.append(f"Stoch oversold {stoch_k:.0f}")
            elif stoch_k > 80:                bear_signals.append(f"Stoch overbought {stoch_k:.0f}")
            if macd_hist > 0:                 bull_signals.append("MACD bullish")
            elif macd_hist < 0:               bear_signals.append("MACD bearish")

            # Price vs MA
            if current_price > sma_20 > sma_50:   bull_signals.append("Price > SMA20 > SMA50")
            elif current_price < sma_20 < sma_50:  bear_signals.append("Price < SMA20 < SMA50")

            # Bollinger Bands
            if bb_pos < 15:    bull_signals.append(f"At BB lower ({bb_pos:.0f}%)")
            elif bb_pos > 85:  bear_signals.append(f"At BB upper ({bb_pos:.0f}%)")

            # FIX 9: BB Squeeze - trade direction with squeeze breakout
            if bb_sq['squeeze']:
                # Squeeze itself is neutral, but if trend gives direction add it
                if trend['short_trend'] == 'UP':
                    bull_signals.append("BB Squeeze + upward bias")
                else:
                    bear_signals.append("BB Squeeze + downward bias")

            # FIX 4: Volume spike direction-aware
            if volume_spike > 1.8:
                if current_price >= sma_20:
                    bull_signals.append(f"Bullish volume spike {volume_spike:.1f}x")
                else:
                    bear_signals.append(f"Bearish volume spike {volume_spike:.1f}x")

            # Pattern
            if pattern_score > 30:    bull_signals.append(f"Bullish pattern {pattern_score}")
            elif pattern_score < -30: bear_signals.append(f"Bearish pattern {pattern_score}")

            # Candlestick
            if candle_signal == 'BULLISH' and candle_strength > 40:
                bull_signals.append(f"Candle: {', '.join(candle_patterns[:1])}")
            elif candle_signal == 'BEARISH' and candle_strength > 40:
                bear_signals.append(f"Candle: {', '.join(candle_patterns[:1])}")

            # Market context
            if ctx['whale'] in ['BUY', 'STRONG_BUY']:     bull_signals.append("Whale buying")
            elif ctx['whale'] in ['SELL', 'STRONG_SELL']:  bear_signals.append("Whale selling")
            if ctx['news_score'] > 40:    bull_signals.append("Bullish news")
            elif ctx['news_score'] < -40: bear_signals.append("Bearish news")

            # VWAP position
            if vwap_dist_pct > 0 and abs(vwap_dist_pct) < 1.5:
                bull_signals.append(f"Above VWAP +{vwap_dist_pct:.1f}%")
            elif vwap_dist_pct < 0 and abs(vwap_dist_pct) < 1.5:
                bear_signals.append(f"Below VWAP {vwap_dist_pct:.1f}%")

            # FIX 11: POC / Value Area
            if poc_price > 0:
                poc_dist = ((current_price - poc_price) / poc_price) * 100
                if -1.0 < poc_dist < 1.0:
                    bull_signals.append(f"Near POC (high-volume node)")
            if val > 0 and current_price <= val * 1.005:
                bull_signals.append("At Value Area Low - institutional support")
            if vah > 0 and current_price >= vah * 0.995:
                bear_signals.append("At Value Area High - institutional resistance")

            # S/R proximity
            if dist_to_support < 1.5:    bull_signals.append(f"Near support {dist_to_support:.1f}%")
            if dist_to_resistance < 1.5:  bear_signals.append(f"Near resistance {dist_to_resistance:.1f}%")

            # Fibonacci
            if fib.get('signal') == 'BUY' and fib.get('distance_pct', 99) < 1.0:
                bull_signals.append(f"Fib {fib.get('closest_fib_level',0):.3f} bounce")
            elif fib.get('signal') == 'SELL' and fib.get('distance_pct', 99) < 1.0:
                bear_signals.append(f"Fib {fib.get('closest_fib_level',0):.3f} rejection")

            # SMC
            if smc.get('liquidity_sweep') == 'BULLISH_SWEEP':
                bull_signals.append("SMC bullish sweep")
            elif smc.get('liquidity_sweep') == 'BEARISH_SWEEP':
                bear_signals.append("SMC bearish sweep")
            if smc.get('fvg_signal') == 'BULLISH_FVG':
                bull_signals.append("Bullish FVG")
            elif smc.get('fvg_signal') == 'BEARISH_FVG':
                bear_signals.append("Bearish FVG")

            # FIX 10: Divergence signals
            if div['bullish_divergence']:
                bull_signals.append("Bullish divergence (RSI/MACD)")
            if div['bearish_divergence']:
                bear_signals.append("Bearish divergence (RSI/MACD)")

            n_bull = len(bull_signals)
            n_bear = len(bear_signals)

            # ── 4. DECIDE ACTION ──────────────────────────────
            action          = 'HOLD'
            confidence      = 0.50
            reasoning       = []
            stop_loss_pct   = base_sl
            take_profit_pct = base_tp

            if open_positions < max_positions and balance >= 10:

                # Eşik: 4+ bull/bear sinyal yeterli (eski: 5)
                if n_bull >= 3 and n_bull > n_bear:  # DUZELTME: 3 sinyal yeterli
                    action     = 'BUY'
                    # Daha hızlı yükselen confidence: 4 sinyalde 0.78, 7+ sinyalde 0.95
                    confidence = min(0.78 + (n_bull - 3) * 0.017, 0.95)
                    reasoning  = bull_signals[:5]
                    reasoning.append(f"[{n_bull}B vs {n_bear}S]")

                    if dist_to_support < 2.0 and rsi < 45:
                        confidence = min(confidence + 0.04, 0.95)
                        reasoning.append("Near support + oversold")
                    if trend['with_long_trend'] and trend['strong_uptrend']:
                        confidence = min(confidence + 0.03, 0.95)
                        reasoning.append("All TFs bullish")
                    if mtf['all_bull']:
                        confidence = min(confidence + 0.04, 0.95)
                        reasoning.append("MTF aligned")
                    if div['bullish_divergence']:
                        confidence = min(confidence + 0.03, 0.95)
                        reasoning.append("Divergence confirms")
                    # RSI aşırı satım bonusu
                    if rsi < 30:
                        confidence = min(confidence + 0.03, 0.95)
                        reasoning.append(f"RSI extreme oversold {rsi:.0f}")

                    stop_loss_pct   = max(dist_to_support + 0.3, base_sl)
                    take_profit_pct = max(dist_to_resistance - 0.3, base_tp)

                elif n_bear >= 3 and n_bear > n_bull:  # DUZELTME: 3 sinyal yeterli
                    action     = 'SELL'
                    confidence = min(0.78 + (n_bear - 3) * 0.017, 0.95)
                    reasoning  = bear_signals[:5]
                    reasoning.append(f"[{n_bear}S vs {n_bull}B]")

                    if dist_to_resistance < 2.0 and rsi > 55:
                        confidence = min(confidence + 0.04, 0.95)
                        reasoning.append("Near resistance + overbought")
                    if trend['with_long_trend'] and trend['strong_downtrend']:
                        confidence = min(confidence + 0.03, 0.95)
                        reasoning.append("All TFs bearish")
                    if mtf['all_bear']:
                        confidence = min(confidence + 0.04, 0.95)
                        reasoning.append("MTF aligned")
                    if div['bearish_divergence']:
                        confidence = min(confidence + 0.03, 0.95)
                        reasoning.append("Divergence confirms")
                    # RSI aşırı alım bonusu
                    if rsi > 70:
                        confidence = min(confidence + 0.03, 0.95)
                        reasoning.append(f"RSI extreme overbought {rsi:.0f}")

                    stop_loss_pct   = max(dist_to_resistance + 0.3, base_sl)
                    take_profit_pct = max(dist_to_support - 0.3, base_tp)

            # ── 5. CONTRADICTION CHECK ────────────────────────
            if action != 'HOLD':
                block = self._has_contradiction(action, rsi, trend, stoch_k, ctx, mtf)
                if block:
                    logger.warning(f"[{symbol}] {block}")
                    return self._hold(symbol, current_price, block, indicators)

            # ── 5b. Memory modifier + lesson warning ──────────
            if action != 'HOLD':
                mem_modifier = self._memory_confidence_modifier(symbol)
                confidence = min(0.95, max(0.50, confidence + mem_modifier))
                # FIX 13: Warn if lessons suggest repeating a known bad pattern
                mem_now_check = self._get_memory(symbol)
                lessons_check = mem_now_check.get('lessons', [])
                if lessons_check and mem_modifier < -0.05:
                    # Log that lessons are actively suppressing this trade
                    last_lesson_txt = lessons_check[-1].get('lesson', '')
                    logger.warning(
                        f"[LESSON APPLIED] {symbol}: confidence reduced by {mem_modifier:+.0%} "
                        f"based on past failures. Reminder: {last_lesson_txt[:100]}"
                    )

            # ── 6. RISK/REWARD GATE ───────────────────────────
            if action != 'HOLD':
                entry = current_price
                sl = entry * (1 - stop_loss_pct   / 100) if action == 'BUY' \
                     else entry * (1 + stop_loss_pct   / 100)
                tp = entry * (1 + take_profit_pct / 100) if action == 'BUY' \
                     else entry * (1 - take_profit_pct / 100)
                rr = self._risk_reward(entry, sl, tp)
                reasoning.append(f"R:R={rr:.2f} | SL={stop_loss_pct:.1f}% TP={take_profit_pct:.1f}%")
                if rr < 1.2:
                    return self._hold(symbol, current_price,
                                      f"R:R too low ({rr:.2f}:1 < 1.2:1)", indicators)

            # ── 7. HOLD REASONING + MONITORING CLASSIFY ───────
            dominant = "BULL" if n_bull > n_bear else "BEAR" if n_bear > n_bull else "MIXED"

            if action == 'HOLD' and not reasoning:
                reasoning = [f"HOLD: {n_bull}B/{n_bear}S, {dominant} lean, RSI {rsi:.0f}"]

            final_reasoning = " | ".join(reasoning) if isinstance(reasoning, list) else reasoning

            # ── 8. SMART MONITORING CLASSIFICATION ────────────
            # WATCH  → yakında işleme girebilir, sonraki turda öncelikli tara
            # IGNORE → zayıf, karmaşık, vakit kaybı; 1 saat yok say
            # NORMAL → rutin
            monitoring = 'NORMAL'

            if action in ('BUY', 'SELL'):
                # Aktif sinyal → zaten işlem açılacak, izlemeye gerek yok
                monitoring = 'NORMAL'
            elif action == 'HOLD':
                max_sig   = max(n_bull, n_bear)
                direction = dominant

                # 3 sinyal olup da az bir farkla HOLD → yaklaşıyor, izle
                if max_sig >= 3 and abs(n_bull - n_bear) <= 2:
                    monitoring = 'WATCH'
                    watch_reason = (
                        f"{direction} baskı ({n_bull}B/{n_bear}S) | "
                        f"RSI {rsi:.0f} | MTF 4h:{mtf['bias_4h']} 1h:{mtf['bias_1h']}"
                    )
                    logger.info(f"[WATCH] {symbol}: {watch_reason}")

                # BB squeeze → patlama yakın, izle
                elif bb_sq['squeeze'] and max_sig >= 2:
                    monitoring = 'WATCH'
                    watch_reason = f"BB Squeeze + {direction} ({n_bull}B/{n_bear}S)"
                    logger.info(f"[WATCH] {symbol}: {watch_reason}")

                # Bullish/bearish divergence ama henüz yeterli sinyal yok → izle
                elif div['bullish_divergence'] or div['bearish_divergence']:
                    monitoring = 'WATCH'
                    div_type   = "bullish" if div['bullish_divergence'] else "bearish"
                    watch_reason = f"{div_type.capitalize()} divergence (RSI/MACD) | {n_bull}B/{n_bear}S"
                    logger.info(f"[WATCH] {symbol}: {watch_reason}")

                # Zayıf, karmaşık sinyal → bir sonraki turda yok say
                elif max_sig < 2 or (n_bull == n_bear and max_sig < 3):
                    monitoring = 'IGNORE'

            if action != 'HOLD':
                logger.info(f"[AI] {symbol}: {action} {confidence:.0%} – {final_reasoning}")

            # ── 9. CONFIRMATION COUNTER (FIX 17: aktif) ─────────
            # Yüksek güvenli sinyallerde (>=0.85) direkt gir.
            # Orta güvenli sinyallerde (0.75-0.84) 2. onayı bekle.
            # 2. onayda güven +3% artar.
            confirm_key = f"{symbol}_{action}"
            if action in ('BUY', 'SELL'):
                prev = self._confirmation_counts.get(confirm_key, 0)
                new_count = prev + 1
                self._confirmation_counts[confirm_key] = new_count

                if new_count == 1 and confidence < 0.85:
                    # Orta güvenli: ilk sinyalde WATCH, bir sonraki turda gir
                    monitoring = "WATCH"
                    action = "HOLD"
                    final_reasoning = f"PENDING CONFIRMATION (1/2): {final_reasoning}"
                    logger.info(f"[CONFIRM] {symbol}: İlk sinyal ({confidence:.0%}) - onay bekleniyor")
                elif new_count >= 2:
                    # İkinci onay veya yüksek güven: giriş yap
                    confidence = min(confidence + 0.03, 0.97)
                    final_reasoning = f"CONFIRMED ({new_count}x): {final_reasoning}"
                    logger.info(f"[CONFIRM] {symbol}: {new_count}. onay - işlem açılıyor!")
                    self._confirmation_counts[confirm_key] = 0
                # else: confidence >= 0.85 + new_count == 1 → doğrudan gir (sayacı sıfırla)
                if action in ('BUY', 'SELL'):
                    self._confirmation_counts[confirm_key] = 0
            else:
                # HOLD kararları için zıt yöndeki sayacı sıfırla
                for key in list(self._confirmation_counts.keys()):
                    if key.startswith(symbol + '_'):
                        self._confirmation_counts[key] = 0

            # FIX 2+6: Dynamic position sizing
            pos_size, leverage = self._calculate_position_size(
                confidence, atr_pct, portfolio_state, symbol
            )

            # FIX 14: RegimeDetector - piyasa rejimine göre risk/leverage ayarla
            regime_label = 'unknown'
            if self._regime is not None and action in ('BUY', 'SELL'):
                try:
                    import pandas as pd
                    price_series = indicators.get('price_series') or market_context.get('price_series')
                    if price_series is not None:
                        if not isinstance(price_series, pd.DataFrame):
                            price_series = pd.DataFrame(price_series)
                        regime_info = self._regime.detect(price_series)
                        regime_label = regime_info.get('regime', 'unknown')
                        risk_mult = regime_info.get('risk_multiplier', 1.0)
                        lev_cap   = regime_info.get('leverage_cap', 10)

                        # Crash/strong downtrend: BUY'ları engelle
                        if action == 'BUY' and regime_label in ('crash', 'strong_downtrend'):
                            action = 'HOLD'
                            final_reasoning = f"REGIME VETO [{regime_label}]: {final_reasoning}"
                            logger.info(f"[REGIME] {symbol}: BUY vetoed - regime={regime_label}")
                        else:
                            pos_size = round(pos_size * risk_mult, 1)
                            leverage = min(leverage, lev_cap)
                            if risk_mult < 1.0:
                                logger.info(
                                    f"[REGIME] {symbol}: risk_mult={risk_mult:.2f} "
                                    f"({regime_label}) → pos={pos_size}% lev={leverage}x"
                                )
                except Exception as _re:
                    logger.debug(f"[REGIME] Detection skipped: {_re}")

            # FIX 15: SignalValidationEngine - confluence / conflict filtresi
            validated = False
            validation_reason = None
            if self._validator is not None and action in ('BUY', 'SELL'):
                try:
                    sig_components = {
                        'technical': indicators.get('technical_signal'),
                        'volume':    indicators.get('volume_signal'),
                        'news':      indicators.get('news_signal'),
                        'onchain':   indicators.get('onchain_signal'),
                    }
                    sig_components = {k: v for k, v in sig_components.items() if v}
                    if sig_components:
                        val = self._validator.validate(
                            signal=action,
                            confidence=confidence,
                            signal_components=sig_components,
                            regime=regime_label,
                        )
                        if not val.get('valid', True):
                            action = 'HOLD'
                            validation_reason = val.get('reason', 'validation failed')
                            final_reasoning = f"VALIDATION REJECTED [{validation_reason}]: {final_reasoning}"
                            logger.info(f"[VALIDATE] {symbol}: {validation_reason}")
                        else:
                            validated = True
                except Exception as _ve:
                    logger.debug(f"[VALIDATE] Skipped: {_ve}")

            # FIX 16: ConfidenceCalibrator - geçmişe göre güven kalibrasyonu
            raw_confidence = confidence
            if self._calibrator is not None:
                try:
                    confidence = self._calibrator.calibrate(confidence, symbol=symbol)
                    if abs(confidence - raw_confidence) > 0.02:
                        logger.debug(
                            f"[CALIBRATE] {symbol}: {raw_confidence:.0%} → {confidence:.0%}"
                        )
                except Exception as _ce:
                    logger.debug(f"[CALIBRATE] Skipped: {_ce}")

            # ── Performance lessons for this symbol ───────────────
            mem_now   = self._get_memory(symbol)
            lessons   = mem_now.get('lessons', [])
            last_lesson = lessons[-1]['lesson'] if lessons else None
            total_t   = mem_now.get('total_wins', 0) + mem_now.get('total_losses', 0)
            win_rate_str = (
                f"WR:{mem_now['total_wins']/total_t:.0%}({total_t}t)"
                if total_t > 0 else ''
            )

            decision = {
                'symbol':             symbol,
                'action':             action,
                'confidence':         confidence,
                'raw_confidence':     raw_confidence,
                'reasoning':          final_reasoning,
                'position_size_pct':  pos_size,
                'stop_loss_pct':      stop_loss_pct,
                'take_profit_pct':    take_profit_pct,
                'leverage':           leverage,
                'risk_score':         10 - confidence * 10,
                'timestamp':          datetime.now().isoformat(),
                'model':              'human_like_ai_v4',
                'signal_counts':      {'bull': n_bull, 'bear': n_bear},
                'mtf':                {'4h': mtf['bias_4h'], '1h': mtf['bias_1h'], '15m': mtf['bias_15m']},
                'bb_squeeze':         bb_sq['squeeze'],
                'divergence':         div,
                'monitoring':         monitoring,
                'dominant':           dominant,
                'last_lesson':        last_lesson,
                'win_rate_str':       win_rate_str,
                'bull_signals':       bull_signals[:6],
                'bear_signals':       bear_signals[:6],
                'regime':             regime_label,
                'validated':          validated,
                'validation_reason':  validation_reason,
                'indicators_used': {
                    'rsi': rsi, 'sma_20': sma_20, 'sma_50': sma_50,
                    'macd_hist': macd_hist, 'atr_pct': atr_pct,
                    'stoch_k': stoch_k, 'volume_spike': volume_spike,
                    'bb_pos': round(bb_pos, 1), 'bb_squeeze': bb_sq['squeeze'],
                    'trend': trend['mid_trend'], 'support': support,
                    'resistance': resistance, 'pattern_score': pattern_score,
                    'fear_greed': ctx['fear_greed'], 'vwap_dist': vwap_dist_pct,
                    'price_change_24h': price_change_24h,
                }
            }

            self.decision_history.append(decision)
            return decision

        except Exception as e:
            logger.error(f"Decision engine error for {symbol}: {e}", exc_info=True)
            return None

    def _hold(self, symbol, price, reason, indicators=None):
        ind = indicators or {}
        rsi   = ind.get('rsi', None)
        trend = ind.get('trend', ind.get('mid_trend', None))
        mtf   = self._analyze_mtf(ind) if ind else {}

        detail_parts = [reason]
        if rsi is not None:
            detail_parts.append(f"RSI:{rsi:.0f}")
        if mtf:
            detail_parts.append(f"4h:{mtf.get('bias_4h','?')} 1h:{mtf.get('bias_1h','?')}")

        # Lessons for this symbol
        mem = self.performance_memory.get(symbol, {})
        lessons = mem.get('lessons', [])
        last_lesson = lessons[-1]['lesson'] if lessons else None
        win_rate_str = ''
        total = mem.get('total_wins', 0) + mem.get('total_losses', 0)
        if total > 0:
            wr = mem.get('total_wins', 0) / total
            win_rate_str = f"WR:{wr:.0%}({total}t)"

        return {
            'symbol':             symbol,
            'action':             'HOLD',
            'confidence':         0.50,
            'reasoning':          ' | '.join(detail_parts),
            'position_size_pct':  0,
            'stop_loss_pct':      3.0,
            'take_profit_pct':    6.0,
            'leverage':           1.0,
            'risk_score':         5.0,
            'timestamp':          datetime.now().isoformat(),
            'model':              'human_like_ai_v3',
            'monitoring':         'NORMAL',
            'dominant':           'MIXED',
            'signal_counts':      {'bull': 0, 'bear': 0},
            'mtf':                {'4h': mtf.get('bias_4h','?'), '1h': mtf.get('bias_1h','?'), '15m': mtf.get('bias_15m','?')},
            'last_lesson':        last_lesson,
            'win_rate_str':       win_rate_str,
            'indicators_used': {
                'rsi': rsi,
            },
        }

    # ─────────────────────────────────────────────────────────────
    # EXIT STRATEGY
    # ─────────────────────────────────────────────────────────────
    def evaluate_sell_signal(
        self,
        symbol: str,
        entry_price: float,
        current_price: float,
        indicators: Dict,
        hold_hours: float,
        side: str = 'BUY'
    ) -> Optional[Dict]:
        """
        Human-like exit logic - 7 rules, no fixed TP/SL waiting.
        FIX 5: Thesis invalidation now triggers after 0.5h (not 2h).
        FIX 12: Stagnation threshold 48h → 24h.
        """
        try:
            if side == 'BUY':
                profit_pct = ((current_price - entry_price) / entry_price) * 100
            else:
                profit_pct = ((entry_price - current_price) / entry_price) * 100

            rsi          = indicators.get('rsi', 50)
            trend        = self._check_trend(indicators, current_price)
            atr_pct      = indicators.get('atr_pct', 2.0)
            macd_hist    = indicators.get('macd_hist', 0)
            stoch_k      = indicators.get('stoch_k', 50)
            bb_upper     = indicators.get('bb_upper', current_price * 1.02)
            bb_lower     = indicators.get('bb_lower', current_price * 0.98)
            volume_spike = indicators.get('volume_spike', 1.0)
            smc          = indicators.get('smc', {}) or {}
            fib          = indicators.get('fibonacci', {}) or {}
            whale        = indicators.get('whale_activity', {}).get('signal', 'NEUTRAL')
            news_score   = indicators.get('news_sentiment', {}).get('score', 0)

            # FIX 10: Divergence check during hold
            div = self._detect_divergence(indicators)

            dynamic_sl = max(2.5, atr_pct * 1.5)
            dynamic_tp = max(5.0, atr_pct * 3.0)

            # Peak tracking
            peak_key = f"{symbol}_{side}"
            if peak_key not in self.position_peaks:
                self.position_peaks[peak_key] = profit_pct
            else:
                self.position_peaks[peak_key] = max(self.position_peaks[peak_key], profit_pct)
            peak_profit        = self.position_peaks[peak_key]
            drawdown_from_peak = peak_profit - profit_pct

            action     = 'HOLD'
            confidence = 0.50
            reasoning  = f"Holding {profit_pct:+.2f}% (peak: {peak_profit:+.2f}%)"

            # ── RULE 1: Hard stop loss ────────────────────────
            if profit_pct < -dynamic_sl:
                action     = 'SELL'
                confidence = 1.0
                reasoning  = f"STOP LOSS {profit_pct:.2f}% (limit -{dynamic_sl:.1f}%)"
                self.add_cooldown(symbol, hours=4.0)
                self._cleanup_peak(peak_key)

            # ── RULE 2: Trailing stop ─────────────────────────
            # Kardan 1.5% düşüş yeterli (eski: 2.0) - karı koru
            elif peak_profit > 2.0 and drawdown_from_peak > 1.5:
                action     = 'SELL'
                confidence = 0.92
                reasoning  = f"TRAILING STOP: peak {peak_profit:+.2f}% → dropped {drawdown_from_peak:.1f}%"
                self._cleanup_peak(peak_key)

            # ── RULE 3: Target hit ────────────────────────────
            elif profit_pct >= dynamic_tp:
                action     = 'SELL'
                confidence = 0.95
                reasoning  = f"TARGET HIT {profit_pct:+.2f}% (target {dynamic_tp:.1f}%)"
                self._cleanup_peak(peak_key)

            # ── RULE 4: Thesis invalidated in profit ──────────
            # 1 saat sonra reversal sinyalleri kontrol et (eski: 0.5h çok erken)
            elif profit_pct > 0 and hold_hours > 1.0:
                reversal_count   = 0
                reversal_reasons = []

                if side == 'BUY':
                    if rsi > 78:
                        reversal_count += 1; reversal_reasons.append(f"RSI overbought {rsi:.0f}")
                    if trend['short_trend'] == 'DOWN' and trend['mid_trend'] == 'DOWN':
                        reversal_count += 1; reversal_reasons.append("trend reversed")
                    if macd_hist < 0:
                        reversal_count += 1; reversal_reasons.append("MACD bearish cross")
                    if current_price > bb_upper:
                        reversal_count += 1; reversal_reasons.append("BB upper breach")
                    if whale in ['SELL', 'STRONG_SELL']:
                        reversal_count += 1; reversal_reasons.append("whale selling")
                    if smc.get('fvg_signal') == 'BEARISH_FVG':
                        reversal_count += 1; reversal_reasons.append("bearish FVG")
                    if fib.get('signal') == 'SELL' and fib.get('distance_pct', 99) < 0.5:
                        reversal_count += 1; reversal_reasons.append(f"Fib rejection")
                    # FIX 10: Divergence during a winning long → exit signal
                    if div['bearish_divergence']:
                        reversal_count += 1; reversal_reasons.append("bearish divergence")
                else:  # SHORT
                    if rsi < 22:
                        reversal_count += 1; reversal_reasons.append(f"RSI oversold {rsi:.0f}")
                    if trend['short_trend'] == 'UP' and trend['mid_trend'] == 'UP':
                        reversal_count += 1; reversal_reasons.append("trend reversed")
                    if macd_hist > 0:
                        reversal_count += 1; reversal_reasons.append("MACD bullish cross")
                    if current_price < bb_lower:
                        reversal_count += 1; reversal_reasons.append("BB lower breach")
                    if whale in ['BUY', 'STRONG_BUY']:
                        reversal_count += 1; reversal_reasons.append("whale buying")
                    if smc.get('fvg_signal') == 'BULLISH_FVG':
                        reversal_count += 1; reversal_reasons.append("bullish FVG")
                    if fib.get('signal') == 'BUY' and fib.get('distance_pct', 99) < 0.5:
                        reversal_count += 1; reversal_reasons.append(f"Fib bounce")
                    # FIX 10: Divergence during winning short → exit
                    if div['bullish_divergence']:
                        reversal_count += 1; reversal_reasons.append("bullish divergence")

                if reversal_count >= 2:
                    action     = 'SELL'
                    confidence = min(0.85 + (reversal_count - 2) * 0.02, 0.97)
                    reasoning  = f"THESIS INVALIDATED ({reversal_count} signals): {', '.join(reversal_reasons[:3])}"
                    self._cleanup_peak(peak_key)

            # ── RULE 5: Thesis broken in loss (cut early) ─────
            elif profit_pct < 0 and profit_pct > -dynamic_sl and hold_hours > 4:
                thesis_broken = False
                break_reason  = ""

                if side == 'BUY':
                    if trend['strong_downtrend'] and rsi < 45 and macd_hist < 0:
                        thesis_broken = True
                        break_reason  = f"Downtrend confirmed while long ({profit_pct:.2f}%)"
                    elif news_score < -50:
                        thesis_broken = True
                        break_reason  = "Strong negative news while losing"
                    # FIX 10: Bearish divergence while in a losing long = cut fast
                    elif div['bearish_divergence'] and profit_pct < -1.0:
                        thesis_broken = True
                        break_reason  = "Bearish divergence confirms loss thesis"
                else:
                    if trend['strong_uptrend'] and rsi > 55 and macd_hist > 0:
                        thesis_broken = True
                        break_reason  = f"Uptrend confirmed while short ({profit_pct:.2f}%)"
                    elif news_score > 50:
                        thesis_broken = True
                        break_reason  = "Strong positive news while short"
                    elif div['bullish_divergence'] and profit_pct < -1.0:
                        thesis_broken = True
                        break_reason  = "Bullish divergence confirms loss thesis"

                if thesis_broken:
                    action     = 'SELL'
                    confidence = 0.88
                    reasoning  = f"EARLY CUT: {break_reason}"
                    self.add_cooldown(symbol, hours=6.0)
                    self._cleanup_peak(peak_key)

            # ── RULE 6: Stagnation ────────────────────────────
            # 12 saat hareketsizlik yeterli (eski: 24h)
            elif hold_hours > 12 and abs(profit_pct) < 1.0:
                action     = 'SELL'
                confidence = 0.75
                reasoning  = f"STAGNATION: {hold_hours:.0f}h held, {profit_pct:+.2f}% – free capital"
                self._cleanup_peak(peak_key)

            # ── RULE 7: Break-even when momentum fading ───────
            elif profit_pct > 1.0 and hold_hours > 12:
                fading = (side == 'BUY'  and trend['short_trend'] == 'DOWN' and macd_hist < 0) or \
                         (side == 'SELL' and trend['short_trend'] == 'UP'   and macd_hist > 0)
                if fading:
                    action     = 'SELL'
                    confidence = 0.78
                    reasoning  = f"MOMENTUM FADING at {profit_pct:+.2f}% – exit before reversal"
                    self._cleanup_peak(peak_key)

            return {
                'symbol':      symbol,
                'action':      action,
                'confidence':  confidence,
                'reasoning':   reasoning,
                'profit_pct':  profit_pct,
                'peak_profit': peak_profit,
                'dynamic_tp':  dynamic_tp,
                'dynamic_sl':  dynamic_sl,
                'timestamp':   datetime.now().isoformat(),
            }

        except Exception as e:
            logger.error(f"Exit evaluation error for {symbol}: {e}", exc_info=True)
            return None

    def _cleanup_peak(self, peak_key: str):
        if peak_key in self.position_peaks:
            del self.position_peaks[peak_key]

    def get_performance_summary(self) -> str:
        total    = len(self.decision_history)
        buys     = sum(1 for d in self.decision_history if d['action'] == 'BUY')
        sells    = sum(1 for d in self.decision_history if d['action'] == 'SELL')
        avg_c    = sum(d['confidence'] for d in self.decision_history) / total if total > 0 else 0
        blocked  = sum(1 for d in self.decision_history
                      if 'BLOCKED' in d.get('reasoning', '') or 'COOLDOWN' in d.get('reasoning', ''))
        cooldown_list = [
            f"{s}({int((dt - datetime.now()).total_seconds() / 60)}m)"
            for s, dt in self.symbol_cooldowns.items()
            if dt > datetime.now()
        ]
        return (
            f"Human-Like AI v3 | {total} decisions | "
            f"BUY:{buys} SELL:{sells} | "
            f"Avg confidence:{avg_c:.0%} | "
            f"Blocked:{blocked} | "
            f"Active cooldowns: {', '.join(cooldown_list) or 'none'}"
        )
