"""
Market Profile Engine (Volume Profile / TPO)
Hata #28: Market Profile / Volume Profile tamamen eksik
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional


class MarketProfileEngine:
    """Volume Profile and Market Profile analysis (POC, VAH, VAL)."""

    def __init__(self, num_bins: int = 50, value_area_pct: float = 0.70):
        self.num_bins = num_bins
        self.value_area_pct = value_area_pct  # 70% value area

    def analyze(self, df: pd.DataFrame) -> Dict:
        """Calculate Volume Profile and determine signal."""
        if len(df) < 20:
            return {"signal": "HOLD", "confidence": 0.0, "reason": "Insufficient data"}

        current_price = df["close"].iloc[-1]
        poc, vah, val, profile = self._calculate_volume_profile(df)

        if poc is None:
            return {"signal": "HOLD", "confidence": 0.0, "reason": "Profile calculation failed"}

        signal, confidence, reason = self._determine_signal(
            current_price, poc, vah, val
        )

        return {
            "signal": signal,
            "confidence": confidence,
            "reason": reason,
            "poc": round(poc, 4),
            "vah": round(vah, 4),
            "val": round(val, 4),
            "price_vs_poc_pct": round((current_price - poc) / poc * 100, 2),
            "in_value_area": val <= current_price <= vah,
        }

    def _calculate_volume_profile(
        self, df: pd.DataFrame
    ) -> Tuple[Optional[float], Optional[float], Optional[float], Optional[pd.Series]]:
        """Calculate POC (Point of Control), VAH, VAL."""
        try:
            price_min = df["low"].min()
            price_max = df["high"].max()

            bins = np.linspace(price_min, price_max, self.num_bins + 1)
            bin_centers = (bins[:-1] + bins[1:]) / 2
            volume_profile = np.zeros(self.num_bins)

            for _, row in df.iterrows():
                in_range = (bin_centers >= row["low"]) & (bin_centers <= row["high"])
                if in_range.sum() > 0:
                    vol_per_bin = row["volume"] / in_range.sum()
                    volume_profile[in_range] += vol_per_bin

            # POC = bin with highest volume
            poc_idx = np.argmax(volume_profile)
            poc = bin_centers[poc_idx]

            # Value Area = 70% of total volume
            total_volume = volume_profile.sum()
            target_volume = total_volume * self.value_area_pct

            # Start from POC, expand until we reach target
            va_high_idx = poc_idx
            va_low_idx = poc_idx
            va_volume = volume_profile[poc_idx]

            while va_volume < target_volume:
                above = va_high_idx + 1 if va_high_idx < self.num_bins - 1 else None
                below = va_low_idx - 1 if va_low_idx > 0 else None

                above_vol = volume_profile[above] if above is not None else 0
                below_vol = volume_profile[below] if below is not None else 0

                if above_vol >= below_vol and above is not None:
                    va_high_idx = above
                    va_volume += above_vol
                elif below is not None:
                    va_low_idx = below
                    va_volume += below_vol
                else:
                    break

            vah = bin_centers[va_high_idx]
            val = bin_centers[va_low_idx]

            return poc, vah, val, pd.Series(volume_profile, index=bin_centers)

        except Exception:
            return None, None, None, None

    def _determine_signal(
        self,
        price: float,
        poc: float,
        vah: float,
        val: float,
    ) -> Tuple[str, float, str]:
        # Price above VAH = in high value (continuation up possible)
        if price > vah:
            dist_pct = (price - vah) / vah * 100
            if dist_pct < 0.5:
                return "BUY", 0.70, f"Price just above VAH (strong zone) POC={poc:.4f}"
            elif dist_pct > 2.0:
                return "SELL", 0.60, f"Price far above VAH (overextended) POC={poc:.4f}"

        # Price below VAL = in low value (continuation down possible)
        if price < val:
            dist_pct = (val - price) / val * 100
            if dist_pct < 0.5:
                return "SELL", 0.70, f"Price just below VAL (weak zone) POC={poc:.4f}"
            elif dist_pct > 2.0:
                return "BUY", 0.60, f"Price far below VAL (oversold vs profile) POC={poc:.4f}"

        # Price in Value Area - mean reversion to POC
        if val <= price <= vah:
            if price > poc:
                dist_to_poc = (price - poc) / poc * 100
                if dist_to_poc > 1.0:
                    return "SELL", 0.55, f"Price above POC in value area - SELL to POC={poc:.4f}"
            else:
                dist_to_poc = (poc - price) / poc * 100
                if dist_to_poc > 1.0:
                    return "BUY", 0.55, f"Price below POC in value area - BUY to POC={poc:.4f}"

        return "HOLD", 0.3, f"Price near POC/value area (POC={poc:.4f})"
