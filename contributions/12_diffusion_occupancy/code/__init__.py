"""C12 Diffusion Occupancy — code package."""

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from diffusion_occupancy import (  # noqa: E402
    DiffusionOccupancyConfig,
    DiffusionOccupancyPredictor,
    ScoreNetwork,
    cosine_beta_schedule,
)
from risk_map_evaluator import (  # noqa: E402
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
