"""
AI Decision Model
Makes final trading decisions using AI/ML models
"""

import os
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
import logging
import json

# Optional AI clients
try:
    import anthropic
except ImportError:
    anthropic = None

try:
    import openai
except ImportError:
    openai = None

logger = logging.getLogger(__name__)


@dataclass
class TradeDecision:
    """AI trading decision"""
    action: str  # 'OPEN_LONG', 'OPEN_SHORT', 'CLOSE_POSITION', 'HOLD'
    symbol: str
    confidence: float  # 0-1
    entry_price_min: Optional[float]
    entry_price_max: Optional[float]
    stop_loss: Optional[float]
    take_profit_1: Optional[float]
    take_profit_2: Optional[float]
    position_size_pct: float  # Percentage of capital
    reasoning: str
    risk_reward_ratio: Optional[float]
    timestamp: datetime


class AIDecisionEngine:
    """
    AI-powered decision engine using Claude/GPT
    """

    def __init__(self, config: Dict):
        self.config = config
        self.model_type = config.get('model_type', 'claude')  # 'claude' or 'gpt'

        # Initialize AI clients
        self.anthropic_client = None
        self.openai_client = None

        if anthropic and os.getenv('ANTHROPIC_API_KEY'):
            self.anthropic_client = anthropic.Anthropic(
                api_key=os.getenv('ANTHROPIC_API_KEY')
            )

        if openai and os.getenv('OPENAI_API_KEY'):
            self.openai_client = openai.OpenAI(
                api_key=os.getenv('OPENAI_API_KEY')
            )

        self.min_confidence = config.get('min_confidence_threshold', 0.70)
        self.conservative_mode = config.get('conservative_mode', True)

    def make_decision(
        self,
        symbol: str,
        fused_signal: Dict,
        market_data: Dict,
        current_positions: List[Dict] = None
    ) -> TradeDecision:
        """
        Make AI-powered trading decision

        Args:
            symbol: Trading pair (e.g., 'BTC/USDT')
            fused_signal: Combined signal from all sources
            market_data: Current market data and indicators
            current_positions: List of open positions

        Returns:
            TradeDecision object
        """
        # Build context for AI
        context = self._build_context(
            symbol,
            fused_signal,
            market_data,
            current_positions
        )

        # Get AI decision
        if self.model_type == 'claude' and self.anthropic_client:
            decision = self._get_claude_decision(context)
        elif self.model_type == 'gpt' and self.openai_client:
            decision = self._get_gpt_decision(context)
        else:
            # Fallback to rule-based decision
            logger.warning("No AI client available, using rule-based decision")
            decision = self._get_rule_based_decision(context)

        # Validate decision
        decision = self._validate_decision(decision, market_data)

        return decision

    def _build_context(
        self,
        symbol: str,
        fused_signal: Dict,
        market_data: Dict,
        current_positions: Optional[List[Dict]]
    ) -> Dict:
        """Build context for AI decision making"""
        return {
            'symbol': symbol,
            'current_price': market_data.get('current_price'),
            'fused_signal': {
                'signal': fused_signal.get('final_signal'),
                'confidence': fused_signal.get('confidence'),
                'technical_signal': fused_signal.get('technical_signal'),
                'news_signal': fused_signal.get('news_signal'),
                'onchain_signal': fused_signal.get('onchain_signal'),
                'reasoning': fused_signal.get('reasoning')
            },
            'technical_indicators': {
                'rsi': market_data.get('rsi'),
                'macd_diff': market_data.get('macd_diff'),
                'atr_pct': market_data.get('atr_pct'),
                'trend': market_data.get('trend')
            },
            'support_resistance': market_data.get('support_resistance', {}),
            'volatility': market_data.get('volatility', 'normal'),
            'current_positions': len(current_positions) if current_positions else 0,
            'has_open_position': any(
                p.get('symbol') == symbol for p in (current_positions or [])
            )
        }

    def _get_claude_decision(self, context: Dict) -> TradeDecision:
        """Get decision from Claude AI"""
        prompt = self._create_trading_prompt(context)

        try:
            message = self.anthropic_client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=1024,
                messages=[{
                    "role": "user",
                    "content": prompt
                }]
            )

            response_text = message.content[0].text

            # Parse AI response
            decision = self._parse_ai_response(response_text, context)

            logger.info(f"Claude decision: {decision.action} (confidence: {decision.confidence:.2f})")

            return decision

        except Exception as e:
            logger.error(f"Error getting Claude decision: {e}")
            return self._get_rule_based_decision(context)

    def _get_gpt_decision(self, context: Dict) -> TradeDecision:
        """Get decision from GPT"""
        prompt = self._create_trading_prompt(context)

        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-4-turbo-preview",
                messages=[{
                    "role": "system",
                    "content": "You are an expert crypto trading AI. Analyze the market data and make conservative trading decisions."
                }, {
                    "role": "user",
                    "content": prompt
                }],
                temperature=0.3
            )

            response_text = response.choices[0].message.content

            # Parse AI response
            decision = self._parse_ai_response(response_text, context)

            logger.info(f"GPT decision: {decision.action} (confidence: {decision.confidence:.2f})")

            return decision

        except Exception as e:
            logger.error(f"Error getting GPT decision: {e}")
            return self._get_rule_based_decision(context)

    def _create_trading_prompt(self, context: Dict) -> str:
        """Create prompt for AI model"""
        return f"""You are a professional crypto trading AI. Analyze the following market data and make a trading decision.

**Symbol:** {context['symbol']}
**Current Price:** ${context['current_price']:.2f}

**Fused Signal:**
- Overall Signal: {context['fused_signal']['signal']}
- Confidence: {context['fused_signal']['confidence']:.2f}
- Technical: {context['fused_signal']['technical_signal']}
- News: {context['fused_signal']['news_signal']}
- On-chain: {context['fused_signal']['onchain_signal']}
- Reasoning: {context['fused_signal']['reasoning']}

**Technical Indicators:**
- RSI: {context['technical_indicators'].get('rsi', 'N/A')}
- MACD Diff: {context['technical_indicators'].get('macd_diff', 'N/A')}
- ATR %: {context['technical_indicators'].get('atr_pct', 'N/A')}
- Trend: {context['technical_indicators'].get('trend', 'N/A')}

**Support/Resistance:**
{json.dumps(context.get('support_resistance', {}), indent=2)}

**Current Positions:** {context['current_positions']}
**Has Open Position for {context['symbol']}:** {context['has_open_position']}

**Instructions:**
1. Analyze all the data conservatively
2. If confidence < 70%, recommend HOLD
3. If volatility is extreme, recommend HOLD
4. Always set stop-loss and take-profit levels
5. Recommend position size based on confidence and risk

**Respond in this exact JSON format:**
{{
    "action": "OPEN_LONG" | "OPEN_SHORT" | "HOLD" | "CLOSE_POSITION",
    "confidence": 0.0-1.0,
    "entry_price_min": price or null,
    "entry_price_max": price or null,
    "stop_loss": price or null,
    "take_profit_1": price or null,
    "take_profit_2": price or null,
    "position_size_pct": 1-10,
    "reasoning": "Brief explanation of decision",
    "risk_reward_ratio": ratio or null
}}

Be conservative. Capital preservation is priority #1."""

    def _parse_ai_response(self, response: str, context: Dict) -> TradeDecision:
        """Parse AI response and create TradeDecision"""
        try:
            # Extract JSON from response
            start_idx = response.find('{')
            end_idx = response.rfind('}') + 1

            if start_idx >= 0 and end_idx > start_idx:
                json_str = response[start_idx:end_idx]
                data = json.loads(json_str)

                return TradeDecision(
                    action=data.get('action', 'HOLD'),
                    symbol=context['symbol'],
                    confidence=float(data.get('confidence', 0)),
                    entry_price_min=data.get('entry_price_min'),
                    entry_price_max=data.get('entry_price_max'),
                    stop_loss=data.get('stop_loss'),
                    take_profit_1=data.get('take_profit_1'),
                    take_profit_2=data.get('take_profit_2'),
                    position_size_pct=float(data.get('position_size_pct', 5)),
                    reasoning=data.get('reasoning', 'AI decision'),
                    risk_reward_ratio=data.get('risk_reward_ratio'),
                    timestamp=datetime.now()
                )

        except Exception as e:
            logger.error(f"Error parsing AI response: {e}")

        # Fallback
        return self._get_rule_based_decision(context)

    def _get_rule_based_decision(self, context: Dict) -> TradeDecision:
        """Fallback rule-based decision (no AI)"""
        signal = context['fused_signal']['signal']
        confidence = context['fused_signal']['confidence']
        current_price = context['current_price']

        # Conservative rules
        if confidence < self.min_confidence:
            action = 'HOLD'
            reasoning = f"Confidence {confidence:.2f} below threshold {self.min_confidence}"

        elif signal == 'BUY' and not context['has_open_position']:
            action = 'OPEN_LONG'
            reasoning = f"BUY signal with {confidence:.2f} confidence"

        elif signal == 'SELL' and context['has_open_position']:
            action = 'CLOSE_POSITION'
            reasoning = f"SELL signal, closing position"

        else:
            action = 'HOLD'
            reasoning = "No clear signal or position already open"

        # Calculate stop-loss and take-profit
        atr_pct = context['technical_indicators'].get('atr_pct', 2.0)

        if action == 'OPEN_LONG':
            stop_loss = current_price * (1 - (atr_pct / 100) * 1.5)
            take_profit_1 = current_price * (1 + (atr_pct / 100) * 2)
            take_profit_2 = current_price * (1 + (atr_pct / 100) * 3)
            risk_reward = 2.0
        else:
            stop_loss = None
            take_profit_1 = None
            take_profit_2 = None
            risk_reward = None

        return TradeDecision(
            action=action,
            symbol=context['symbol'],
            confidence=confidence,
            entry_price_min=current_price * 0.995 if action == 'OPEN_LONG' else None,
            entry_price_max=current_price * 1.005 if action == 'OPEN_LONG' else None,
            stop_loss=stop_loss,
            take_profit_1=take_profit_1,
            take_profit_2=take_profit_2,
            position_size_pct=5.0,
            reasoning=reasoning,
            risk_reward_ratio=risk_reward,
            timestamp=datetime.now()
        )

    def _validate_decision(self, decision: TradeDecision, market_data: Dict) -> TradeDecision:
        """Validate and sanitize decision"""
        # Force HOLD if confidence too low
        if decision.confidence < self.min_confidence:
            logger.info(f"Forcing HOLD due to low confidence: {decision.confidence:.2f}")
            decision.action = 'HOLD'

        # Force HOLD if extreme volatility
        atr_pct = market_data.get('atr_pct', 0)
        if atr_pct > 10.0:  # Extreme volatility
            logger.warning(f"Forcing HOLD due to extreme volatility: {atr_pct:.2f}%")
            decision.action = 'HOLD'

        # Ensure stop-loss is set for LONG positions
        if decision.action == 'OPEN_LONG' and decision.stop_loss is None:
            current_price = market_data.get('current_price', 0)
            decision.stop_loss = current_price * 0.98  # 2% stop-loss
            logger.warning("No stop-loss provided, setting default 2%")

        # Cap position size
        if decision.position_size_pct > 10:
            logger.warning(f"Capping position size from {decision.position_size_pct}% to 10%")
            decision.position_size_pct = 10.0

        return decision


# Example usage
if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv()

    config = {
        'model_type': 'claude',
        'min_confidence_threshold': 0.70,
        'conservative_mode': True
    }

    engine = AIDecisionEngine(config)

    # Example context
    fused_signal = {
        'final_signal': 'BUY',
        'confidence': 0.75,
        'technical_signal': 'BUY',
        'news_signal': 'NEUTRAL',
        'onchain_signal': 'BULLISH',
        'reasoning': 'Technical indicators bullish, on-chain accumulation'
    }

    market_data = {
        'current_price': 42500,
        'rsi': 45,
        'macd_diff': 0.5,
        'atr_pct': 2.5,
        'trend': 'uptrend',
        'support_resistance': {
            'support': 41800,
            'resistance': 43200
        }
    }

    decision = engine.make_decision('BTC/USDT', fused_signal, market_data)

    print(f"Action: {decision.action}")
    print(f"Confidence: {decision.confidence:.2f}")
    print(f"Stop Loss: ${decision.stop_loss:.2f}" if decision.stop_loss else "No SL")
    print(f"Take Profit 1: ${decision.take_profit_1:.2f}" if decision.take_profit_1 else "No TP1")
    print(f"Reasoning: {decision.reasoning}")
