"""Call Center QA Scorecard & Compliance AI (portfolio demo, synthetic data)."""
from .models import Call, Turn
from .redact import redact_call, redact_text
from .scorecard import OfflineScorer, score_call

__all__ = ["Call", "Turn", "OfflineScorer", "score_call", "redact_call", "redact_text"]
__version__ = "1.0.0"
