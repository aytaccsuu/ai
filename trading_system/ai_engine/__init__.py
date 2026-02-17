"""
AI Engine Package
Tüm AI karar motorları ve yardımcı bileşenler

Motorlar (öncelik sırasına göre):
  DeepSeekEngine       - Yerel Ollama üzerinden DeepSeek (ÜCRETSİZ & YEREL)
  GroqDecisionEngine   - Groq cloud API (ÜCRETSİZ bulut)
  LocalAIDecisionEngine- Kural tabanlı local AI (her zaman mevcut)
  ClaudeDecisionEngine - Anthropic Claude (ücretli, en güçlü analiz)
  HybridAIEngine       - Otomatik fallback: DeepSeek > Groq > Local

Yardımcı bileşenler:
  RegimeDetector         - Piyasa rejimi tespiti
  SignalValidationEngine - Sinyal confluence / conflict filtresi
  ConfidenceCalibrator   - Geçmiş doğruluğa göre güven kalibrasyonu
"""

from .local_decision_engine import LocalAIDecisionEngine
from .hybrid_ai_engine import HybridAIEngine
from .regime_detector import RegimeDetector
from .validation_engine import SignalValidationEngine
from .confidence_calibrator import ConfidenceCalibrator

# DeepSeek (opsiyonel - Ollama gerektirir)
try:
    from .deepseek_engine import DeepSeekEngine
except Exception:
    DeepSeekEngine = None

# Groq (opsiyonel - API key gerektirir)
try:
    from .groq_decision_engine import GroqDecisionEngine
except Exception:
    GroqDecisionEngine = None

# Claude (opsiyonel - ANTHROPIC_API_KEY gerektirir)
try:
    from .claude_decision_engine import ClaudeDecisionEngine
except Exception:
    ClaudeDecisionEngine = None

__all__ = [
    "LocalAIDecisionEngine",
    "HybridAIEngine",
    "RegimeDetector",
    "SignalValidationEngine",
    "ConfidenceCalibrator",
    "DeepSeekEngine",
    "GroqDecisionEngine",
    "ClaudeDecisionEngine",
]
