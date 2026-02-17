"""
Dynamic Leverage Manager
Hata #12: Leverage management eksik - volatility-based leverage yok
"""
from typing import Dict, Optional


class LeverageManager:
    """
    Dynamic leverage based on:
    - Market volatility (ATR-based)
    - Confidence score
    - Current drawdown
    - Market regime
    """

    MAX_LEVERAGE = 10
    MIN_LEVERAGE = 1

    REGIME_LIMITS = {
        "trending_up": 5,
        "trending_down": 3,
        "ranging": 2,
        "high_volatility": 2,
        "crash": 1,
        "unknown": 2,
    }

    def calculate(
        self,
        base_leverage: float = 3.0,
        confidence: float = 0.70,
        volatility_pct: float = 2.0,     # Daily ATR %
        current_drawdown_pct: float = 0.0,
        market_regime: str = "unknown",
        win_rate: float = 0.55,
        consecutive_losses: int = 0,
    ) -> Dict:
        """
        Calculate optimal leverage.

        Args:
            base_leverage: Starting leverage
            confidence: AI signal confidence (0-1)
            volatility_pct: ATR as % of price
            current_drawdown_pct: Current DD from peak
            market_regime: trending_up/down/ranging/high_volatility/crash
            win_rate: Recent win rate
            consecutive_losses: Number of consecutive losses

        Returns:
            Dict with recommended_leverage, rationale
        """
        leverage = base_leverage

        # 1. Volatility adjustment (key factor)
        # Low vol = can use more leverage, high vol = reduce
        if volatility_pct < 1.0:
            vol_mult = 1.3
        elif volatility_pct < 2.0:
            vol_mult = 1.0
        elif volatility_pct < 4.0:
            vol_mult = 0.7
        elif volatility_pct < 6.0:
            vol_mult = 0.5
        else:
            vol_mult = 0.3  # Extreme volatility

        leverage *= vol_mult

        # 2. Confidence adjustment
        if confidence > 0.85:
            conf_mult = 1.2
        elif confidence > 0.75:
            conf_mult = 1.0
        elif confidence > 0.65:
            conf_mult = 0.85
        else:
            conf_mult = 0.6

        leverage *= conf_mult

        # 3. Drawdown reduction (critical)
        if current_drawdown_pct > 10:
            leverage = 1.0  # Only 1x during serious drawdown
        elif current_drawdown_pct > 5:
            leverage *= 0.5
        elif current_drawdown_pct > 2:
            leverage *= 0.75

        # 4. Market regime cap
        regime_max = self.REGIME_LIMITS.get(market_regime, 2)
        leverage = min(leverage, regime_max)

        # 5. Loss streak reduction
        if consecutive_losses >= 5:
            leverage = 1.0
        elif consecutive_losses >= 3:
            leverage *= 0.5
        elif consecutive_losses >= 2:
            leverage *= 0.75

        # 6. Win rate adjustment
        if win_rate < 0.4:
            leverage *= 0.6
        elif win_rate > 0.65:
            leverage *= 1.1

        # Apply hard limits
        final_leverage = max(self.MIN_LEVERAGE, min(self.MAX_LEVERAGE, leverage))
        final_leverage = round(final_leverage, 1)

        return {
            "recommended_leverage": final_leverage,
            "vol_mult": round(vol_mult, 2),
            "conf_mult": round(conf_mult, 2),
            "regime_max": regime_max,
            "rationale": (
                f"Base={base_leverage}x × vol={vol_mult:.1f} × conf={conf_mult:.1f} "
                f"→ {final_leverage}x (regime_max={regime_max}x, dd={current_drawdown_pct:.1f}%)"
            ),
        }

    def is_leverage_safe(
        self,
        leverage: float,
        volatility_pct: float,
        stop_loss_pct: float = 1.5,
    ) -> Tuple:
        """Check if leverage is safe given volatility."""
        # Max loss with leverage = stop_loss * leverage
        max_loss_pct = stop_loss_pct * leverage
        liquidation_distance = 100 / leverage  # % move to liquidation

        is_safe = (
            max_loss_pct <= 15 and       # Max 15% portfolio loss
            liquidation_distance > volatility_pct * 3  # Liq far from volatility
        )

        return is_safe, {
            "max_loss_pct": round(max_loss_pct, 2),
            "liquidation_distance_pct": round(liquidation_distance, 2),
            "daily_vol_pct": volatility_pct,
            "safe": is_safe,
        }


# Make Tuple available
from typing import Tuple
