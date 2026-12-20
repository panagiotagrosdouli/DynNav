"""Information-gain utilities for active navigation."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from numbers import Integral, Real

from dynnav.core.navigation_state import GridCell


def _validate_cell(cell: GridCell, name: str) -> None:
    try:
        values = tuple(cell)
    except TypeError as exc:
        raise ValueError(f"{name} must be an integer coordinate pair") from exc
    if len(values) != 2 or any(isinstance(value, bool) or not isinstance(value, Integral) for value in values):
        raise ValueError(f"{name} must be an integer coordinate pair")


def binary_entropy(probability: float) -> float:
    """Return Bernoulli entropy in bits."""
    if (
        not isinstance(probability, Real)
        or isinstance(probability, bool)
        or not math.isfinite(float(probability))
        or not 0.0 <= float(probability) <= 1.0
    ):
        raise ValueError(f"probability must be finite and in [0, 1], got {probability!r}")
    probability = float(probability)
    if probability in (0.0, 1.0):
        return 0.0
    return -probability * math.log2(probability) - (1.0 - probability) * math.log2(1.0 - probability)


def expected_information_gain(
    path: Sequence[GridCell],
    occupancy_belief: Mapping[GridCell, float],
    sensor_radius: int = 1,
) -> float:
    """Estimate normalized map information gain along a path."""
    if isinstance(sensor_radius, bool) or not isinstance(sensor_radius, Integral) or sensor_radius < 0:
        raise ValueError("sensor_radius must be a nonnegative integer")
    if len(path) == 0 or not occupancy_belief:
        return 0.0

    visible: set[GridCell] = set()
    for index, cell in enumerate(path):
        _validate_cell(cell, f"path[{index}]")
        x, y = tuple(cell)
        for dx in range(-sensor_radius, sensor_radius + 1):
            for dy in range(-sensor_radius, sensor_radius + 1):
                if abs(dx) + abs(dy) <= sensor_radius:
                    candidate = (int(x + dx), int(y + dy))
                    if candidate in occupancy_belief:
                        visible.add(candidate)

    if not visible:
        return 0.0

    entropy_sum = math.fsum(binary_entropy(occupancy_belief[cell]) for cell in visible)
    return entropy_sum / len(visible)
