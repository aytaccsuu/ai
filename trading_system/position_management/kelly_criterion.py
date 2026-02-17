"""
Kelly Criterion Position Sizer
Hata #8: Kelly Criterion basit, half-Kelly ve confidence adjustment eksik
"""
import math
from typing import Dict, List, Optional


class KellyCriterion:
    """
    Advanced Kelly Criterion with:
    - Half-Kelly for safety
    - Confidence-weighted adjustment
    - Drawdown-based scaling
    - Volatility-adjusted position size
    """

    def __init__(
        self,
        max_position_pct: float = 0.10,  # Max 10% of capital
        kelly_fraction: float = 0.5,      # Half-Kelly
        min_position_pct: float = 0.01,   # Min 1%
    ):
        self.max_position_pct = max_position_pct
        self.kelly_fraction = kelly_fraction
        self.min_position_pct = min_position_pct

    def calculate(
        self,
        win_rate: float,
        avg_win_pct: float,
        avg_loss_pct: float,
        confidence: float = 0.70,
        current_drawdown_pct: float = 0.0,
        volatility_pct: float = 2.0,
        capital: float = 1000.0,
    ) -> Dict:
        """
        Calculate optimal position size.

        Args:
            win_rate: Historical win rate (0-1)
            avg_win_pct: Average win percentage
            avg_loss_pct: Average loss percentage (positive value)
            confidence: AI confidence score (0-1)
            current_drawdown_pct: Current drawdown from peak (0-100)
            volatility_pct: Asset volatility % (ATR-based)
            capital: Total available capital

        Returns:
            Dict with position_size_pct, position_usd, rationale
        """
        # Input validation
        win_rate = max(0.01, min(0.99, win_rate))
        avg_win_pct = max(0.01, avg_win_pct)
        avg_loss_pct = max(0.01, avg_loss_pct)

        # Raw Kelly formula: f = (W*p - L*(1-p)) / (W*L)
        # Where W = win ratio, L = loss ratio, p = win probability
        b = avg_win_pct / avg_loss_pct  # Win/loss ratio
        kelly_raw = (b * win_rate - (1 - win_rate)) / b

        if kelly_raw <= 0:
            return {
                "position_pct": 0.0,
                "position_usd": 0.0,
                "kelly_raw": round(kelly_raw, 4),
                "rationale": f"Negative Kelly ({kelly_raw:.3f}) - edge too small to trade",
            }

        # Apply half-Kelly for safety
        kelly_safe = kelly_raw * self.kelly_fraction

        # Confidence scaling: only take full position at 90%+ confidence
        confidence_scale = max(0.3, (confidence - 0.5) / 0.4)  # 0.3 at 62%, 1.0 at 90%+
        kelly_adjusted = kelly_safe * confidence_scale

        # Drawdown scaling: reduce size when in drawdown
        if current_drawdown_pct > 5:
            dd_scale = max(0.2, 1 - current_drawdown_pct / 20)
        elif current_drawdown_pct > 2:
            dd_scale = max(0.6, 1 - current_drawdown_pct / 10)
        else:
            dd_scale = 1.0
        kelly_adjusted *= dd_scale

        # Volatility scaling: reduce size for high volatility assets
        vol_scale = min(1.0, 2.0 / max(0.5, volatility_pct))
        kelly_adjusted *= vol_scale

        # Apply hard limits
        final_pct = max(
            self.min_position_pct,
            min(self.max_position_pct, kelly_adjusted)
        )

        position_usd = capital * final_pct

        return {
            "position_pct": round(final_pct, 4),
            "position_usd": round(position_usd, 2),
            "kelly_raw": round(kelly_raw, 4),
            "kelly_safe": round(kelly_safe, 4),
            "kelly_adjusted": round(kelly_adjusted, 4),
            "confidence_scale": round(confidence_scale, 3),
            "dd_scale": round(dd_scale, 3),
            "vol_scale": round(vol_scale, 3),
            "rationale": (
                f"Kelly={kelly_raw:.3f} → Half={kelly_safe:.3f} → "
                f"conf={confidence_scale:.2f} × dd={dd_scale:.2f} × vol={vol_scale:.2f} "
                f"→ {final_pct*100:.1f}% (${position_usd:.0f})"
            ),
        }

    def calculate_from_history(
        self,
        trade_history: List[Dict],
        confidence: float = 0.70,
        current_drawdown_pct: float = 0.0,
        volatility_pct: float = 2.0,
        capital: float = 1000.0,
    ) -> Dict:
        """Calculate Kelly from actual trade history."""
        if len(trade_history) < 10:
            # Not enough history - use conservative default
            return self.calculate(0.50, 1.5, 1.0, confidence, current_drawdown_pct, volatility_pct, capital)

        wins = [t for t in trade_history if t.get("pnl_pct", 0) > 0]
        losses = [t for t in trade_history if t.get("pnl_pct", 0) < 0]

        win_rate = len(wins) / len(trade_history)
        avg_win = sum(t["pnl_pct"] for t in wins) / len(wins) if wins else 1.0
        avg_loss = abs(sum(t["pnl_pct"] for t in losses) / len(losses)) if losses else 1.0

        return self.calculate(
            win_rate, avg_win, avg_loss,
            confidence, current_drawdown_pct, volatility_pct, capital
        )
