"""C14 Causal Risk Attribution — code package."""

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from causal_risk import (  # noqa: E402
    CausalNode,
    NavigationSCM,
    NodeType,
)
from causal_attribution_evaluator import (  # noqa: E402
    AttributionCase,
    AttributionResult,
    evaluate_attribution_case,
    summarize_attribution_results,
)

__all__ = [
    "CausalNode",
    "NavigationSCM",
    "NodeType",
    "AttributionCase",
    "AttributionResult",
    "evaluate_attribution_case",
    "summarize_attribution_results",
]
