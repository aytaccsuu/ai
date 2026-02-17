"""
Hybrid AI Engine
Groq (ÜCRETSIZ) + Local AI - Otomatik fallback
RegimeDetector + ValidationEngine + ConfidenceCalibrator entegre
"""

import os
import time
import logging
from typing import Dict, Optional

logger = logging.getLogger(__name__)

# Try to import all AI engines
try:
    from .local_decision_engine import LocalAIDecisionEngine
except ImportError:
    from local_decision_engine import LocalAIDecisionEngine

GROQ_AVAILABLE = False

try:
    try:
        from .groq_decision_engine import GroqDecisionEngine
    except ImportError:
        from groq_decision_engine import GroqDecisionEngine
    GROQ_AVAILABLE = True
except Exception as e:
    logger.info(f"Groq not available: {e}")

DEEPSEEK_AVAILABLE = False

try:
    try:
        from .deepseek_engine import DeepSeekEngine
    except ImportError:
        from deepseek_engine import DeepSeekEngine
    DEEPSEEK_AVAILABLE = True
except Exception as e:
    logger.info(f"DeepSeek engine import failed: {e}")

# Optional components
try:
    try:
        from .regime_detector import RegimeDetector
    except ImportError:
        from regime_detector import RegimeDetector
    REGIME_AVAILABLE = True
except Exception:
    REGIME_AVAILABLE = False

try:
    try:
        from .validation_engine import SignalValidationEngine
    except ImportError:
        from validation_engine import SignalValidationEngine
    VALIDATION_AVAILABLE = True
except Exception:
    VALIDATION_AVAILABLE = False

try:
    try:
        from .confidence_calibrator import ConfidenceCalibrator
    except ImportError:
        from confidence_calibrator import ConfidenceCalibrator
    CALIBRATOR_AVAILABLE = True
except Exception:
    CALIBRATOR_AVAILABLE = False


class HybridAIEngine:
    """
    Hibrit AI Engine - ÜCRETSIZ
    Öncelik sırası: Groq (ÜCRETSIZ) > Local
    Biri çalışmazsa otomatik diğerine geçer.

    Ek bileşenler:
    - RegimeDetector: Piyasa rejimine göre risk çarpanı ve leverage cap
    - SignalValidationEngine: Sinyal confluence ve çakışma filtresi
    - ConfidenceCalibrator: Geçmiş doğrulukla güven kalibrasyonu
    """

    def __init__(self, preferred_engine: str = "auto"):
        """
        Args:
            preferred_engine: "groq", "local", or "auto"
        """
        self.preferred_engine = preferred_engine
        self.engines = {}
        self.active_engine = None
        self.last_fallback_time = 0
        self.fallback_duration_threshold = 300  # 5 minutes before retry

        # Initialize main engines
        self._initialize_engines()

        # Initialize optional enhancement components
        self.regime_detector = None
        self.validation_engine = None
        self.calibrator = None
        self._initialize_components()

    def _initialize_engines(self):
        """Initialize all available AI engines"""

        # Local AI (always available - rule-based fallback)
        try:
            self.engines['local'] = LocalAIDecisionEngine()
            logger.info("[HYBRID AI] Local AI engine loaded")
        except Exception as e:
            logger.error(f"Failed to load Local AI: {e}")

        # DeepSeek Local AI (Ollama - ÜCRETSIZ & YEREL, tercih edilen)
        if DEEPSEEK_AVAILABLE:
            try:
                ds = DeepSeekEngine()
                if ds.available:
                    self.engines['deepseek'] = ds
                    logger.info(f"[HYBRID AI] DeepSeek local engine loaded: {ds.model}")
                else:
                    logger.info("[HYBRID AI] DeepSeek Ollama not running - skipping")
            except Exception as e:
                logger.warning(f"[HYBRID AI] DeepSeek not available: {e}")

        # Groq AI (FREE cloud - fallback if DeepSeek not available)
        if GROQ_AVAILABLE and 'deepseek' not in self.engines:
            try:
                self.engines['groq'] = GroqDecisionEngine()
                logger.info("[HYBRID AI] Groq AI engine loaded (ÜCRETSIZ bulut)")
            except Exception as e:
                logger.warning(f"[HYBRID AI] Groq AI not available: {e}")

        # Set active engine based on preference
        # Priority: deepseek > groq > local
        if self.preferred_engine == "auto":
            if 'deepseek' in self.engines:
                self.active_engine = 'deepseek'
            elif 'groq' in self.engines:
                self.active_engine = 'groq'
            else:
                self.active_engine = 'local'
        elif self.preferred_engine in self.engines:
            self.active_engine = self.preferred_engine
        else:
            self.active_engine = 'local'  # Fallback to local

        logger.info(f"[HYBRID AI] Active engine: {self.active_engine.upper()}")
        logger.info(f"[HYBRID AI] Available engines: {list(self.engines.keys())}")

    def _initialize_components(self):
        """Initialize optional enhancement components"""
        if REGIME_AVAILABLE:
            try:
                self.regime_detector = RegimeDetector()
                logger.info("[HYBRID AI] RegimeDetector loaded")
            except Exception as e:
                logger.warning(f"[HYBRID AI] RegimeDetector init failed: {e}")

        if VALIDATION_AVAILABLE:
            try:
                self.validation_engine = SignalValidationEngine()
                logger.info("[HYBRID AI] SignalValidationEngine loaded")
            except Exception as e:
                logger.warning(f"[HYBRID AI] ValidationEngine init failed: {e}")

        if CALIBRATOR_AVAILABLE:
            try:
                self.calibrator = ConfidenceCalibrator()
                logger.info("[HYBRID AI] ConfidenceCalibrator loaded")
            except Exception as e:
                logger.warning(f"[HYBRID AI] ConfidenceCalibrator init failed: {e}")

    def make_trading_decision(
        self,
        symbol: str,
        current_price: float,
        indicators: Dict,
        market_context: Dict,
        portfolio_state: Dict
    ) -> Optional[Dict]:
        """
        Make trading decision with automatic fallback and optional enhancements.
        Pipeline: Engine Decision -> Regime Filter -> Validation -> Calibration
        """

        # 1. Detect market regime (if available)
        regime_info = None
        if self.regime_detector is not None:
            try:
                import pandas as pd
                price_data = market_context.get('price_series') or indicators.get('price_series')
                if price_data is not None:
                    if not isinstance(price_data, pd.DataFrame):
                        price_data = pd.DataFrame(price_data)
                    regime_info = self.regime_detector.detect(price_data)
                    logger.debug(
                        f"[HYBRID AI] Regime: {regime_info.get('regime')} "
                        f"(risk_mult={regime_info.get('risk_multiplier', 1.0):.2f})"
                    )
            except Exception as e:
                logger.debug(f"[HYBRID AI] Regime detection skipped: {e}")

        # 2. Get AI decision (active engine with fallback)
        decision = self._try_active_engine(
            symbol, current_price, indicators, market_context, portfolio_state
        )

        if decision is None:
            logger.error("[HYBRID AI] All engines failed!")
            return None

        # 3. Apply regime risk multiplier / leverage cap
        if regime_info:
            risk_mult = regime_info.get('risk_multiplier', 1.0)
            lev_cap = regime_info.get('leverage_cap', 5)
            action = decision.get('action', 'HOLD')

            # If regime blocks buying (crash, strong_downtrend) override to HOLD
            regime = regime_info.get('regime', '')
            if action == 'BUY' and regime in ('crash', 'strong_downtrend'):
                logger.info(
                    f"[HYBRID AI] Regime '{regime}' vetoes BUY signal for {symbol}"
                )
                decision['action'] = 'HOLD'
                decision['regime_veto'] = True
                decision['regime'] = regime
                return decision

            # Reduce position size and leverage based on regime
            if 'position_size_pct' in decision:
                decision['position_size_pct'] = round(
                    decision['position_size_pct'] * risk_mult, 1
                )
            if 'leverage' in decision:
                decision['leverage'] = min(decision['leverage'], lev_cap)

            decision['regime'] = regime
            decision['regime_risk_multiplier'] = risk_mult

        # 4. Validate signal (confluence / conflict check)
        if self.validation_engine is not None:
            try:
                signal_components = {
                    'technical': indicators.get('technical_signal'),
                    'volume': indicators.get('volume_signal'),
                    'news': indicators.get('news_signal'),
                    'onchain': indicators.get('onchain_signal'),
                }
                # Remove None components
                signal_components = {k: v for k, v in signal_components.items() if v}

                if signal_components:
                    validation = self.validation_engine.validate(
                        signal=decision.get('action', 'HOLD'),
                        confidence=decision.get('confidence', 0.5),
                        signal_components=signal_components,
                        regime=decision.get('regime', 'unknown'),
                    )
                    if not validation.get('valid', True):
                        logger.info(
                            f"[HYBRID AI] Signal validation rejected: "
                            f"{validation.get('reason', 'unknown')}"
                        )
                        decision['action'] = 'HOLD'
                        decision['validation_rejected'] = True
                        decision['validation_reason'] = validation.get('reason')
                        return decision

                    decision['validated'] = True
            except Exception as e:
                logger.debug(f"[HYBRID AI] Validation skipped: {e}")

        # 5. Calibrate confidence
        if self.calibrator is not None:
            try:
                raw_conf = decision.get('confidence', 0.5)
                calibrated_conf = self.calibrator.calibrate(raw_conf, symbol=symbol)
                decision['raw_confidence'] = raw_conf
                decision['confidence'] = calibrated_conf
            except Exception as e:
                logger.debug(f"[HYBRID AI] Calibration skipped: {e}")

        return decision

    def _try_active_engine(
        self,
        symbol: str,
        current_price: float,
        indicators: Dict,
        market_context: Dict,
        portfolio_state: Dict,
    ) -> Optional[Dict]:
        """Try active engine, retry-switch-back to Groq if cooldown elapsed, then fallback chain."""

        current_time = time.time()

        # If currently on local, try switching back to groq after cooldown
        if self.active_engine == 'local' and 'groq' in self.engines:
            if current_time - self.last_fallback_time > self.fallback_duration_threshold:
                logger.info("[HYBRID AI] Cooldown elapsed, attempting switch back to GROQ...")
                groq_decision = self._try_engine(
                    'groq', symbol, current_price, indicators, market_context, portfolio_state
                )
                if groq_decision:
                    self.active_engine = 'groq'
                    logger.info("[HYBRID AI] Successfully switched back to GROQ")
                    return groq_decision
                else:
                    logger.info("[HYBRID AI] GROQ still failing, keeping LOCAL")
                    self.last_fallback_time = current_time

        # Try active engine
        decision = self._try_engine(
            self.active_engine, symbol, current_price, indicators, market_context, portfolio_state
        )

        if decision:
            return decision

        # Fallback chain: deepseek > groq > local
        fallback_order = []
        for eng in ('deepseek', 'groq', 'local'):
            if eng != self.active_engine and eng in self.engines:
                fallback_order.append(eng)

        for engine_name in fallback_order:
            logger.info(f"[HYBRID AI] Falling back to {engine_name.upper()}")
            decision = self._try_engine(
                engine_name, symbol, current_price, indicators, market_context, portfolio_state
            )
            if decision:
                self.active_engine = engine_name
                self.last_fallback_time = time.time()
                logger.info(f"[HYBRID AI] Switched active engine to {engine_name.upper()}")
                return decision

        return None

    def _try_engine(
        self,
        engine_name: str,
        symbol: str,
        current_price: float,
        indicators: Dict,
        market_context: Dict,
        portfolio_state: Dict
    ) -> Optional[Dict]:
        """Try to get decision from specific engine"""

        if engine_name not in self.engines:
            return None

        try:
            engine = self.engines[engine_name]
            decision = engine.make_trading_decision(
                symbol=symbol,
                current_price=current_price,
                indicators=indicators,
                market_context=market_context,
                portfolio_state=portfolio_state
            )

            if decision:
                decision['ai_engine'] = engine_name
                return decision

        except Exception as e:
            logger.error(f"[HYBRID AI] {engine_name.upper()} failed: {e}")

        return None

    def evaluate_sell_signal(
        self,
        symbol: str,
        entry_price: float,
        current_price: float,
        indicators: Dict,
        hold_hours: float,
        side: str = 'BUY'
    ) -> Optional[Dict]:
        """Evaluate sell signal using active engine with fallback"""

        # Try active engine first
        if self.active_engine in self.engines and hasattr(self.engines[self.active_engine], 'evaluate_sell_signal'):
            try:
                decision = self.engines[self.active_engine].evaluate_sell_signal(
                    symbol, entry_price, current_price, indicators, hold_hours, side
                )
                if decision:
                    decision['ai_engine'] = self.active_engine
                    return decision
            except Exception as e:
                logger.error(f"[HYBRID AI] Sell eval failed with {self.active_engine}: {e}")

        # Fallback to LOCAL if active was not local
        if self.active_engine != 'local' and 'local' in self.engines:
            try:
                decision = self.engines['local'].evaluate_sell_signal(
                    symbol, entry_price, current_price, indicators, hold_hours, side
                )
                if decision:
                    decision['ai_engine'] = 'local'
                    return decision
            except Exception as e:
                logger.error(f"[HYBRID AI] Sell eval failed with LOCAL: {e}")

        # Hard fallback: simple profit/loss logic
        if side == 'BUY':
            profit_pct = ((current_price - entry_price) / entry_price) * 100
        else:  # SHORT
            profit_pct = ((entry_price - current_price) / entry_price) * 100

        if profit_pct > 5:
            return {
                'symbol': symbol,
                'action': 'SELL',
                'confidence': 0.9,
                'reasoning': f"Take profit: +{profit_pct:.2f}%",
                'profit_pct': profit_pct,
                'ai_engine': 'fallback'
            }
        elif profit_pct < -2:
            return {
                'symbol': symbol,
                'action': 'SELL',
                'confidence': 1.0,
                'reasoning': f"Stop loss: {profit_pct:.2f}%",
                'profit_pct': profit_pct,
                'ai_engine': 'fallback'
            }

        return {
            'symbol': symbol,
            'action': 'HOLD',
            'confidence': 0.5,
            'reasoning': f"Hold: {profit_pct:+.2f}%",
            'profit_pct': profit_pct,
            'ai_engine': 'fallback'
        }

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
        """Evaluate open position for smart exit using active engine"""
        if macro_context is None:
            macro_context = {}

        # Try active engine's evaluate_open_position
        active_eng = self.engines.get(self.active_engine)
        if active_eng and hasattr(active_eng, 'evaluate_open_position'):
            try:
                decision = active_eng.evaluate_open_position(
                    symbol, entry_price, current_price, indicators,
                    hold_time_minutes, macro_context, side
                )
                if decision:
                    decision['ai_engine'] = self.active_engine
                    return decision
            except Exception as e:
                logger.error(f"[HYBRID AI] evaluate_open_position failed ({self.active_engine}): {e}")

        # Fallback to other engines
        for eng_name, eng in self.engines.items():
            if eng_name == self.active_engine:
                continue
            if hasattr(eng, 'evaluate_open_position'):
                try:
                    decision = eng.evaluate_open_position(
                        symbol, entry_price, current_price, indicators,
                        hold_time_minutes, macro_context, side
                    )
                    if decision:
                        decision['ai_engine'] = eng_name
                        return decision
                except Exception as e:
                    logger.error(f"[HYBRID AI] evaluate_open_position fallback ({eng_name}): {e}")

        return None

    def record_outcome(self, symbol: str, raw_confidence: float, outcome_correct: bool):
        """Record signal outcome for confidence calibration"""
        if self.calibrator is not None:
            try:
                self.calibrator.record_outcome(
                    raw_confidence=raw_confidence,
                    outcome_correct=outcome_correct,
                    symbol=symbol
                )
            except Exception as e:
                logger.debug(f"[HYBRID AI] Calibration record skipped: {e}")

    def get_status(self) -> Dict:
        """Get hybrid AI status"""
        ds_status = None
        if 'deepseek' in self.engines:
            try:
                ds_status = self.engines['deepseek'].get_status()
            except Exception:
                pass

        return {
            'active_engine': self.active_engine,
            'available_engines': list(self.engines.keys()),
            'deepseek_available': 'deepseek' in self.engines,
            'deepseek_model': ds_status.get('model') if ds_status else None,
            'groq_available': GROQ_AVAILABLE,
            'local_available': 'local' in self.engines,
            'regime_detector': self.regime_detector is not None,
            'validation_engine': self.validation_engine is not None,
            'confidence_calibrator': self.calibrator is not None,
        }


# Test
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    print("=" * 80)
    print("HYBRID AI ENGINE TEST")
    print("=" * 80)

    hybrid = HybridAIEngine(preferred_engine="auto")

    status = hybrid.get_status()
    print("\nStatus:")
    for key, value in status.items():
        print(f"  {key}: {value}")

    print("\nTesting decision making...")
    decision = hybrid.make_trading_decision(
        symbol='BTC/USDT',
        current_price=84000.0,
        indicators={
            'rsi': 32,
            'sma_20': 85000,
            'sma_50': 82000,
            'price_change_24h_pct': -2.5
        },
        market_context={},
        portfolio_state={
            'balance_usd': 10000,
            'open_positions': 1,
            'max_positions': 3
        }
    )

    print("\nDecision:")
    if decision:
        print(f"  Engine: {decision.get('ai_engine', 'unknown').upper()}")
        print(f"  Action: {decision.get('action')}")
        print(f"  Confidence: {decision.get('confidence', 0):.1%}")
        print(f"  Regime: {decision.get('regime', 'N/A')}")
    else:
        print("  No decision made")
