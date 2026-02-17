"""
Signal Validation Engine
Hata #22: Signal validation eksik - çelişkili sinyaller filtrelenmeden geçiyor
"""
import pandas as pd
from typing import Dict, List, Tuple, Optional


class SignalValidationEngine:
    """
    Validates AI signals before execution:
    - Cross-validates signals from different sources
    - Filters conflicting signals
    - Detects suspicious signal patterns
    - Applies minimum quality thresholds
    """

    def __init__(
        self,
        min_confluence_sources: int = 2,     # At least 2 sources must agree
        min_confidence: float = 0.65,
        max_conflict_ratio: float = 0.30,    # Max 30% conflicting signals
        require_volume_confirm: bool = True,
    ):
        self.min_confluence_sources = min_confluence_sources
        self.min_confidence = min_confidence
        self.max_conflict_ratio = max_conflict_ratio
        self.require_volume_confirm = require_volume_confirm

    def validate(
        self,
        signal: str,
        confidence: float,
        component_signals: Dict[str, Dict],
        volume_confirm: Optional[bool] = None,
        market_regime: Optional[str] = None,
    ) -> Dict:
        """
        Validate a trade signal from all available evidence.

        Args:
            signal: Proposed signal (BUY/SELL/HOLD)
            confidence: Overall confidence (0-1)
            component_signals: Dict of {source_name: {signal, confidence}}
            volume_confirm: Whether volume confirms the signal
            market_regime: Current market regime

        Returns:
            Dict with valid, adjusted_confidence, issues, final_signal
        """
        issues = []
        adjustments = []

        # 1. Minimum confidence check
        if confidence < self.min_confidence:
            return {
                "valid": False,
                "final_signal": "HOLD",
                "adjusted_confidence": confidence,
                "issues": [f"Confidence too low: {confidence:.2f} < {self.min_confidence}"],
                "passed_checks": 0,
            }

        # 2. Signal == HOLD → always valid
        if signal == "HOLD":
            return {
                "valid": True,
                "final_signal": "HOLD",
                "adjusted_confidence": confidence,
                "issues": [],
                "passed_checks": 1,
            }

        # 3. Confluence check
        confluence_ok, confluence_count, conflict_count = self._check_confluence(
            signal, component_signals
        )
        total_sources = len(component_signals)

        if not confluence_ok:
            issues.append(
                f"Insufficient confluence: {confluence_count}/{total_sources} agree "
                f"(need {self.min_confluence_sources})"
            )

        # 4. Conflict ratio check
        if total_sources > 0:
            conflict_ratio = conflict_count / total_sources
            if conflict_ratio > self.max_conflict_ratio:
                issues.append(
                    f"High conflict ratio: {conflict_ratio:.0%} opposing signals "
                    f"(max {self.max_conflict_ratio:.0%})"
                )
                adjustments.append(-0.15)

        # 5. Volume confirmation
        if self.require_volume_confirm and volume_confirm is False:
            issues.append("Volume does not confirm signal direction")
            adjustments.append(-0.10)

        # 6. Regime compatibility
        regime_ok, regime_msg = self._check_regime_compatibility(signal, market_regime)
        if not regime_ok:
            issues.append(regime_msg)
            adjustments.append(-0.20)

        # 7. Detect anomalous confidence (suspiciously high)
        if confidence > 0.92 and confluence_count < 3:
            issues.append(f"Suspiciously high confidence ({confidence:.2f}) with low confluence")
            adjustments.append(-0.10)

        # Calculate adjusted confidence
        adjusted_confidence = confidence + sum(adjustments)
        adjusted_confidence = max(0.0, min(1.0, adjusted_confidence))

        # Final decision
        critical_issues = [i for i in issues if "Insufficient confluence" in i or "conflict ratio" in i]
        valid = (
            len(critical_issues) == 0 and
            confluence_ok and
            adjusted_confidence >= self.min_confidence
        )

        final_signal = signal if valid else "HOLD"

        return {
            "valid": valid,
            "final_signal": final_signal,
            "adjusted_confidence": round(adjusted_confidence, 4),
            "original_confidence": confidence,
            "issues": issues,
            "adjustments": adjustments,
            "confluence_count": confluence_count,
            "conflict_count": conflict_count,
            "total_sources": total_sources,
            "passed_checks": 5 - len(issues),
        }

    def _check_confluence(
        self, signal: str, component_signals: Dict[str, Dict]
    ) -> Tuple[bool, int, int]:
        """Count agreeing and conflicting signals."""
        agree = 0
        conflict = 0
        opposite = "SELL" if signal == "BUY" else "BUY"

        for source, sig_data in component_signals.items():
            src_signal = sig_data.get("signal", "HOLD")
            src_conf = sig_data.get("confidence", 0)

            # Only count signals with meaningful confidence
            if src_conf < 0.5:
                continue

            if src_signal == signal:
                agree += 1
            elif src_signal == opposite:
                conflict += 1

        ok = agree >= self.min_confluence_sources
        return ok, agree, conflict

    def _check_regime_compatibility(
        self, signal: str, regime: Optional[str]
    ) -> Tuple[bool, str]:
        """Check if signal is compatible with current market regime."""
        if not regime:
            return True, ""

        incompatible = {
            "crash": ["BUY"],           # Don't buy in crash
            "strong_downtrend": ["BUY"],  # Avoid longs in downtrend
            "parabolic": ["BUY"],        # Don't chase parabolic tops
        }

        blocked = incompatible.get(regime, [])
        if signal in blocked:
            return False, f"Signal {signal} incompatible with regime '{regime}'"

        return True, ""

    def filter_signals_batch(
        self,
        signals: List[Dict],
        component_signals_map: Optional[Dict[str, Dict]] = None,
    ) -> List[Dict]:
        """
        Filter a batch of signals, returning only valid ones.

        signals: List of {symbol, signal, confidence, ...}
        """
        validated = []
        for sig in signals:
            symbol = sig.get("symbol", "")
            components = component_signals_map.get(symbol, {}) if component_signals_map else {}

            result = self.validate(
                sig.get("signal", "HOLD"),
                sig.get("confidence", 0.0),
                components,
                sig.get("volume_confirm"),
                sig.get("market_regime"),
            )

            if result["valid"]:
                sig_copy = dict(sig)
                sig_copy["confidence"] = result["adjusted_confidence"]
                sig_copy["validation"] = result
                validated.append(sig_copy)

        return validated
