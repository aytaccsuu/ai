"""
Hybrid AI Engine
Groq (ÜCRETSIZ) + Local AI - Otomatik fallback
"""

import os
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


class HybridAIEngine:
    """
    Hibrit AI Engine - ÜCRETSIZ
    Öncelik sırası: Groq (ÜCRETSIZ) > Local
    Biri çalışmazsa otomatik diğerine geçer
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
        self.fallback_duration_threshold = 300  # 5 minutes in seconds

        # Initialize available engines
        self._initialize_engines()

    def _initialize_engines(self):
        """Initialize all available AI engines"""

        # Local AI (always available)
        try:
            self.engines['local'] = LocalAIDecisionEngine()
            logger.info("[HYBRID AI] Local AI engine loaded")
        except Exception as e:
            logger.error(f"Failed to load Local AI: {e}")

        # Groq AI (DISABLED FOR EXCLUSIVE LOCAL MODE)
        # if GROQ_AVAILABLE:
        #     try:
        #         self.engines['groq'] = GroqDecisionEngine()
        #         logger.info("[HYBRID AI] Groq AI engine loaded (ÜCRETSIZ)")
        #     except Exception as e:
        #         logger.warning(f"Groq AI not available: {e}")

        # Set active engine based on preference
        if self.preferred_engine == "auto":
            # Auto: Groq > Local
            if 'groq' in self.engines:
                self.active_engine = 'groq'
            else:
                self.active_engine = 'local'
        elif self.preferred_engine in self.engines:
            self.active_engine = self.preferred_engine
        else:
            self.active_engine = 'local'  # Fallback to local

        logger.info(f"[HYBRID AI] Active engine: {self.active_engine.upper()}")
        logger.info(f"[HYBRID AI] Available engines: {list(self.engines.keys())}")

    def make_trading_decision(
        self,
        symbol: str,
        current_price: float,
        indicators: Dict,
        market_context: Dict,
        portfolio_state: Dict
    ) -> Optional[Dict]:
        """
        Make trading decision with automatic fallback
        """

        # Try active engine first
        decision = self._try_engine(
            self.active_engine,
            symbol,
            current_price,
            indicators,
            market_context,
            portfolio_state
        )

        # RETRY LOGIC: If we are in local fallback, try switching back to groq after some time
        import time
        current_time = time.time()
        
        if self.active_engine == 'local' and 'groq' in self.engines:
            if current_time - self.last_fallback_time > self.fallback_duration_threshold:
                logger.info(f"[HYBRID AI] Cooldown over, attempting to switch back to GROQ...")
                groq_decision = self._try_engine(
                    'groq',
                    symbol,
                    current_price,
                    indicators,
                    market_context,
                    portfolio_state
                )
                if groq_decision:
                    self.active_engine = 'groq'
                    logger.info("[HYBRID AI] Successfully switched back to GROQ")
                    return groq_decision
                else:
                    logger.info("[HYBRID AI] GROQ still failed, maintaining LOCAL fallback")
                    self.last_fallback_time = current_time # Reset cooldown

        if decision:
            return decision

        # Fallback chain: try other engines
        fallback_order = []

        if self.active_engine != 'groq' and 'groq' in self.engines:
            fallback_order.append('groq')
        if self.active_engine != 'local' and 'local' in self.engines:
            fallback_order.append('local')

        for engine_name in fallback_order:
            logger.info(f"[HYBRID AI] Falling back to {engine_name.upper()}")
            decision = self._try_engine(
                engine_name,
                symbol,
                current_price,
                indicators,
                market_context,
                portfolio_state
            )

            if decision:
                # Update active engine to the working one
                self.active_engine = engine_name
                import time
                self.last_fallback_time = time.time()
                logger.info(f"[HYBRID AI] Switched active engine to {engine_name.upper()}")
                return decision

        logger.error("[HYBRID AI] All engines failed!")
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
        """Evaluate sell signal using active engine"""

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

        # Fallback: simple sell logic
        if side == 'BUY':
            profit_pct = ((current_price - entry_price) / entry_price) * 100
        else: # SHORT
            profit_pct = ((entry_price - current_price) / entry_price) * 100

        if profit_pct > 5:
            return {
                'symbol': symbol,
                'action': 'SELL',
                'confidence': 0.9,
                'reasoning': f"Take profit: +{profit_pct:.2f}%",
                'profit_pct': profit_pct
            }
        elif profit_pct < -2:
            return {
                'symbol': symbol,
                'action': 'SELL',
                'confidence': 1.0,
                'reasoning': f"Stop loss: {profit_pct:.2f}%",
                'profit_pct': profit_pct
            }

        return {
            'symbol': symbol,
            'action': 'HOLD',
            'confidence': 0.5,
            'reasoning': f"Hold: {profit_pct:+.2f}%",
            'profit_pct': profit_pct
        }

    def get_status(self) -> Dict:
        """Get hybrid AI status"""
        return {
            'active_engine': self.active_engine,
            'available_engines': list(self.engines.keys()),
            'groq_available': GROQ_AVAILABLE,
            'local_available': 'local' in self.engines
        }


# Test
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    print("="*80)
    print("HYBRID AI ENGINE TEST")
    print("="*80)

    # Test with auto mode
    hybrid = HybridAIEngine(preferred_engine="auto")

    status = hybrid.get_status()
    print("\nStatus:")
    for key, value in status.items():
        print(f"  {key}: {value}")

    # Test decision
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
        print(f"  Action: {decision['action']}")
        print(f"  Confidence: {decision['confidence']:.1%}")
        print(f"  Reasoning: {decision['reasoning']}")
    else:
        print("  No decision made")
