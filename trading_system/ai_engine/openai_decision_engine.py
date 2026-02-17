"""
OpenAI GPT Decision Engine (Yedek AI)
Claude kredit biterse otomatik OpenAI'ye geçer
"""

import os
from typing import Dict, Optional
from datetime import datetime
import json
import logging

logger = logging.getLogger(__name__)

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logger.warning("OpenAI library not installed. Install with: pip install openai")


class OpenAIDecisionEngine:
    """
    OpenAI GPT kullanarak trading kararları verir
    Claude'a alternatif yedek AI
    """

    def __init__(self):
        if not OPENAI_AVAILABLE:
            raise ImportError("OpenAI library not available")

        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            raise ValueError("OPENAI_API_KEY not found in environment")

        self.client = OpenAI(api_key=api_key)
        self.model = "gpt-4-turbo-preview"  # En iyi model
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
        OpenAI GPT ile trading kararı al
        """

        try:
            # Prompt hazırla
            prompt = self._build_analysis_prompt(
                symbol, current_price, indicators, market_context, portfolio_state
            )

            # OpenAI API çağrısı
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert cryptocurrency trading AI. Analyze market data and provide clear trading decisions in JSON format."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=1000,
                response_format={"type": "json_object"}
            )

            # Response parse et
            response_text = response.choices[0].message.content

            decision = json.loads(response_text)

            if decision:
                decision['symbol'] = symbol
                decision['timestamp'] = datetime.now().isoformat()
                decision['model'] = self.model

                self.decision_history.append(decision)

                logger.info(f"[OPENAI] {symbol}: {decision['action']} (confidence: {decision['confidence']:.2%})")
                logger.info(f"[REASONING] {decision['reasoning'][:200]}...")

            return decision

        except Exception as e:
            logger.error(f"OpenAI decision error for {symbol}: {e}")
            return None

    def _build_analysis_prompt(
        self,
        symbol: str,
        current_price: float,
        indicators: Dict,
        market_context: Dict,
        portfolio_state: Dict
    ) -> str:
        """Build analysis prompt"""

        return f"""Analyze this cryptocurrency and provide a trading decision.

**Symbol:** {symbol}
**Current Price:** ${current_price:,.2f}

**Technical Indicators:**
- RSI (14): {indicators.get('rsi', 'N/A')}
- SMA 20: ${indicators.get('sma_20', 0):,.2f}
- SMA 50: ${indicators.get('sma_50', 0):,.2f}
- 24h Change: {indicators.get('price_change_24h_pct', 0):+.2f}%
- Trend: {'UP' if indicators.get('sma_20', 0) > indicators.get('sma_50', 0) else 'DOWN'}

**Portfolio:**
- Balance: ${portfolio_state.get('balance_usd', 0):,.2f}
- Open Positions: {portfolio_state.get('open_positions', 0)}/{portfolio_state.get('max_positions', 3)}

**Decision Rules:**
- BUY if: RSI < 40, trend is up, confidence > 0.6
- SELL if: holding position and (profit > 3% OR loss > 2% OR RSI > 70)
- Position size: 8-15% of balance
- Always set stop-loss (2-4%) and take-profit (5-10%)

Respond in JSON format:
{{
    "action": "BUY" | "SELL" | "HOLD",
    "confidence": 0.0-1.0,
    "reasoning": "Brief explanation",
    "position_size_pct": 8-15,
    "stop_loss_pct": 2-4,
    "take_profit_pct": 5-10,
    "risk_score": 0-10
}}"""

    def get_market_summary(self, trades: int, win_rate: float, pnl: float) -> str:
        """Get performance analysis"""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{
                    "role": "user",
                    "content": f"Analyze trading performance: {trades} trades, {win_rate:.1%} win rate, {pnl:+.2f}% PnL. Provide brief insights."
                }],
                temperature=0.7,
                max_tokens=200
            )

            return response.choices[0].message.content

        except Exception as e:
            logger.error(f"OpenAI summary error: {e}")
            return "Unable to generate summary"


# Test
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    if not OPENAI_AVAILABLE:
        print("OpenAI library not installed. Install with:")
        print("pip install openai")
        exit(1)

    try:
        engine = OpenAIDecisionEngine()

        decision = engine.make_trading_decision(
            symbol='BTC/USDT',
            current_price=84000.0,
            indicators={
                'rsi': 35.2,
                'sma_20': 85000.0,
                'sma_50': 82000.0,
                'price_change_24h_pct': -2.5
            },
            market_context={},
            portfolio_state={
                'balance_usd': 10000.0,
                'open_positions': 1,
                'max_positions': 3
            }
        )

        print("\n" + "="*80)
        print("OPENAI DECISION:")
        print("="*80)
        print(json.dumps(decision, indent=2))

    except Exception as e:
        print(f"Error: {e}")
