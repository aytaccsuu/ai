"""
Confidence Calibrator - AI Güven Skor Kalibrasyonu
Hata #20: Confidence scores uncalibrated - yüksek confidence düşük win rate
"""
import json
import os
import math
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta


class ConfidenceCalibrator:
    """
    Calibrates AI confidence scores based on historical accuracy.
    Uses Platt Scaling and Isotonic Regression concepts.

    Problem: AI says 0.85 confidence but only 55% win rate = miscalibrated
    Solution: Map raw confidence to calibrated confidence based on track record
    """

    def __init__(self, history_file: str = None, window_days: int = 30):
        self.window_days = window_days
        self.history_file = history_file or os.path.join(
            os.path.dirname(__file__), "..", "data", "confidence_calibration.json"
        )
        self.calibration_bins = {}  # raw_conf_bin -> (predictions, correct)
        self._load_history()

    def calibrate(
        self,
        raw_confidence: float,
        signal: str,
        source: str = "unknown",
    ) -> Dict:
        """
        Calibrate raw confidence to empirical confidence.

        Args:
            raw_confidence: Raw AI confidence (0-1)
            signal: BUY/SELL/HOLD
            source: Which AI engine produced this

        Returns:
            Dict with calibrated_confidence, reliability_score, calibration_data
        """
        if signal == "HOLD":
            return {
                "calibrated_confidence": raw_confidence,
                "raw_confidence": raw_confidence,
                "reliability": 1.0,
                "sample_size": 0,
                "note": "HOLD signal - no calibration needed",
            }

        bin_key = self._get_bin_key(raw_confidence, source)
        bin_data = self.calibration_bins.get(bin_key, {"predictions": 0, "correct": 0})

        sample_size = bin_data["predictions"]
        if sample_size < 10:
            # Insufficient data - apply conservative discount
            calibrated = raw_confidence * 0.80
            reliability = 0.5
            note = f"Low calibration data ({sample_size} samples) - using 80% discount"
        else:
            empirical_accuracy = bin_data["correct"] / sample_size
            # Blend empirical (weight by sample size) with raw confidence
            blend_weight = min(1.0, sample_size / 50)
            calibrated = blend_weight * empirical_accuracy + (1 - blend_weight) * raw_confidence * 0.8
            reliability = min(1.0, sample_size / 100)
            note = f"Calibrated from {sample_size} samples (empirical={empirical_accuracy:.2f})"

        # Reliability-weighted final confidence
        final_confidence = max(0.0, min(1.0, calibrated))

        return {
            "calibrated_confidence": round(final_confidence, 4),
            "raw_confidence": round(raw_confidence, 4),
            "reliability": round(reliability, 3),
            "sample_size": sample_size,
            "note": note,
            "bin_key": bin_key,
        }

    def record_outcome(
        self,
        raw_confidence: float,
        signal: str,
        source: str,
        was_correct: bool,
    ):
        """Record a prediction outcome for future calibration."""
        if signal == "HOLD":
            return

        bin_key = self._get_bin_key(raw_confidence, source)
        if bin_key not in self.calibration_bins:
            self.calibration_bins[bin_key] = {"predictions": 0, "correct": 0, "timestamps": []}

        self.calibration_bins[bin_key]["predictions"] += 1
        if was_correct:
            self.calibration_bins[bin_key]["correct"] += 1
        self.calibration_bins[bin_key]["timestamps"].append(datetime.utcnow().isoformat())

        self._save_history()

    def get_calibration_report(self) -> Dict:
        """Full calibration statistics by bin."""
        report = {}
        for bin_key, data in self.calibration_bins.items():
            if data["predictions"] > 0:
                accuracy = data["correct"] / data["predictions"]
                parts = bin_key.split("_")
                raw_conf_range = parts[-1] if parts else bin_key
                report[bin_key] = {
                    "sample_size": data["predictions"],
                    "accuracy": round(accuracy, 3),
                    "raw_confidence_bin": raw_conf_range,
                    "overconfident": accuracy < float(raw_conf_range.split("-")[0]) / 100,
                }
        return report

    def get_overall_accuracy(self, source: str = None) -> Tuple[float, int]:
        """Overall accuracy across all bins."""
        total_pred = 0
        total_correct = 0
        for bin_key, data in self.calibration_bins.items():
            if source and not bin_key.startswith(source):
                continue
            total_pred += data["predictions"]
            total_correct += data["correct"]

        if total_pred == 0:
            return 0.5, 0
        return round(total_correct / total_pred, 4), total_pred

    def _get_bin_key(self, confidence: float, source: str) -> str:
        """Map confidence to a calibration bin."""
        # Bins: 50-60, 60-70, 70-80, 80-90, 90-100
        bin_start = int(confidence * 10) * 10
        bin_end = bin_start + 10
        bin_start = max(50, min(90, bin_start))
        bin_end = bin_start + 10
        return f"{source}_{bin_start}-{bin_end}"

    def _load_history(self):
        """Load calibration history from file."""
        try:
            if os.path.exists(self.history_file):
                with open(self.history_file, "r") as f:
                    self.calibration_bins = json.load(f)
        except Exception:
            self.calibration_bins = {}

    def _save_history(self):
        """Save calibration history to file."""
        try:
            os.makedirs(os.path.dirname(self.history_file), exist_ok=True)
            with open(self.history_file, "w") as f:
                json.dump(self.calibration_bins, f, indent=2)
        except Exception:
            pass
