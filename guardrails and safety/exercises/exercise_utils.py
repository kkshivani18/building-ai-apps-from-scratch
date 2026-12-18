from pathlib import Path
import sys

BUILD_DIR = Path(__file__).resolve().parents[1] / "build it"
if str(BUILD_DIR) not in sys.path:
    sys.path.insert(0, str(BUILD_DIR))

from guardrail_core import (  # pyright: ignore[reportMissingImports]
    GuardrailMonitor,
    GuardrailPipeline,
    GuardrailResult,
    SlidingWindowRateLimiter,
    check_relevance,
    detect_encoded_injection,
    detect_injection,
    detect_pii,
    find_unsupported_sentences,
    scrub_pii_from_output,
)

__all__ = [
    "GuardrailMonitor",
    "GuardrailPipeline",
    "GuardrailResult",
    "SlidingWindowRateLimiter",
    "check_relevance",
    "detect_encoded_injection",
    "detect_injection",
    "detect_pii",
    "find_unsupported_sentences",
    "scrub_pii_from_output",
]
