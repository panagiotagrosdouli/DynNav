"""Shared C05 proximity proxy, not a calibrated collision probability."""
from __future__ import annotations

import math

import numpy as np


def proximity_proxy(ranges, range_min, range_max):
    """Return bounded risk proxy and lower-decile valid range in meters."""
    if not (math.isfinite(range_min) and math.isfinite(range_max) and 0 <= range_min < range_max):
        return 1.0, None
    valid = np.asarray(ranges, dtype=float)
    valid = valid[np.isfinite(valid) & (valid >= range_min) & (valid <= range_max)]
    if not len(valid):
        return 1.0, None
    q10 = float(np.quantile(valid, 0.1))
    risk = float(np.clip((2.0 - q10) / 1.5, 0.0, 1.0))
    return risk, q10
