"""Diffusion Occupancy — C12 code module.

Convenience wrapper that exposes the full DiffusionOccupancyPredictor API
from the code/ subpackage, so experiment scripts can do:

    from contributions.12_diffusion_occupancy.code.diffusion_occupancy import (
        DiffusionOccupancyConfig, DiffusionOccupancyPredictor
    )

All heavy logic lives in the root-level diffusion_occupancy.py module.
"""
from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from diffusion_occupancy import (  # noqa: E402  # re-export
    DiffusionOccupancyConfig,
    DiffusionOccupancyPredictor,
    ScoreNetwork,
    cosine_beta_schedule,
)
from risk_map_evaluator import (  # noqa: E402  # re-export
    RiskMapMetrics,
    brier_score,
    evaluate_risk_map,
    high_risk_precision_recall,
    negative_log_likelihood,
)

__all__ = [
    "DiffusionOccupancyConfig",
    "DiffusionOccupancyPredictor",
    "ScoreNetwork",
    "cosine_beta_schedule",
    "RiskMapMetrics",
    "brier_score",
    "evaluate_risk_map",
    "high_risk_precision_recall",
    "negative_log_likelihood",
]
