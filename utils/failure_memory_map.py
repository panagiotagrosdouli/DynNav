"""Decaying historical failure evidence; coordinates are (row, column)."""
from __future__ import annotations

from numbers import Integral

import numpy as np


class FailureMemoryMap:
    def __init__(self, shape, decay=0.98):
        if len(shape) != 2 or any(not isinstance(n, Integral) or n <= 0 for n in shape):
            raise ValueError("shape must have two positive dimensions")
        if not np.isfinite(decay) or not 0 <= decay <= 1:
            raise ValueError("decay must be in [0,1]")
        self.M = np.zeros(shape, dtype=float)
        self.decay = float(decay)

    def update_episode(self, trajectory_cells, failed: bool, weight=1.0):
        """Preserve one increment per visit; validate the full trajectory before mutation."""
        if not np.isfinite(weight) or weight < 0:
            raise ValueError("invalid failure weight")
        cells = []
        if failed:
            for row, col in trajectory_cells:
                if not all(isinstance(v, Integral) for v in (row,col)) or not (0 <= row < self.M.shape[0] and 0 <= col < self.M.shape[1]):
                    raise ValueError("trajectory cell outside memory map")
                cells.append((row,col))
        self.M *= self.decay
        for cell in cells:
            self.M[cell] += weight

    def normalized(self, eps=1e-9):
        if not np.isfinite(eps) or eps <= 0:
            raise ValueError("eps must be positive")
        maximum = float(self.M.max())
        return np.zeros_like(self.M) if maximum < eps else self.M / maximum
