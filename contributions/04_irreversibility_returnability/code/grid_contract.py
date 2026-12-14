"""Shared input contracts for C04 grid planners (row, column coordinates)."""
import math
from numbers import Integral
import numpy as np


def grids(free_mask, *scores):
    free = np.asarray(free_mask)
    if free.ndim != 2 or not free.size or free.dtype.kind != "b":
        raise ValueError("free_mask must be a nonempty 2-D boolean grid")
    arrays = tuple(np.asarray(score, dtype=float) for score in scores)
    for score in arrays:
        if score.shape != free.shape or not np.isfinite(score).all() or np.any((score < 0) | (score > 1)):
            raise ValueError("score grids must match free_mask and be finite in [0,1]")
    return (free, *arrays)


def coord(point, shape):
    try:
        y, x = point
    except (TypeError, ValueError):
        return False
    return (isinstance(y, Integral) and not isinstance(y, (bool, np.bool_))
            and isinstance(x, Integral) and not isinstance(x, (bool, np.bool_))
            and 0 <= y < shape[0] and 0 <= x < shape[1])


def unit(value, name):
    if not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError(f"{name} must be finite in [0,1]")


def positive(value, name, allow_zero=False):
    if not math.isfinite(value) or value < 0 or (not allow_zero and value == 0):
        raise ValueError(f"{name} must be finite and {'nonnegative' if allow_zero else 'positive'}")
