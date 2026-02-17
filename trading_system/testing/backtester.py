"""
Comprehensive Backtesting Framework
Hata #31: Backtesting framework tamamen eksik - strateji test edilemiyor
"""
import pandas as pd
import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Callable, Tuple
from datetime import datetime
import json


@dataclass
class BacktestTrade:
    """Represents a single backtest trade."""
    symbol: str
    side: str  # LONG / SHORT
    entry_time: str
    entry_price: float
    size_usd: float
    stop_loss: float
    take_profit: Optional[float]
    exit_time: Optional[str] = None
    exit_price: Optional[float] = None
    exit_reason: Optional[str] = None
    pnl_usd: float = 0.0
    pnl_pct: float = 0.0
    fees_usd: float = 0.0
    max_adverse_excursion: float = 0.0
    max_favorable_excursion: float = 0.0
    signal_confidence: float = 0.0
    trade_id: str = ""

    def __post_init__(self):
        if not self.trade_id:
            self.trade_id = f"{self.symbol}_{self.entry_time[:16]}"


@dataclass
class BacktestResult:
    """Comprehensive backtest results."""
    symbol: str
    start_date: str
    end_date: str
    initial_capital: float
    final_capital: float
    trades: List[BacktestTrade] = field(default_factory=list)

    @property
    def total_return_pct(self) -> float:
        return (self.final_capital - self.initial_capital) / self.initial_capital * 100

    @property
    def total_trades(self) -> int:
        return len(self.trades)

    @property
    def winning_trades(self) -> List[BacktestTrade]:
        return [t for t in self.trades if t.pnl_usd > 0]

    @property
    def losing_trades(self) -> List[BacktestTrade]:
        return [t for t in self.trades if t.pnl_usd <= 0]

    @property
    def win_rate(self) -> float:
        return len(self.winning_trades) / self.total_trades if self.total_trades else 0

    @property
    def profit_factor(self) -> float:
        gross_profit = sum(t.pnl_usd for t in self.winning_trades)
        gross_loss = abs(sum(t.pnl_usd for t in self.losing_trades))
        return gross_profit / gross_loss if gross_loss > 0 else 999.0

    @property
    def max_drawdown_pct(self) -> float:
        equity = [self.initial_capital]
        for t in self.trades:
            equity.append(equity[-1] + t.pnl_usd - t.fees_usd)
        peak = equity[0]
        max_dd = 0
        for e in equity:
            if e > peak:
                peak = e
            dd = (peak - e) / peak * 100
            max_dd = max(max_dd, dd)
        return round(max_dd, 2)

    @property
    def sharpe_ratio(self) -> float:
        pnl_pcts = [t.pnl_pct for t in self.trades]
        if len(pnl_pcts) < 5:
            return 0
        mean = np.mean(pnl_pcts)
        std = np.std(pnl_pcts)
        return round(mean / std * np.sqrt(252) if std > 0 else 0, 3)

    def to_dict(self) -> Dict:
        return {
            "symbol": self.symbol,
            "period": f"{self.start_date} to {self.end_date}",
            "initial_capital": self.initial_capital,
            "final_capital": round(self.final_capital, 2),
            "total_return_pct": round(self.total_return_pct, 2),
            "total_trades": self.total_trades,
            "wins": len(self.winning_trades),
            "losses": len(self.losing_trades),
            "win_rate": round(self.win_rate, 4),
            "profit_factor": round(self.profit_factor, 3),
            "max_drawdown_pct": self.max_drawdown_pct,
            "sharpe_ratio": self.sharpe_ratio,
            "avg_win_pct": round(np.mean([t.pnl_pct for t in self.winning_trades]), 4) if self.winning_trades else 0,
            "avg_loss_pct": round(np.mean([t.pnl_pct for t in self.losing_trades]), 4) if self.losing_trades else 0,
        }


class Backtester:
    """
    Event-driven backtester for the trading system.

    Usage:
        backtester = Backtester(initial_capital=10000)
        strategy = lambda df: {"signal": "BUY", "confidence": 0.75, "stop": price*0.98}
        result = backtester.run(df, strategy, symbol="BTCUSDT")
        print(result.to_dict())
    """

    def __init__(
        self,
        initial_capital: float = 10000.0,
        fee_rate: float = 0.001,        # 0.1% per trade
        slippage_pct: float = 0.05,     # 0.05% slippage
        max_position_pct: float = 0.10,  # 10% per position
        max_positions: int = 3,
    ):
        self.initial_capital = initial_capital
        self.fee_rate = fee_rate
        self.slippage = slippage_pct / 100
        self.max_position_pct = max_position_pct
        self.max_positions = max_positions

    def run(
        self,
        df: pd.DataFrame,
        strategy_func: Callable[[pd.DataFrame], Dict],
        symbol: str = "UNKNOWN",
        min_bars_warmup: int = 50,
    ) -> BacktestResult:
        """
        Run backtest on historical data.

        Args:
            df: OHLCV DataFrame with columns [open, high, low, close, volume]
            strategy_func: Function that takes df (up to current bar) and returns
                          {"signal": "BUY/SELL/HOLD", "confidence": 0.75,
                           "stop_loss": price, "take_profit": price}
            symbol: Symbol name
            min_bars_warmup: Bars to skip for indicator warmup

        Returns:
            BacktestResult with all metrics
        """
        capital = self.initial_capital
        open_positions: List[BacktestTrade] = []
        closed_trades: List[BacktestTrade] = []

        df = df.copy().reset_index(drop=True)
        df.columns = [c.lower() for c in df.columns]

        start_date = str(df.index[min_bars_warmup]) if "timestamp" not in df.columns else str(df["timestamp"].iloc[min_bars_warmup])
        end_date = str(df.index[-1])

        for i in range(min_bars_warmup, len(df)):
            current_bar = df.iloc[i]
            current_price = current_bar["close"]
            bar_high = current_bar["high"]
            bar_low = current_bar["low"]

            # Check exits for open positions
            for pos in list(open_positions):
                exit_price, exit_reason = self._check_exit(pos, bar_high, bar_low, current_price)
                if exit_price:
                    # Calculate P&L
                    if pos.side == "LONG":
                        gross_pnl_pct = (exit_price - pos.entry_price) / pos.entry_price * 100
                    else:
                        gross_pnl_pct = (pos.entry_price - exit_price) / pos.entry_price * 100

                    gross_pnl = pos.size_usd * (gross_pnl_pct / 100)
                    fees = pos.size_usd * self.fee_rate * 2  # Entry + exit
                    net_pnl = gross_pnl - fees

                    pos.exit_price = exit_price
                    pos.exit_time = str(i)
                    pos.exit_reason = exit_reason
                    pos.pnl_usd = round(net_pnl, 4)
                    pos.pnl_pct = round(gross_pnl_pct, 4)
                    pos.fees_usd = round(fees, 4)

                    capital += pos.size_usd + net_pnl
                    open_positions.remove(pos)
                    closed_trades.append(pos)

            # Generate new signal (only if can open more positions)
            if len(open_positions) < self.max_positions and capital > 100:
                try:
                    signal_data = strategy_func(df.iloc[:i + 1])
                except Exception:
                    continue

                signal = signal_data.get("signal", "HOLD")
                confidence = signal_data.get("confidence", 0.0)

                if signal in ("BUY", "SELL") and confidence >= 0.60:
                    stop_loss = signal_data.get("stop_loss")
                    take_profit = signal_data.get("take_profit")

                    if stop_loss is None:
                        if signal == "BUY":
                            stop_loss = current_price * 0.98
                        else:
                            stop_loss = current_price * 1.02

                    # Position sizing
                    position_size = min(
                        capital * self.max_position_pct,
                        capital * 0.95  # Keep 5% cash
                    )

                    # Apply slippage
                    if signal == "BUY":
                        entry_price = current_price * (1 + self.slippage)
                    else:
                        entry_price = current_price * (1 - self.slippage)

                    fees = position_size * self.fee_rate
                    capital -= position_size + fees

                    trade = BacktestTrade(
                        symbol=symbol,
                        side="LONG" if signal == "BUY" else "SHORT",
                        entry_time=str(i),
                        entry_price=entry_price,
                        size_usd=position_size,
                        stop_loss=stop_loss,
                        take_profit=take_profit,
                        signal_confidence=confidence,
                    )
                    open_positions.append(trade)

        # Close remaining positions at last price
        last_price = df.iloc[-1]["close"]
        for pos in open_positions:
            if pos.side == "LONG":
                gross_pnl_pct = (last_price - pos.entry_price) / pos.entry_price * 100
            else:
                gross_pnl_pct = (pos.entry_price - last_price) / pos.entry_price * 100

            fees = pos.size_usd * self.fee_rate * 2
            net_pnl = pos.size_usd * (gross_pnl_pct / 100) - fees

            pos.exit_price = last_price
            pos.exit_reason = "end_of_data"
            pos.pnl_usd = round(net_pnl, 4)
            pos.pnl_pct = round(gross_pnl_pct, 4)
            pos.fees_usd = round(fees, 4)

            capital += pos.size_usd + net_pnl
            closed_trades.append(pos)

        return BacktestResult(
            symbol=symbol,
            start_date=start_date,
            end_date=end_date,
            initial_capital=self.initial_capital,
            final_capital=round(capital, 2),
            trades=closed_trades,
        )

    def _check_exit(
        self,
        pos: BacktestTrade,
        bar_high: float,
        bar_low: float,
        bar_close: float,
    ) -> Tuple[Optional[float], Optional[str]]:
        """Check if position should exit on this bar."""
        if pos.side == "LONG":
            # Stop-loss hit
            if bar_low <= pos.stop_loss:
                return pos.stop_loss, "stop_loss"
            # Take-profit hit
            if pos.take_profit and bar_high >= pos.take_profit:
                return pos.take_profit, "take_profit"
        else:  # SHORT
            if bar_high >= pos.stop_loss:
                return pos.stop_loss, "stop_loss"
            if pos.take_profit and bar_low <= pos.take_profit:
                return pos.take_profit, "take_profit"

        return None, None

    def walk_forward_test(
        self,
        df: pd.DataFrame,
        strategy_func: Callable,
        symbol: str,
        train_pct: float = 0.7,
        n_splits: int = 5,
    ) -> List[Dict]:
        """Walk-forward testing with multiple splits."""
        results = []
        split_size = len(df) // n_splits

        for i in range(n_splits - 1):
            train_end = int(split_size * (i + 1) * (train_pct + (1 - train_pct) * i / (n_splits - 1)))
            test_start = train_end
            test_end = min(len(df), test_start + split_size)

            if test_end <= test_start + 50:
                continue

            test_df = df.iloc[test_start:test_end]
            result = self.run(test_df, strategy_func, symbol)
            result_dict = result.to_dict()
            result_dict["split"] = i + 1
            result_dict["test_period"] = f"{test_start}-{test_end}"
            results.append(result_dict)

        return results
