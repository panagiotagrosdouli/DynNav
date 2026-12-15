# risk_weighted_planner.py
from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Tuple
import heapq
import numpy as np

Coord = Tuple[int, int]  # INTERNAL: (y, x)


@dataclass
class RiskAStarResult:
    success: bool
    path: List[Coord]
    cost: float
    expansions: int
    reason: str


def manhattan(a: Coord, b: Coord) -> float:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def reconstruct_path(came_from: Dict[Coord, Coord], start: Coord, goal: Coord) -> List[Coord]:
    cur = goal
    path = [cur]
    while cur != start:
        cur = came_from[cur]
        path.append(cur)
    path.reverse()
    return path


def astar_risk_weighted(
    free_mask: np.ndarray,
    I_grid: np.ndarray,
    start: Coord,
    goal: Coord,
    lam: float = 1.0,
    step_cost: float = 1.0,
    risk_agg: str = "sum",
) -> RiskAStarResult:
    """
    Risk-weighted A* baseline.

    Objective:
      J = geo + lam * risk
    where geo = step_cost * (#steps)

    risk_agg="sum": risk = sum(I_grid[y,x] along path)
    risk_agg="max": risk = max(I_grid[y,x] along path)   (exact threshold enumeration)

    INTERNAL coordinate convention: (y, x).
    """
    free_mask = np.asarray(free_mask, dtype=bool)
    I_grid = np.asarray(I_grid, dtype=float)
    if free_mask.ndim != 2 or free_mask.shape != I_grid.shape:
        raise ValueError("free mask and risk grid must have matching 2-D shapes")
    if not np.isfinite(lam) or lam < 0 or not np.isfinite(step_cost) or step_cost <= 0:
        raise ValueError("lambda must be finite and nonnegative; step cost positive")
    if np.any(~np.isfinite(I_grid[free_mask])) or np.any(I_grid[free_mask] < 0):
        raise ValueError("free cells must have finite nonnegative risk")
    if risk_agg not in ("sum", "max"):
        raise ValueError("risk_agg must be sum or max")
    h, w = free_mask.shape
    sy, sx = start
    gy, gx = goal

    if not (0 <= sy < h and 0 <= sx < w and 0 <= gy < h and 0 <= gx < w):
        return RiskAStarResult(False, [], float("inf"), 0, "start/goal out of bounds")

    if not free_mask[sy, sx]:
        return RiskAStarResult(False, [], float("inf"), 0, "start not free")
    if not free_mask[gy, gx]:
        return RiskAStarResult(False, [], float("inf"), 0, "goal not free")

    # For max aggregation, search each distinct allowed maximum risk.
    # A shortest geometric path under each threshold suffices for the
    # global minimum of length + lambda * maximum cell risk.
    if risk_agg == "max":
        best = None
        expansions = 0
        for threshold in np.unique(I_grid[free_mask]):
            if threshold < max(I_grid[start], I_grid[goal]):
                continue
            allowed = free_mask & (I_grid <= threshold)
            candidate = astar_risk_weighted(allowed, I_grid, start, goal, 0.0, step_cost, "sum")
            expansions += candidate.expansions
            if candidate.success:
                cost = candidate.cost + lam * max(float(I_grid[cell]) for cell in candidate.path)
                if best is None or cost < best.cost:
                    best = RiskAStarResult(True, candidate.path, cost, 0, "ok")
        if best is None:
            return RiskAStarResult(False, [], float("inf"), expansions, "no path (soft risk)")
        best.expansions = expansions
        return best

    g = {start: lam * float(I_grid[start])}
    parents = {}
    queue = [(g[start] + step_cost * manhattan(start, goal), g[start], start)]
    expansions = 0
    while queue:
        _, current_cost, cur = heapq.heappop(queue)
        if current_cost > g[cur]:
            continue
        expansions += 1
        if cur == goal:
            return RiskAStarResult(True, reconstruct_path(parents, start, goal), current_cost, expansions, "ok")
        y, x = cur
        for ny, nx in ((y-1,x), (y+1,x), (y,x-1), (y,x+1)):
            if not (0 <= ny < h and 0 <= nx < w and free_mask[ny, nx]):
                continue
            nxt = (ny, nx)
            new_cost = current_cost + step_cost + lam * float(I_grid[nxt])
            if new_cost < g.get(nxt, float("inf")):
                g[nxt] = new_cost
                parents[nxt] = cur
                heapq.heappush(queue, (new_cost + step_cost * manhattan(nxt, goal), new_cost, nxt))
    return RiskAStarResult(False, [], float("inf"), expansions, "no path (soft risk)")


# =========================
# Risk-budget wrapper (NEW)
# =========================
def path_risk_sum(path, risk_grid):
    return sum(float(risk_grid[y, x]) for x, y in path)


def path_length_l2(path):
    return sum(float(np.hypot(b[0]-a[0], b[1]-a[1])) for a, b in zip(path, path[1:]))


def _adapter_plan_with_lambda(start, goal, lam, risk_grid):
    """
    Public convention for wrapper/demo: start/goal are (x, y).
    Internally, astar_risk_weighted expects (y, x). We convert both ways.
    Returns path as (x, y).
    """
    I_grid = risk_grid
    free_mask = np.isfinite(I_grid)

    sx, sy = start
    gx, gy = goal
    start_yx = (int(sy), int(sx))
    goal_yx = (int(gy), int(gx))

    res = astar_risk_weighted(
        free_mask=free_mask,
        I_grid=I_grid,
        start=start_yx,
        goal=goal_yx,
        lam=float(lam),
        step_cost=1.0,
        risk_agg="sum",
    )

    if res is None or not res.success:
        return None

    return [(int(x), int(y)) for (y, x) in res.path]


def plan_under_risk_budget(
    start,
    goal,
    risk_grid,
    B,
    plan_with_lambda_fn=_adapter_plan_with_lambda,
    lambda0=1.0,
    eta=0.5,
    max_dual_iters=15,
):
    """
    Dual-ascent style loop to satisfy risk(path) <= B.

    start/goal are (x, y) for convenience.
    """
    lam = float(lambda0)
    best = None

    for k in range(int(max_dual_iters)):
        path = plan_with_lambda_fn(start, goal, lam, risk_grid)

        if path is None or len(path) == 0:
            lam = max(0.0, lam + 1.0)
            continue

        R = path_risk_sum(path, risk_grid)
        L = path_length_l2(path)

        if R <= float(B):
            if best is None or (L, R) < (best["L"], best["R"]):
                best = {"path": path, "L": L, "R": R, "B": float(B), "lambda": lam, "iters": k + 1}
            lam = max(0.0, lam * 0.7)
        else:
            lam = max(0.0, lam + float(eta) * (R - float(B)))

    return best
