"""Numerical helpers for offline trajectory visualization, not collision checking."""
import numpy as np


def moving_average(values, window):
    x = np.asarray(values, dtype=float)
    if x.ndim != 1 or not np.all(np.isfinite(x)) or not isinstance(window, (int, np.integer)) or window < 1:
        raise ValueError("expected finite 1-D values and positive integer window")
    if len(x) < 3 or window < 2:
        return x.copy()
    window = min(window + (window % 2 == 0), len(x) if len(x)%2 else len(x)-1)
    if window == 1:
        return x.copy()
    pad = window//2
    result = np.convolve(np.pad(x,pad,mode="edge"),np.ones(window)/window,mode="valid")
    result[0],result[-1]=x[0],x[-1]
    return result
