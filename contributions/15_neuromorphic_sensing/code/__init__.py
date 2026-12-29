"""C15 neuromorphic sensing — package re-export."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from neuromorphic_sensing import (  # noqa: E402
    DVSEvent,
    DVSSimulator,
    DVSSimulatorConfig,
    LIFConfig,
    LIFNeuron,
    SNNObstacleDetector,
    event_to_time_surface,
)
from neuromorphic_benchmark import DetectionMetrics  # noqa: E402

__all__ = [
    "DVSEvent",
    "DVSSimulator",
    "DVSSimulatorConfig",
    "LIFConfig",
    "LIFNeuron",
    "SNNObstacleDetector",
    "event_to_time_surface",
    "DetectionMetrics",
]
