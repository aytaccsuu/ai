"""
Execution Cost Calculator
Hata #18: Execution costs (fee, slippage) hesabı eksik - min profit threshold yok
"""
from typing import Dict, Optional


class ExecutionCostCalculator:
    """
    Calculates total execution costs and minimum profit threshold.
    Prevents trades where expected profit < costs.
    """

    # Exchange fee structures (maker/taker)
    FEE_STRUCTURES = {
        "binance": {"maker": 0.001, "taker": 0.001},          # 0.10%
        "binance_futures": {"maker": 0.0002, "taker": 0.0004},  # 0.02%/0.04%
        "bybit": {"maker": 0.0001, "taker": 0.0006},
        "okx": {"maker": 0.0008, "taker": 0.001},
        "default": {"maker": 0.001, "taker": 0.001},
    }

    def __init__(
        self,
        exchange: str = "binance",
        use_bnb_discount: bool = False,  # BNB fee discount
        typical_slippage_pct: float = 0.05,  # 0.05% default slippage
    ):
        fees = self.FEE_STRUCTURES.get(exchange, self.FEE_STRUCTURES["default"])
        self.maker_fee = fees["maker"]
        self.taker_fee = fees["taker"]
        if use_bnb_discount:
            self.maker_fee *= 0.75  # 25% BNB discount
            self.taker_fee *= 0.75
        self.typical_slippage_pct = typical_slippage_pct / 100

    def calculate(
        self,
        entry_price: float,
        target_price: float,
        stop_price: float,
        position_size_usdt: float,
        order_type: str = "market",  # market or limit
        leverage: float = 1.0,
        slippage_pct: Optional[float] = None,
    ) -> Dict:
        """
        Calculate total costs and net P&L after costs.

        Returns: Dict with all cost components and minimum required move
        """
        entry_fee_rate = self.taker_fee if order_type == "market" else self.maker_fee
        exit_fee_rate = self.taker_fee  # Exit usually market order

        slippage = slippage_pct / 100 if slippage_pct else self.typical_slippage_pct

        # Entry costs
        entry_fee = position_size_usdt * entry_fee_rate * leverage
        entry_slippage = position_size_usdt * slippage * leverage

        # Exit costs (same size)
        exit_fee = position_size_usdt * exit_fee_rate * leverage
        exit_slippage = position_size_usdt * slippage * leverage

        total_cost = entry_fee + entry_slippage + exit_fee + exit_slippage
        total_cost_pct = total_cost / position_size_usdt * 100

        # Expected gross profit
        target_move_pct = abs(target_price - entry_price) / entry_price * 100
        expected_gross_profit = position_size_usdt * (target_move_pct / 100) * leverage

        # Expected gross loss
        stop_move_pct = abs(entry_price - stop_price) / entry_price * 100
        expected_gross_loss = position_size_usdt * (stop_move_pct / 100) * leverage

        # Net figures
        expected_net_profit = expected_gross_profit - total_cost
        expected_net_loss = -(expected_gross_loss + total_cost)

        # Risk/reward (net)
        net_rr = expected_net_profit / abs(expected_net_loss) if expected_net_loss != 0 else 0

        # Minimum move needed to break even
        min_break_even_pct = total_cost_pct / leverage

        # Is trade worth taking?
        worthwhile = (
            expected_net_profit > 0 and
            net_rr >= 1.5 and                 # Min 1.5:1 net R:R
            target_move_pct > total_cost_pct * 2  # Target > 2x costs
        )

        return {
            "worthwhile": worthwhile,
            "entry_fee_usdt": round(entry_fee, 4),
            "exit_fee_usdt": round(exit_fee, 4),
            "entry_slippage_usdt": round(entry_slippage, 4),
            "exit_slippage_usdt": round(exit_slippage, 4),
            "total_cost_usdt": round(total_cost, 4),
            "total_cost_pct": round(total_cost_pct, 4),
            "min_break_even_pct": round(min_break_even_pct, 4),
            "target_move_pct": round(target_move_pct, 4),
            "stop_move_pct": round(stop_move_pct, 4),
            "expected_net_profit": round(expected_net_profit, 4),
            "expected_net_loss": round(expected_net_loss, 4),
            "net_risk_reward": round(net_rr, 3),
            "reason": (
                "Trade worthwhile" if worthwhile else
                f"Trade NOT worthwhile: net R:R={net_rr:.2f} (min 1.5), "
                f"target={target_move_pct:.3f}% vs cost={total_cost_pct:.3f}%"
            ),
        }

    def is_profitable_enough(
        self,
        expected_move_pct: float,
        leverage: float = 1.0,
        min_net_rr: float = 1.5,
    ) -> Tuple:
        """Quick check if expected move covers costs."""
        total_cost_pct = (self.taker_fee * 2 + self.typical_slippage_pct * 2) * 100
        effective_cost = total_cost_pct / leverage

        if expected_move_pct <= effective_cost:
            return False, f"Move {expected_move_pct:.3f}% <= costs {effective_cost:.3f}%"

        return True, f"Move {expected_move_pct:.3f}% > costs {effective_cost:.3f}%"


from typing import Tuple
