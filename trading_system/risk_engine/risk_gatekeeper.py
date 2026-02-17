"""
Risk Gatekeeper - FINAL AUTHORITY
This module has veto power over ALL trading decisions
NO component can bypass this
"""

import yaml
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


@dataclass
class RiskCheckResult:
    """Result of risk check"""
    approved: bool
    reason: str
    modified_position_size: Optional[float] = None
    risk_score: float = 0.0  # 0-1, higher = riskier


class RiskGatekeeper:
    """
    FINAL AUTHORITY for all trading decisions
    Can VETO any trade for any reason
    """

    def __init__(self, config_path: str, capital: float):
        """
        Args:
            config_path: Path to risk_rules.yaml
            capital: Total trading capital in USD
        """
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)

        self.capital = capital
        self.initial_capital = capital

        # Track state
        self.daily_pnl = 0.0
        self.daily_pnl_reset_time = datetime.now().replace(hour=0, minute=0, second=0)
        self.consecutive_losses = 0
        self.last_loss_time = None

        # Emergency state
        self.is_emergency_shutdown = False
        self.emergency_reason = None

        # Trade history (for tracking)
        self.trade_history = []

        logger.info(f"Risk Gatekeeper initialized with ${capital:,.2f} capital")

    def approve_trade(
        self,
        decision: Dict,
        current_positions: List[Dict],
        market_data: Dict
    ) -> RiskCheckResult:
        """
        FINAL APPROVAL for trade
        Checks ALL risk rules

        Returns:
            RiskCheckResult with approval status
        """
        # Check if emergency shutdown active
        if self.is_emergency_shutdown:
            return RiskCheckResult(
                approved=False,
                reason=f"EMERGENCY SHUTDOWN ACTIVE: {self.emergency_reason}",
                risk_score=1.0
            )

        # Reset daily PnL if new day
        self._check_daily_reset()

        # Run all risk checks
        checks = [
            self._check_daily_loss_limit(),
            self._check_total_drawdown(),
            self._check_max_positions(current_positions),
            self._check_position_limits(decision, current_positions),
            self._check_exposure_limits(decision, current_positions),
            self._check_correlation_limits(decision, current_positions),
            self._check_volatility_limits(market_data),
            self._check_loss_streak(),
            self._check_mandatory_stop_loss(decision),
            self._check_risk_reward_ratio(decision)
        ]

        # If ANY check fails, VETO the trade
        for check in checks:
            if not check.approved:
                logger.warning(f"TRADE VETOED: {check.reason}")
                return check

        # All checks passed, but may modify position size
        modified_size = self._calculate_position_size(decision, current_positions, market_data)

        logger.info(f"Trade APPROVED with position size: {modified_size:.2f}%")

        return RiskCheckResult(
            approved=True,
            reason="All risk checks passed",
            modified_position_size=modified_size,
            risk_score=self._calculate_risk_score(decision, market_data)
        )

    def _check_daily_loss_limit(self) -> RiskCheckResult:
        """Check if daily loss limit exceeded"""
        max_daily_loss = self.config['capital_preservation']['max_daily_loss_pct'] / 100
        daily_loss_limit = self.capital * max_daily_loss

        if abs(self.daily_pnl) >= daily_loss_limit and self.daily_pnl < 0:
            self._trigger_emergency_shutdown(
                f"Daily loss limit exceeded: ${abs(self.daily_pnl):,.2f} >= ${daily_loss_limit:,.2f}"
            )
            return RiskCheckResult(
                approved=False,
                reason=f"Daily loss limit hit: {abs(self.daily_pnl)/self.capital*100:.2f}%",
                risk_score=1.0
            )

        return RiskCheckResult(approved=True, reason="Daily loss within limits")

    def _check_total_drawdown(self) -> RiskCheckResult:
        """Check total drawdown from initial capital"""
        max_drawdown_pct = self.config['capital_preservation']['max_total_drawdown_pct'] / 100
        current_drawdown = (self.initial_capital - self.capital) / self.initial_capital

        if current_drawdown >= max_drawdown_pct:
            self._trigger_emergency_shutdown(
                f"Total drawdown limit exceeded: {current_drawdown*100:.2f}%"
            )
            return RiskCheckResult(
                approved=False,
                reason=f"Max drawdown exceeded: {current_drawdown*100:.2f}%",
                risk_score=1.0
            )

        return RiskCheckResult(approved=True, reason="Drawdown within limits")

    def _check_max_positions(self, current_positions: List[Dict]) -> RiskCheckResult:
        """Check maximum number of open positions"""
        max_positions = self.config['position_management']['max_open_positions']

        if len(current_positions) >= max_positions:
            return RiskCheckResult(
                approved=False,
                reason=f"Max positions reached: {len(current_positions)}/{max_positions}",
                risk_score=0.8
            )

        return RiskCheckResult(approved=True, reason="Position count OK")

    def _check_position_limits(
        self,
        decision: Dict,
        current_positions: List[Dict]
    ) -> RiskCheckResult:
        """Check per-symbol position limits"""
        symbol = decision.get('symbol')
        max_per_symbol = self.config['position_management']['max_positions_per_symbol']

        symbol_positions = [p for p in current_positions if p.get('symbol') == symbol]

        if len(symbol_positions) >= max_per_symbol:
            return RiskCheckResult(
                approved=False,
                reason=f"Max positions for {symbol} reached: {len(symbol_positions)}/{max_per_symbol}",
                risk_score=0.7
            )

        return RiskCheckResult(approved=True, reason="Per-symbol limits OK")

    def _check_exposure_limits(
        self,
        decision: Dict,
        current_positions: List[Dict]
    ) -> RiskCheckResult:
        """Check total capital exposure"""
        max_exposure_pct = self.config['position_management']['max_total_exposure_pct'] / 100

        # Calculate current exposure
        current_exposure = sum(p.get('size_usd', 0) for p in current_positions)

        # Calculate new position size
        proposed_size_pct = decision.get('position_size_pct', 0) / 100
        proposed_size_usd = self.capital * proposed_size_pct

        total_exposure = current_exposure + proposed_size_usd
        total_exposure_pct = total_exposure / self.capital

        if total_exposure_pct > max_exposure_pct:
            return RiskCheckResult(
                approved=False,
                reason=f"Total exposure limit exceeded: {total_exposure_pct*100:.1f}% > {max_exposure_pct*100:.1f}%",
                risk_score=0.9
            )

        return RiskCheckResult(approved=True, reason="Exposure within limits")

    def _check_correlation_limits(
        self,
        decision: Dict,
        current_positions: List[Dict]
    ) -> RiskCheckResult:
        """Check correlation and diversification"""
        max_correlated = self.config['correlation_limits']['max_correlated_positions']

        # Count same-direction positions
        proposed_direction = 'LONG' if 'LONG' in decision.get('action', '') else 'SHORT'

        same_direction_count = sum(
            1 for p in current_positions
            if p.get('direction') == proposed_direction
        )

        if same_direction_count >= max_correlated:
            return RiskCheckResult(
                approved=False,
                reason=f"Too many correlated {proposed_direction} positions: {same_direction_count}/{max_correlated}",
                risk_score=0.8
            )

        return RiskCheckResult(approved=True, reason="Correlation limits OK")

    def _check_volatility_limits(self, market_data: Dict) -> RiskCheckResult:
        """Check if volatility is too extreme"""
        extreme_threshold = self.config['volatility_management']['extreme_volatility_threshold']
        allow_extreme = self.config['volatility_management']['extreme_volatility_trade_allowed']

        atr_pct = market_data.get('atr_pct', 0) / 100

        if atr_pct >= extreme_threshold and not allow_extreme:
            return RiskCheckResult(
                approved=False,
                reason=f"Extreme volatility detected: {atr_pct*100:.2f}% (limit: {extreme_threshold*100:.2f}%)",
                risk_score=0.9
            )

        return RiskCheckResult(approved=True, reason="Volatility acceptable")

    def _check_loss_streak(self) -> RiskCheckResult:
        """Check for consecutive losses"""
        max_streak = self.config['loss_streak_protection']['max_consecutive_losses']

        if self.consecutive_losses >= max_streak:
            # Check if pause duration has passed
            pause_duration = self.config['loss_streak_protection']['pause_duration_minutes']

            if self.last_loss_time:
                time_since_loss = (datetime.now() - self.last_loss_time).total_seconds() / 60

                if time_since_loss < pause_duration:
                    return RiskCheckResult(
                        approved=False,
                        reason=f"Loss streak pause active: {self.consecutive_losses} losses, "
                               f"{pause_duration - time_since_loss:.0f}min remaining",
                        risk_score=0.9
                    )

        return RiskCheckResult(approved=True, reason="Loss streak OK")

    def _check_mandatory_stop_loss(self, decision: Dict) -> RiskCheckResult:
        """Verify stop-loss is set"""
        if self.config['sl_tp_management']['stop_loss_mandatory']:
            if decision.get('action') in ['OPEN_LONG', 'OPEN_SHORT']:
                if decision.get('stop_loss') is None:
                    return RiskCheckResult(
                        approved=False,
                        reason="MANDATORY: Stop-loss not set",
                        risk_score=1.0
                    )

                # Check stop-loss distance
                entry_price = decision.get('entry_price_max', 0)
                stop_loss = decision.get('stop_loss', 0)

                if entry_price > 0 and stop_loss > 0:
                    sl_distance_pct = abs((entry_price - stop_loss) / entry_price) * 100

                    min_sl = self.config['sl_tp_management']['min_stop_loss_pct']
                    max_sl = self.config['sl_tp_management']['max_stop_loss_pct']

                    if sl_distance_pct < min_sl:
                        return RiskCheckResult(
                            approved=False,
                            reason=f"Stop-loss too tight: {sl_distance_pct:.2f}% < {min_sl}%",
                            risk_score=0.8
                        )

                    if sl_distance_pct > max_sl:
                        return RiskCheckResult(
                            approved=False,
                            reason=f"Stop-loss too wide: {sl_distance_pct:.2f}% > {max_sl}%",
                            risk_score=0.8
                        )

        return RiskCheckResult(approved=True, reason="Stop-loss valid")

    def _check_risk_reward_ratio(self, decision: Dict) -> RiskCheckResult:
        """Check minimum risk/reward ratio"""
        min_ratio = self.config['sl_tp_management']['min_tp1_ratio']

        risk_reward = decision.get('risk_reward_ratio')

        if risk_reward and risk_reward < min_ratio:
            return RiskCheckResult(
                approved=False,
                reason=f"Risk/reward too low: {risk_reward:.2f} < {min_ratio}",
                risk_score=0.7
            )

        return RiskCheckResult(approved=True, reason="Risk/reward acceptable")

    def _calculate_position_size(
        self,
        decision: Dict,
        current_positions: List[Dict],
        market_data: Dict
    ) -> float:
        """
        Calculate actual position size based on:
        - Confidence
        - Volatility
        - Current exposure
        - Loss streak
        """
        base_size = decision.get('position_size_pct', 5.0)
        max_size = self.config['position_management']['max_position_size_pct']

        # Start with min of base size and max size
        size = min(base_size, max_size)

        # Reduce for high volatility
        high_vol_threshold = self.config['volatility_management']['high_volatility_threshold']
        atr_pct = market_data.get('atr_pct', 0) / 100

        if atr_pct >= high_vol_threshold:
            multiplier = self.config['volatility_management']['high_volatility_position_multiplier']
            size *= multiplier
            logger.info(f"Position size reduced due to high volatility: {size:.2f}%")

        # Reduce after losses
        if self.consecutive_losses >= self.config['loss_streak_protection']['reduce_after_losses']:
            multiplier = self.config['loss_streak_protection']['reduction_multiplier']
            size *= multiplier
            logger.info(f"Position size reduced due to loss streak: {size:.2f}%")

        # Reduce based on confidence
        confidence = decision.get('confidence', 0.7)
        if confidence < 0.75:
            size *= confidence / 0.75
            logger.info(f"Position size reduced due to lower confidence: {size:.2f}%")

        return round(size, 2)

    def _calculate_risk_score(self, decision: Dict, market_data: Dict) -> float:
        """Calculate overall risk score (0-1)"""
        score = 0.0

        # Volatility risk
        atr_pct = market_data.get('atr_pct', 0)
        if atr_pct > 5:
            score += 0.3
        elif atr_pct > 3:
            score += 0.2

        # Confidence risk
        confidence = decision.get('confidence', 0)
        if confidence < 0.75:
            score += (0.75 - confidence) * 0.5

        # Loss streak risk
        if self.consecutive_losses > 0:
            score += min(self.consecutive_losses * 0.1, 0.3)

        # Exposure risk
        # (calculated based on current positions)

        return min(score, 1.0)

    def _trigger_emergency_shutdown(self, reason: str):
        """EMERGENCY SHUTDOWN - Stop all trading"""
        self.is_emergency_shutdown = True
        self.emergency_reason = reason

        logger.critical(f"🚨 EMERGENCY SHUTDOWN TRIGGERED: {reason}")

        # In production: Send alerts, close positions, etc.

    def record_trade_result(self, pnl: float, is_win: bool):
        """Record trade result for tracking"""
        self.daily_pnl += pnl
        self.capital += pnl

        if is_win:
            self.consecutive_losses = 0
        else:
            self.consecutive_losses += 1
            self.last_loss_time = datetime.now()

        logger.info(
            f"Trade result: PnL ${pnl:,.2f}, "
            f"Daily PnL: ${self.daily_pnl:,.2f}, "
            f"Streak: {self.consecutive_losses} losses"
        )

    def _check_daily_reset(self):
        """Reset daily counters at midnight"""
        now = datetime.now()

        if now.date() > self.daily_pnl_reset_time.date():
            logger.info(f"Daily reset - Previous day PnL: ${self.daily_pnl:,.2f}")
            self.daily_pnl = 0.0
            self.daily_pnl_reset_time = now.replace(hour=0, minute=0, second=0)

    def get_status(self) -> Dict:
        """Get current risk engine status"""
        return {
            'capital': self.capital,
            'initial_capital': self.initial_capital,
            'total_pnl': self.capital - self.initial_capital,
            'total_pnl_pct': ((self.capital - self.initial_capital) / self.initial_capital) * 100,
            'daily_pnl': self.daily_pnl,
            'daily_pnl_pct': (self.daily_pnl / self.capital) * 100,
            'consecutive_losses': self.consecutive_losses,
            'is_emergency_shutdown': self.is_emergency_shutdown,
            'emergency_reason': self.emergency_reason
        }


# Example usage
if __name__ == "__main__":
    import os

    config_path = os.path.join(
        os.path.dirname(__file__),
        '../config/risk_rules.yaml'
    )

    gatekeeper = RiskGatekeeper(config_path, capital=500)

    # Test trade approval
    decision = {
        'action': 'OPEN_LONG',
        'symbol': 'BTC/USDT',
        'confidence': 0.75,
        'stop_loss': 42000,
        'entry_price_max': 43000,
        'take_profit_1': 44500,
        'position_size_pct': 5.0,
        'risk_reward_ratio': 2.0
    }

    market_data = {
        'atr_pct': 2.5,
        'current_price': 43000
    }

    result = gatekeeper.approve_trade(decision, [], market_data)

    print(f"Approved: {result.approved}")
    print(f"Reason: {result.reason}")
    print(f"Modified size: {result.modified_position_size}%")
    print(f"Risk score: {result.risk_score:.2f}")
