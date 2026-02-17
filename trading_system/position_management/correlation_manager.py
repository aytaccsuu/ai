"""
Correlation Manager - Portfolio Correlation Risk
Hata #9: Correlation management tamamen eksik, aynı yönde pozisyonlar açılabilir
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional


# Known high-correlation groups
CORRELATION_GROUPS = {
    "btc_core": ["BTCUSDT", "WBTCUSDT"],
    "eth_ecosystem": ["ETHUSDT", "STETHUSDT", "RETHUSDT"],
    "layer1": ["SOLUSDT", "AVAXUSDT", "BNBUSDT", "ADAUSDT", "DOTUSDT", "NEARUSDT"],
    "layer2": ["MATICUSDT", "ARBUSDT", "OPUSDT", "LRCUSDT"],
    "defi": ["UNIUSDT", "AAVEUSDT", "MKRUSDT", "CRVUSDT", "COMPUSDT", "SNXUSDT"],
    "meme": ["DOGEUSDT", "SHIBUSDT", "PEPEUSDT", "FLOKIUSDT"],
    "ai_sector": ["FETUSDT", "AGIXUSDT", "OCEANUSDT", "RENDERUSDT"],
    "gaming": ["AXSUSDT", "SANDUSDT", "MANAUSDT", "GALAUSDT"],
}


class CorrelationManager:
    """
    Manages portfolio correlation to prevent over-exposure
    to correlated assets.
    """

    def __init__(
        self,
        max_same_group: int = 2,
        max_correlation: float = 0.80,
        max_sector_exposure_pct: float = 0.30,
    ):
        self.max_same_group = max_same_group
        self.max_correlation = max_correlation
        self.max_sector_exposure_pct = max_sector_exposure_pct

    def can_open_position(
        self,
        new_symbol: str,
        open_positions: Dict[str, Dict],
        price_histories: Optional[Dict[str, pd.Series]] = None,
    ) -> Tuple[bool, str]:
        """
        Check if opening a new position would violate correlation limits.

        Returns: (allowed: bool, reason: str)
        """
        if not open_positions:
            return True, "No existing positions"

        # Check static group correlation
        group_check, group_reason = self._check_group_correlation(new_symbol, open_positions)
        if not group_check:
            return False, group_reason

        # Check dynamic correlation if price data available
        if price_histories and new_symbol in price_histories:
            dynamic_check, dynamic_reason = self._check_dynamic_correlation(
                new_symbol, open_positions, price_histories
            )
            if not dynamic_check:
                return False, dynamic_reason

        # Check sector exposure
        sector_check, sector_reason = self._check_sector_exposure(
            new_symbol, open_positions
        )
        if not sector_check:
            return False, sector_reason

        return True, "Correlation check passed"

    def _check_group_correlation(
        self, new_symbol: str, open_positions: Dict
    ) -> Tuple[bool, str]:
        new_group = self._get_group(new_symbol)
        if new_group is None:
            return True, "Symbol not in any known group"

        group_count = 0
        group_symbols = []
        for sym in open_positions:
            if self._get_group(sym) == new_group:
                group_count += 1
                group_symbols.append(sym)

        if group_count >= self.max_same_group:
            return (
                False,
                f"Too many positions in '{new_group}' group: {group_symbols} "
                f"(max={self.max_same_group})",
            )

        return True, f"Group OK ({group_count}/{self.max_same_group} in '{new_group}')"

    def _check_dynamic_correlation(
        self,
        new_symbol: str,
        open_positions: Dict,
        price_histories: Dict[str, pd.Series],
    ) -> Tuple[bool, str]:
        new_returns = price_histories[new_symbol].pct_change().dropna()

        for sym in open_positions:
            if sym in price_histories:
                existing_returns = price_histories[sym].pct_change().dropna()
                common_idx = new_returns.index.intersection(existing_returns.index)

                if len(common_idx) < 20:
                    continue

                corr = new_returns[common_idx].corr(existing_returns[common_idx])

                if corr > self.max_correlation:
                    return (
                        False,
                        f"High correlation with {sym}: {corr:.2f} > {self.max_correlation}",
                    )

        return True, "Dynamic correlation OK"

    def _check_sector_exposure(
        self, new_symbol: str, open_positions: Dict
    ) -> Tuple[bool, str]:
        new_group = self._get_group(new_symbol)
        if new_group is None:
            return True, "No sector check needed"

        total_positions = len(open_positions) + 1
        group_count = sum(
            1 for sym in open_positions if self._get_group(sym) == new_group
        ) + 1

        exposure = group_count / total_positions
        if exposure > self.max_sector_exposure_pct:
            return (
                False,
                f"Sector exposure too high for '{new_group}': {exposure:.0%} > {self.max_sector_exposure_pct:.0%}",
            )

        return True, f"Sector exposure OK ({exposure:.0%})"

    def _get_group(self, symbol: str) -> Optional[str]:
        for group, symbols in CORRELATION_GROUPS.items():
            if symbol in symbols:
                return group
        return None

    def get_portfolio_correlation_matrix(
        self, price_histories: Dict[str, pd.Series]
    ) -> pd.DataFrame:
        """Returns full correlation matrix for portfolio assets."""
        returns = {}
        for sym, prices in price_histories.items():
            ret = prices.pct_change().dropna()
            if len(ret) > 20:
                returns[sym] = ret

        if not returns:
            return pd.DataFrame()

        df = pd.DataFrame(returns)
        return df.corr()

    def get_correlated_pairs(
        self, price_histories: Dict[str, pd.Series], threshold: float = 0.70
    ) -> List[Tuple[str, str, float]]:
        """Return all pairs with correlation above threshold."""
        corr_matrix = self.get_portfolio_correlation_matrix(price_histories)
        pairs = []

        symbols = corr_matrix.columns.tolist()
        for i in range(len(symbols)):
            for j in range(i + 1, len(symbols)):
                corr = corr_matrix.iloc[i, j]
                if abs(corr) >= threshold:
                    pairs.append((symbols[i], symbols[j], round(corr, 3)))

        return sorted(pairs, key=lambda x: abs(x[2]), reverse=True)
