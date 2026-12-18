from pathlib import Path
import sys

BUILD_DIR = Path(__file__).resolve().parents[1] / "build it"
if str(BUILD_DIR) not in sys.path:
    sys.path.insert(0, str(BUILD_DIR))

from caching_cost import (
    CostTracker,
    SemanticCache,
    calculate_cost,
    cosine_similarity,
    simple_embed,
)

__all__ = [
    "CostTracker",
    "SemanticCache",
    "calculate_cost",
    "cosine_similarity",
    "simple_embed",
]
