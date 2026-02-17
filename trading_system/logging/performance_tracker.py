"""
Performance Tracker - Kapsamlı performans metrikleri
"""
import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional


class PerformanceTracker:
    """Tracks and calculates comprehensive performance metrics."""

    def __init__(self, state_file: str = None):
        self.state_file = state_file or os.path.join(
            os.path.dirname(__file__), "..", "data", "performance_state.json"
        )
        self.state = self._load_state()

    def record_trade(self, trade: Dict):
        """Record a completed trade."""
        pnl_pct = trade.get("pnl_pct", 0)
        pnl_usd = trade.get("net_pnl_usd", 0)

        self.state["total_trades"] += 1
        self.state["total_pnl_usd"] += pnl_usd

        if pnl_pct > 0:
            self.state["wins"] += 1
            self.state["consecutive_wins"] += 1
            self.state["consecutive_losses"] = 0
            self.state["max_consecutive_wins"] = max(
                self.state["max_consecutive_wins"],
                self.state["consecutive_wins"]
            )
        else:
            self.state["losses"] += 1
            self.state["consecutive_losses"] += 1
            self.state["consecutive_wins"] = 0
            self.state["max_consecutive_losses"] = max(
                self.state["max_consecutive_losses"],
                self.state["consecutive_losses"]
            )

        # Update drawdown
        self.state["peak_pnl"] = max(self.state["peak_pnl"], self.state["total_pnl_usd"])
        current_dd = self.state["peak_pnl"] - self.state["total_pnl_usd"]
        self.state["max_drawdown_usd"] = max(self.state["max_drawdown_usd"], current_dd)

        # Record daily PnL
        today = datetime.utcnow().strftime("%Y-%m-%d")
        daily = self.state.get("daily_pnl", {})
        daily[today] = daily.get(today, 0) + pnl_usd
        self.state["daily_pnl"] = daily

        # Append to history (keep last 200)
        history = self.state.get("trade_history", [])
        history.append({
            "pnl_pct": round(pnl_pct, 4),
            "pnl_usd": round(pnl_usd, 4),
            "symbol": trade.get("symbol"),
            "side": trade.get("side"),
            "timestamp": datetime.utcnow().isoformat(),
        })
        self.state["trade_history"] = history[-200:]

        self._save_state()

    def get_metrics(self) -> Dict:
        """Get comprehensive performance metrics."""
        total = self.state["total_trades"]
        wins = self.state["wins"]
        losses = self.state["losses"]

        win_rate = round(wins / total, 4) if total else 0

        history = self.state.get("trade_history", [])
        win_pnls = [t["pnl_pct"] for t in history if t["pnl_pct"] > 0]
        loss_pnls = [t["pnl_pct"] for t in history if t["pnl_pct"] <= 0]

        avg_win = round(sum(win_pnls) / len(win_pnls), 4) if win_pnls else 0
        avg_loss = round(sum(loss_pnls) / len(loss_pnls), 4) if loss_pnls else 0

        profit_factor = (
            abs(sum(win_pnls) / sum(loss_pnls))
            if loss_pnls and sum(loss_pnls) != 0
            else 999
        )

        # Expectancy
        expectancy = (win_rate * avg_win) + ((1 - win_rate) * avg_loss)

        # Sharpe ratio approximation
        pnl_series = [t["pnl_pct"] for t in history[-50:]]
        if len(pnl_series) > 5:
            import math
            mean_pnl = sum(pnl_series) / len(pnl_series)
            variance = sum((x - mean_pnl) ** 2 for x in pnl_series) / len(pnl_series)
            std_pnl = math.sqrt(variance) if variance > 0 else 0.001
            sharpe = round(mean_pnl / std_pnl * (252 ** 0.5), 3) if std_pnl > 0 else 0
        else:
            sharpe = 0

        # Today's performance
        today = datetime.utcnow().strftime("%Y-%m-%d")
        today_pnl = self.state.get("daily_pnl", {}).get(today, 0)

        return {
            "total_trades": total,
            "wins": wins,
            "losses": losses,
            "win_rate": win_rate,
            "total_pnl_usd": round(self.state["total_pnl_usd"], 2),
            "today_pnl_usd": round(today_pnl, 2),
            "avg_win_pct": avg_win,
            "avg_loss_pct": avg_loss,
            "profit_factor": round(profit_factor, 3),
            "expectancy_pct": round(expectancy, 4),
            "sharpe_ratio": sharpe,
            "max_drawdown_usd": round(self.state["max_drawdown_usd"], 2),
            "peak_pnl_usd": round(self.state["peak_pnl"], 2),
            "consecutive_wins": self.state["consecutive_wins"],
            "consecutive_losses": self.state["consecutive_losses"],
            "max_consecutive_wins": self.state["max_consecutive_wins"],
            "max_consecutive_losses": self.state["max_consecutive_losses"],
        }

    def _load_state(self) -> Dict:
        default = {
            "total_trades": 0, "wins": 0, "losses": 0,
            "total_pnl_usd": 0.0, "peak_pnl": 0.0,
            "max_drawdown_usd": 0.0,
            "consecutive_wins": 0, "consecutive_losses": 0,
            "max_consecutive_wins": 0, "max_consecutive_losses": 0,
            "daily_pnl": {}, "trade_history": [],
        }
        try:
            if os.path.exists(self.state_file):
                with open(self.state_file, "r") as f:
                    loaded = json.load(f)
                    default.update(loaded)
        except Exception:
            pass
        return default

    def _save_state(self):
        try:
            os.makedirs(os.path.dirname(self.state_file), exist_ok=True)
            with open(self.state_file, "w") as f:
                json.dump(self.state, f, indent=2)
        except Exception:
            pass
