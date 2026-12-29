"""Causal Risk Attribution — C14 code module.

Convenience wrapper exposing the SCM (NavigationSCM, CausalNode) and
attribution evaluation utilities from the code/ subpackage.

All heavy logic lives in the root-level causal_risk.py and
causal_attribution_evaluator.py modules.
"""
from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from causal_risk import (  # noqa: E402  # re-export
    CausalNode,
    NavigationSCM,
    NodeType,
)
from causal_attribution_evaluator import (  # noqa: E402  # re-export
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
