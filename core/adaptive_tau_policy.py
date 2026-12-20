# adaptive_tau_policy.py
from __future__ import annotations
from dataclasses import dataclass
import numpy as np

Coord = tuple[int, int]


@dataclass
class AdaptiveTauConfig:
    tau_min: float = 0.70
    tau_max: float = 0.95
    # if True, trust is computed from local neighborhood mean I around start
    local_radius: int = 0
    eps: float = 1e-9

    def __post_init__(self):
        if not 0 <= self.tau_min <= self.tau_max <= 1:
            raise ValueError("invalid tau configuration")
        if not _is_nonnegative_integer(self.local_radius):
            raise ValueError("invalid tau configuration")


def _is_nonnegative_integer(value: int) -> bool:
    return isinstance(value, (int, np.integer)) and not isinstance(value, (bool, np.bool_)) and value >= 0


def clip(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def local_mean_I(I_grid: np.ndarray, s: Coord, r: int) -> float:
    I_grid = np.asarray(I_grid, dtype=float)
    if I_grid.ndim != 2:
        raise ValueError("irreversibility grid must be two-dimensional")
    y, x = s
    h, w = I_grid.shape
    if not all(_is_nonnegative_integer(v) for v in (r, y, x)) or not (y < h and x < w):
        raise ValueError("invalid local neighborhood")
    y0, y1 = max(0, y - r), min(h, y + r + 1)
    x0, x1 = max(0, x - r), min(w, x + r + 1)
    patch = I_grid[y0:y1, x0:x1]
    if not np.all(np.isfinite(patch)) or np.any((patch < 0.0) | (patch > 1.0)):
        raise ValueError("local irreversibility estimates must be finite in [0, 1]")
    return float(np.mean(patch))


def compute_self_trust(I_grid: np.ndarray, start: Coord, cfg: AdaptiveTauConfig) -> float:
    """
    Simple, interpretable proxy:
      trust S in [0,1], higher = more confident environment is recoverable.
    """
    I0 = local_mean_I(I_grid, start, cfg.local_radius)
    if not np.isfinite(I0):
        raise ValueError("irreversibility estimate must be finite")
    S = 1.0 - clip(I0, 0.0, 1.0)
    return clip(S, 0.0, 1.0)


def adaptive_tau_from_trust(S: float, cfg: AdaptiveTauConfig) -> float:
    """
    If trust is low (S small), request more permissive threshold (higher tau).
    tau_request = tau_min + (1-S)*(tau_max - tau_min)
    """
    if not np.isfinite(S):
        raise ValueError("trust must be finite")
    S = clip(float(S), 0.0, 1.0)
    tau = cfg.tau_min + (1.0 - S) * (cfg.tau_max - cfg.tau_min)
    return clip(float(tau), cfg.tau_min, cfg.tau_max)
