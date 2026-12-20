"""Risk and uncertainty utilities for belief-space navigation."""

from __future__ import annotations

import numpy as np


def cvar(samples: np.ndarray, alpha: float = 0.9) -> float:
    """Compute Conditional Value-at-Risk for finite cost samples.

    Empirical CVaR averages the worst (1-alpha) probability mass, including
    a fractional boundary sample when necessary. In this
    repository it is used as a conservative summary of collision or traversal
    costs under map uncertainty.
    """
    if not 0.0 < alpha < 1.0:
        raise ValueError("alpha must be in (0, 1)")
    values = np.asarray(samples, dtype=float).ravel()
    if values.size == 0:
        return 0.0
    if not np.all(np.isfinite(values)):
        raise ValueError("CVaR samples must be finite")
    ordered = np.sort(values)[::-1]
    mass = (1.0 - alpha) * values.size
    whole = int(mass)
    fraction = mass - whole
    total = float(ordered[:whole].sum())
    if fraction > 0.0 and whole < values.size:
        total += fraction * float(ordered[whole])
    return total / mass


def entropy(probability: np.ndarray) -> np.ndarray:
    """Return Bernoulli entropy for occupancy probabilities."""
    p = np.asarray(probability, dtype=float)
    if not np.all(np.isfinite(p)) or np.any((p < 0.0) | (p > 1.0)):
        raise ValueError("probabilities must be finite in [0, 1]")
    from scipy.special import entr

    return entr(p) + entr(1.0 - p)


def mission_risk(path_probabilities: list[float], alpha: float = 0.9) -> float:
    """Independent-cell collision proxy, not a calibrated mission probability.

    This assumes independent occupancy events and is not valid for correlated
    hazards without a separate model. The CVaR term summarizes cell scores.
    """
    if not 0.0 < alpha < 1.0:
        raise ValueError("alpha must be in (0, 1)")
    samples = np.asarray(path_probabilities, dtype=float)
    if samples.ndim != 1:
        raise ValueError("path probabilities must be one-dimensional")
    if samples.size == 0:
        return 1.0
    if not np.all(np.isfinite(samples)) or np.any((samples < 0.0) | (samples > 1.0)):
        raise ValueError("path probabilities must be finite in [0, 1]")
    if np.any(samples == 1.0):
        return 1.0
    collision_probability = float(-np.expm1(np.log1p(-samples).sum()))
    return max(collision_probability, cvar(samples, alpha=alpha))


def propagate_uncertainty(
    occupancy: np.ndarray,
    process_noise: float = 0.02,
) -> np.ndarray:
    """Apply a lightweight uncertainty propagation step.

    This is a deterministic prototype, not a replacement for a full Bayesian
    mapper. It drifts probabilities toward maximum uncertainty to emulate stale
    or unobserved map cells between perception updates.
    """
    grid = np.asarray(occupancy, dtype=float)
    if not np.isfinite(process_noise) or not 0.0 <= process_noise <= 1.0:
        raise ValueError("process_noise must be finite in [0, 1]")
    if not np.all(np.isfinite(grid)) or np.any((grid < 0.0) | (grid > 1.0)):
        raise ValueError("occupancy must be finite in [0, 1]")
    return grid + process_noise * (0.5 - grid)
