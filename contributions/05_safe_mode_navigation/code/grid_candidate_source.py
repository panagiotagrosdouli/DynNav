"""C01 path generation for C03 candidate metrics on a static observed grid."""
from collections import deque
from dataclasses import dataclass
from importlib import import_module
import math
from numbers import Integral

import numpy as np

c01 = import_module("contributions.01_learned_astar.code.ergo_optimal")


@dataclass(frozen=True)
class GridCandidate:
    name: str
    length_m: float
    min_clearance_m: float
    risk_samples: tuple[float, ...]
    path_rc: tuple[tuple[int, int], ...]
    expansions: int
    predictor_calls: int


def clearance_lower_bound(free, resolution):
    """L-infinity distance to blocked/outside cells, minus one cell.

    This bounds Euclidean clearance along adjacent cell-center segments
    to closed blocked cell squares, not continuous robot motion safety.
    """
    padded = np.pad(free, 1, constant_values=False)
    h, w = padded.shape
    dist = np.full((h, w), -1, dtype=np.int32)
    queue = deque()
    for r, c in np.argwhere(~padded):
        r, c = int(r), int(c)
        dist[r, c] = 0
        queue.append((r, c))
    while queue:
        r, c = queue.popleft()
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                nr, nc = r + dr, c + dc
                if 0 <= nr < h and 0 <= nc < w and dist[nr, nc] < 0:
                    dist[nr, nc] = dist[r, c] + 1
                    queue.append((nr, nc))
    return np.maximum(dist[1:-1, 1:-1] - 1, 0) * resolution


def generate(free_mask, risk_grid, start_rc, goal_rc, resolution_m, *,
             caps=(1.0, 0.5, 0.25), clearance_floor_m=0.0,
             predict=None, budget=0):
    """Shortest paths in nested masks; caps are illustrative, not probabilities.

    Unknown cells must be false in free_mask. Risk samples are supplied
    normalized scores. A predictor, if provided, uses C01's (x,y) contract.
    No trained model is loaded implicitly. Distinct paths are retained once.
    """
    free = np.asarray(free_mask)
    risk = np.asarray(risk_grid, dtype=float)
    if (free.ndim != 2 or not free.size or free.size > 250_000
            or free.dtype.kind != "b" or risk.shape != free.shape
            or not np.isfinite(risk).all() or np.any((risk < 0) | (risk > 1))):
        raise ValueError("invalid or oversized grid")
    if (not math.isfinite(resolution_m) or resolution_m <= 0
            or not math.isfinite(clearance_floor_m) or clearance_floor_m < 0
            or type(budget) is not int or budget < 0):
        raise ValueError("invalid geometry or budget")
    caps = tuple(float(v) for v in caps)
    if not caps or len(caps) > 16 or len(set(caps)) != len(caps) or any(
            not math.isfinite(v) or not 0 <= v <= 1 for v in caps):
        raise ValueError("invalid risk caps")

    def cell(p):
        r, c = p
        if (not all(isinstance(v, Integral) and not isinstance(v, (bool, np.bool_))
                    for v in (r, c)) or not 0 <= r < free.shape[0]
                or not 0 <= c < free.shape[1]):
            raise ValueError("invalid row/column endpoint")
        return int(r), int(c)

    start, goal = cell(start_rc), cell(goal_rc)
    clearance = clearance_lower_bound(free, resolution_m)
    candidates, seen = [], set()
    for cap in caps:
        allowed = free & (risk <= cap) & (clearance >= clearance_floor_m)
        if not allowed[start] or not allowed[goal]:
            continue
        result = c01.search((~allowed).astype(np.uint8), start[::-1], goal[::-1],
                            predict, budget=budget)
        if result.path is None:
            continue
        path = tuple((y, x) for x, y in result.path)
        if path in seen:
            continue
        seen.add(path)
        candidates.append(GridCandidate(
            f"c01_cap_{cap:.17g}", (len(path)-1)*resolution_m,
            min(float(clearance[p]) for p in path),
            tuple(float(risk[p]) for p in path), path,
            result.expansions, result.neural_calls))
    return tuple(candidates)
