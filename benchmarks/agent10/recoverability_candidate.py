"""Experimental exact structural recoverability map; not a production replacement."""
import math

from dynnav.planners.grid_map import GridMap
from dynnav.recoverability import RecoverabilityState, RecoverabilityWeights


def linear_map(grid: GridMap, safe_cells: set, weights=None):
    cells = [(x, y) for x in range(grid.width) for y in range(grid.height)
             if grid.passable((x, y))]
    weights = weights or RecoverabilityWeights()
    weights.validate()
    if not cells:
        return {}
    valid_safe = {s for s in safe_cells if grid.in_bounds(s) and grid.passable(s)}
    adj = {v: grid.neighbors4(v) for v in cells}
    discovery, low, branches, safe_return = {}, {}, {}, {}
    for root in cells:
        if root in discovery:
            continue
        discovery[root] = low[root] = len(discovery)
        branches[root] = 0
        members = [root]
        stack = [(root, None, iter(adj[root]))]
        while stack:
            v, parent, neighbors = stack[-1]
            u = next(neighbors, None)
            if u is None:
                stack.pop()
                if parent is not None:
                    low[parent] = min(low[parent], low[v])
                    if low[v] >= discovery[parent]:
                        branches[parent] += 1
                continue
            if u == parent:
                continue
            if u in discovery:
                low[v] = min(low[v], discovery[u])
                continue
            discovery[u] = low[u] = len(discovery)
            branches[u] = 1  # parent-side component after deletion
            members.append(u)
            stack.append((u, v, iter(adj[u])))
        failure = 0.0 if any(v in valid_safe for v in members) else 1.0
        for v in members:
            safe_return[v] = failure
    scale = max(weights.escape_deficit, weights.bottleneck_exposure, weights.return_failure)
    a, b, c = (weights.escape_deficit / scale, weights.bottleneck_exposure / scale,
               weights.return_failure / scale)
    total = math.fsum((a, b, c))
    result = {}
    for v in cells:
        options = branches[v]
        deficit = 1.0 / (1.0 + float(options))
        degree = len(adj[v])
        bottleneck = 1.0 if degree <= 1 else (0.75 if degree == 2 else (0.25 if degree == 3 else 0.0))
        failure = safe_return[v]
        score = math.fsum((a * deficit, b * bottleneck, c * failure)) / total
        result[v] = RecoverabilityState(options, deficit, bottleneck, failure, score)
    return result
