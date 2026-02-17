"""
Claude AI Decision Engine
Anthropic Claude kullanarak trading kararları verir
"""

import os
from typing import Dict, Optional
import anthropic
from datetime import datetime
import json
import logging

logger = logging.getLogger(__name__)


class ClaudeDecisionEngine:
    """
    Claude AI kullanarak trading kararları veren motor
    Her karar için detaylı analiz ve açıklama sağlar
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
        Claude AI ile trading kararı al

        Args:
            symbol: Trading pair (e.g. 'BTC/USDT')
            current_price: Current market price
            indicators: Technical indicators (RSI, SMA, etc.)
            market_context: Overall market conditions
            portfolio_state: Current portfolio (balance, positions)

        Returns:
            {
                'action': 'BUY'/'SELL'/'HOLD',
                'confidence': float (0-1),
                'reasoning': str (detailed explanation),
                'position_size_pct': float (% of portfolio),
                'stop_loss': float (price level),
                'take_profit': float (price level),
                'risk_score': float (0-10)
            }
        """

        try:
            # Prepare prompt for Claude
            prompt = self._build_analysis_prompt(
                symbol, current_price, indicators, market_context, portfolio_state
            )

            # Call Claude API
            response = self.client.messages.create(
                model=self.model,
                max_tokens=1500,
                temperature=0.3,  # Lower temperature for more consistent decisions
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )

            # Parse response
            response_text = response.content[0].text

            # Extract JSON from response
            decision = self._parse_decision(response_text)

            if decision:
                # Add metadata
                decision['symbol'] = symbol
                decision['timestamp'] = datetime.now().isoformat()
                decision['model'] = self.model

                # Save to history
                self.decision_history.append(decision)

                logger.info(f"[AI DECISION] {symbol}: {decision['action']} (confidence: {decision['confidence']:.2%})")
                logger.info(f"[AI REASONING] {decision['reasoning'][:200]}...")

            return decision

        except Exception as e:
            logger.error(f"Error getting AI decision for {symbol}: {e}")
            return None

    def _build_analysis_prompt(
        self,
        symbol: str,
        current_price: float,
        indicators: Dict,
        market_context: Dict,
        portfolio_state: Dict
    ) -> str:
        """Build the analysis prompt for Claude"""

        prompt = f"""You are an expert cryptocurrency trading AI. Analyze the following market data and provide a trading decision.

**Symbol:** {symbol}
**Current Price:** ${current_price:,.2f}

**Technical Indicators:**
- RSI (14): {indicators.get('rsi', 'N/A')}
- SMA 20: ${indicators.get('sma_20', 0):,.2f}
- SMA 50: ${indicators.get('sma_50', 0):,.2f}
- 24h Price Change: {indicators.get('price_change_24h_pct', 0):+.2f}%
- Trend: {'UPTREND' if indicators.get('sma_20', 0) > indicators.get('sma_50', 0) else 'DOWNTREND'}

**Portfolio State:**
- Available Balance: ${portfolio_state.get('balance_usd', 0):,.2f}
- Open Positions: {portfolio_state.get('open_positions', 0)}/{portfolio_state.get('max_positions', 3)}
- Total Portfolio Value: ${portfolio_state.get('total_value', 0):,.2f}

**Market Context:**
- Bitcoin Price: ${market_context.get('btc_price', 0):,.2f}
- Market Sentiment: {market_context.get('sentiment', 'NEUTRAL')}

**Task:**
Analyze this data and provide a trading decision. Consider:
1. Technical indicators (RSI, moving averages, trends)
2. Risk management (position sizing, stop-loss, take-profit)
3. Portfolio allocation (don't over-concentrate)
4. Market conditions

**Response Format (JSON):**
{{
    "action": "BUY" | "SELL" | "HOLD",
    "confidence": 0.0-1.0,
    "reasoning": "Detailed explanation of your decision (2-3 sentences)",
    "position_size_pct": 5-15 (percentage of available balance, only for BUY),
    "stop_loss_pct": 1-5 (percentage below entry, only for BUY),
    "take_profit_pct": 3-10 (percentage above entry, only for BUY),
    "risk_score": 0-10 (0=very safe, 10=very risky)
}}

**Important Rules:**
- Only BUY if RSI < 40 (not overbought) and confidence > 0.6
- Only BUY if portfolio has available balance and open positions < max
- SELL if currently holding this position and (profit > 3% OR loss > 2% OR RSI > 70)
- Always set stop-loss and take-profit for BUY orders
- Position size should be 5-15% of available balance
- Higher risk_score = smaller position size

Provide only the JSON response, no additional text."""

        return prompt

    def _parse_decision(self, response_text: str) -> Optional[Dict]:
        """Parse Claude's response into a decision dict"""
        try:
            # Find JSON in response
            start = response_text.find('{')
            end = response_text.rfind('}') + 1

            if start == -1 or end == 0:
                logger.error("No JSON found in Claude response")
                return None

            json_str = response_text[start:end]
            decision = json.loads(json_str)

            # Validate decision
            required_fields = ['action', 'confidence', 'reasoning']
            if not all(field in decision for field in required_fields):
                logger.error(f"Missing required fields in decision: {decision}")
                return None

            # Ensure confidence is float
            decision['confidence'] = float(decision.get('confidence', 0))

            # Set defaults
            decision.setdefault('position_size_pct', 10.0)
            decision.setdefault('stop_loss_pct', 2.0)
            decision.setdefault('take_profit_pct', 5.0)
            decision.setdefault('risk_score', 5.0)

            return decision

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON from Claude response: {e}")
            logger.error(f"Response: {response_text[:500]}")
            return None
        except Exception as e:
            logger.error(f"Error parsing decision: {e}")
            return None

    def get_market_summary(self, trades_completed: int, win_rate: float, total_pnl_pct: float) -> str:
        """
        Get AI analysis of trading performance
        """
        try:
            prompt = f"""Analyze this trading performance and provide insights:

**Trading Statistics:**
- Completed Trades: {trades_completed}
- Win Rate: {win_rate:.1%}
- Total PnL: {total_pnl_pct:+.2f}%

Provide a brief analysis (2-3 sentences) of the performance and suggestions for improvement."""

            response = self.client.messages.create(
                model=self.model,
                max_tokens=300,
                messages=[{"role": "user", "content": prompt}]
            )

            return response.content[0].text

        except Exception as e:
            logger.error(f"Error getting market summary: {e}")
            return "Unable to generate market summary"


# Test the engine
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    engine = ClaudeDecisionEngine()

    # Test decision
    decision = engine.make_trading_decision(
        symbol='BTC/USDT',
        current_price=84000.0,
        indicators={
            'rsi': 35.2,
            'sma_20': 85000.0,
            'sma_50': 82000.0,
            'price_change_24h_pct': -2.5
        },
        market_context={
            'btc_price': 84000.0,
            'sentiment': 'NEUTRAL'
        },
        portfolio_state={
            'balance_usd': 10000.0,
            'open_positions': 1,
            'max_positions': 3,
            'total_value': 10000.0
        }
    )

    print("\n" + "="*80)
    print("AI DECISION:")
    print("="*80)
    print(json.dumps(decision, indent=2))
