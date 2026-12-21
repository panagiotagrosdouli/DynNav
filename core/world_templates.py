# world_templates.py
from __future__ import annotations
import numpy as np
from typing import Tuple, Dict

Coord = Tuple[int, int]


def _risk_grid(grid):
    result = np.asarray(grid, dtype=float).copy()
    if result.ndim != 2 or not result.size:
        raise ValueError("world grid must be nonempty and two-dimensional")
    finite = result[np.isfinite(result)]
    if np.any((finite < 0) | (finite > 1)):
        raise ValueError("finite risk values must be in [0, 1]")
    return result


def _risk_values(*values):
    if not all(np.isfinite(v) and 0 <= v <= 1 for v in values):
        raise ValueError("risk values must be finite in [0, 1]")


def base_world(unc_grid: np.ndarray):
    free_mask = np.isfinite(unc_grid)
    return free_mask


# --------------------------------------------------
# 1) Bottleneck world (wrapper γύρω από αυτό που έχεις)
# --------------------------------------------------
def world_bottleneck(I_grid: np.ndarray, wall_I=0.95, door_I=0.6, thickness=2):
    _risk_values(wall_I, door_I)
    if not isinstance(thickness, (int, np.integer)) or thickness < 1:
        raise ValueError("thickness must be a positive integer")
    I = _risk_grid(I_grid)
    h, w = I.shape

    wall_cols = (max(0, w // 2 - thickness), min(w, w // 2 + thickness))
    door_rows = (max(0, h // 2 - 2), min(h, h // 2 + 2))

    for c in range(wall_cols[0], wall_cols[1]):
        for r in range(h):
            I[r, c] = wall_I

    for r in range(door_rows[0], door_rows[1]):
        for c in range(wall_cols[0], wall_cols[1]):
            I[r, c] = door_I

    I[~np.isfinite(I_grid)] = np.asarray(I_grid)[~np.isfinite(I_grid)]
    meta = {
        "type": "bottleneck",
        "wall_I": wall_I,
        "door_I": door_I,
        "wall_cols": wall_cols,
        "door_rows": door_rows,
    }
    return I, meta


# --------------------------------------------------
# 2) Cul-de-sac world (trap)
# --------------------------------------------------
def world_culdesac(I_grid: np.ndarray, trap_I=0.9):
    _risk_values(trap_I)
    I = _risk_grid(I_grid)
    h, w = I.shape

    # vertical corridor
    if not h or not w:
        return I, {"type": "culdesac", "trap_I": trap_I}
    x = w // 2
    for r in range(h // 4, 3 * h // 4):
        I[r, x] = trap_I

    # dead-end pocket
    for r in range(3 * h // 4, min(h, 3 * h // 4 + 4)):
        for c in range(max(0, x - 3), min(w, x + 3)):
            I[r, c] = trap_I

    I[~np.isfinite(I_grid)] = np.asarray(I_grid)[~np.isfinite(I_grid)]
    meta = {
        "type": "culdesac",
        "trap_I": trap_I,
    }
    return I, meta


# --------------------------------------------------
# 3) Noisy corridor (gradual irreversibility)
# --------------------------------------------------
def world_noisy_corridor(I_grid: np.ndarray, I_min=0.3, I_max=0.9):
    I = np.asarray(I_grid, dtype=float).copy()
    h, w = I.shape

    x0 = w // 3
    x1 = 2 * w // 3

    for c in range(x0, x1):
        alpha = (c - x0) / max(1, (x1 - x0))
        val = I_min + alpha * (I_max - I_min)
        I[:, c] = np.maximum(I[:, c], val)

    meta = {
        "type": "noisy_corridor",
        "I_min": I_min,
        "I_max": I_max,
    }
    return I, meta
