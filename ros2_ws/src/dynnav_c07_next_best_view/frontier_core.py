"""C07 candidate extraction from a partially observed static occupancy grid.

Grid values: -1 unknown, 0 known free, 100 known occupied; other values
are treated as blocked, never as free. Cells use row/column coordinates.
No actuation. The canonical C07 scorer is installed alongside this file.
"""

import math
from collections import deque
from numbers import Integral

import numpy as np

try:
    from .nbv_scoring import ViewCandidate, score_candidates
except ImportError:
    from nbv_scoring import ViewCandidate, score_candidates


def distances(free, start):
    h, w = free.shape
    d = np.full((h, w), -1, dtype=np.int32)
    if not free[start]:
        return d
    d[start] = 0
    q = deque([start])
    while q:
        r, c = q.popleft()
        for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if 0 <= nr < h and 0 <= nc < w and free[nr, nc] and d[nr, nc] < 0:
                d[nr, nc] = d[r, c] + 1
                q.append((nr, nc))
    return d


def evaluate(grid, current, base, resolution, *, max_candidates=64, max_return_m=12.0):
    """Rank reachable frontiers; hard return-budget filter before C07 scoring.

    Gain = four-neighbor unknown count, not expected sensor entropy.
    Risk = fraction of eight-neighbor cells that are blocked or outside.
    Returnability proxy = 1/(1+return distance in metres).
    Connectivity is unavailable and constant zero. Current and base must
    be in known-free cells. The static graph is not a continuous-space
    clearance or safety certificate.
    """
    g = np.asarray(grid)
    if g.ndim != 2 or not g.size or g.size > 250_000 or g.dtype.kind not in "iu" or np.any((g < -1) | (g > 100)):
        raise ValueError("invalid occupancy grid")
    if (
        not math.isfinite(resolution)
        or resolution <= 0
        or not math.isfinite(max_return_m)
        or max_return_m < 0
        or type(max_candidates) is not int
        or not 1 <= max_candidates <= 256
    ):
        raise ValueError("invalid C07 configuration")
    h, w = g.shape

    def cell(p):
        r, c = p
        if not all(isinstance(x, Integral) and not isinstance(x, bool | np.bool_) for x in p):
            raise ValueError("integer coordinates required")
        if not 0 <= r < h or not 0 <= c < w:
            raise ValueError("cell outside grid")
        return int(r), int(c)

    current, base = cell(current), cell(base)
    free = g == 0
    if not free[current] or not free[base]:
        return {"status": "HOLD", "reason": "current_or_base_not_observed_free", "candidates": []}
    d, retreat = distances(free, current), distances(free, base)
    if retreat[current] < 0:
        return {"status": "HOLD", "reason": "base_disconnected", "candidates": []}
    unknown = np.pad(g == -1, 1, constant_values=False)
    blocked = np.pad((g != 0) & (g != -1), 1, constant_values=True)
    gain = sum(
        unknown[1 + dr : 1 + dr + h, 1 + dc : 1 + dc + w].astype(np.int8)
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1))
    )
    risks = (
        sum(
            blocked[1 + dr : 1 + dr + h, 1 + dc : 1 + dc + w].astype(np.int8)
            for dr in (-1, 0, 1)
            for dc in (-1, 0, 1)
            if dr or dc
        )
        / 8.0
    )
    points = [(int(r), int(c)) for r, c in np.argwhere(free & (d > 0) & (gain > 0) & (retreat >= 0))]
    # Fixed ordering for bounded candidate pool, independent of method scores.
    points.sort(key=lambda p: (int(d[p]), p))
    points = points[:max_candidates]
    if not points:
        return {"status": "HOLD", "reason": "no_reachable_frontier", "candidates": []}
    candidates = []
    for p in points:
        distance = float(d[p]) * resolution
        back = float(retreat[p]) * resolution
        candidates.append(
            ViewCandidate(f"{p[0]},{p[1]}", float(gain[p]), distance, float(risks[p]), 1 / (1 + back), 0.0)
        )
    scored = score_candidates(candidates)
    rows = []
    for p, s in zip(points, scored, strict=False):
        rows.append(dict(s.to_dict(), cell=list(p), return_m=float(retreat[p]) * resolution))
    classic = max(rows, key=lambda a: a["classic_score"])
    admissible = [r for r in rows if r["return_m"] <= max_return_m]
    # The canonical safe score is used only after explicit return-budget gating.
    safe = max(admissible, key=lambda a: a["safe_score"]) if admissible else None
    for r in rows:
        r["selected_by_safe_unconstrained"] = r["selected_by_safe"]
        r["selected_by_safe"] = r is safe
    return {
        "status": "PROPOSAL" if safe else "HOLD",
        "reason": "ranked_static_frontiers" if safe else "return_budget_exhausted",
        "candidate_pool_size": len(rows),
        "classic": classic,
        "safe": safe,
        "candidates": rows,
        "connectivity_measured": False,
        "actuation_commanded": False,
    }
