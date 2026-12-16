"""Experimental exact enumerators using query-local static adjacency."""
from collections import defaultdict, deque
from itertools import product


def _connectivity(grid, start, safe_cells, *, lazy=False):
    # Only topology affects the reference reachability predicate.
    if not grid.passable(start):
        return lambda closed: False
    safe = {v for v in safe_cells if grid.passable(v)}
    if not safe:
        return lambda closed: False
    adj = {} if lazy else {v: grid.neighbors4(v) for x in range(grid.width) for y in range(grid.height)
                          if grid.passable(v := (x, y))}

    def reachable(closed):
        if start in closed or not safe.difference(closed):
            return False
        seen = {start}
        queue = deque([start])
        while queue:
            v = queue.popleft()
            if v in safe:
                return True
            if v not in adj:
                adj[v] = grid.neighbors4(v)
            for u in adj[v]:
                if u not in seen and u not in closed:
                    seen.add(u)
                    queue.append(u)
        return False

    return reachable


def exact_independent_candidate(grid, start, safe_cells, hazard, *, max_hazard_cells=16, lazy=False):
    grid.validate()
    hazard.validate(grid)
    if type(max_hazard_cells) is not int or max_hazard_cells < 0:
        raise ValueError('max_hazard_cells must be a non-negative integer')
    cells = sorted(v for v in hazard.closure_probability if v != start)
    if len(cells) > max_hazard_cells:
        raise ValueError(f'exact enumeration limited to {max_hazard_cells} hazard cells; got {len(cells)}')
    reachable = _connectivity(grid, start, safe_cells, lazy=lazy)
    probabilities = [float(hazard.closure_probability[v]) for v in cells]
    result = 0.0
    for flags in product((False, True), repeat=len(cells)):
        mass = 1.0
        closed = set()
        for v, p, flag in zip(cells, probabilities, flags, strict=True):
            mass *= p if flag else 1.0 - p
            if flag:
                closed.add(v)
        if mass and reachable(closed):
            result += mass
    return min(1.0, max(0.0, result))


def exact_joint_candidate(grid, start, safe_cells, hazard, *, max_hazard_cells=16, lazy=False):
    grid.validate()
    hazard.validate(grid)
    if max_hazard_cells < 0:
        raise ValueError('max_hazard_cells must be non-negative')
    count = len(hazard.closure_cells - {start})
    if count > max_hazard_cells:
        raise ValueError(f'exact enumeration limited to {max_hazard_cells} hazard cells; got {count}')
    conditioned = defaultdict(float)
    for closed, mass in hazard.realization_probability.items():
        if start not in closed:
            conditioned[closed - {start}] += float(mass)
    normalization = sum(conditioned.values())
    if normalization <= 0.0:
        raise ValueError('cannot condition current cell as usable: joint model assigns it zero probability')
    reachable = _connectivity(grid, start, safe_cells, lazy=lazy)
    result = 0.0
    for closed, mass in conditioned.items():
        p = mass / normalization
        if p and reachable(closed):
            result += p
    return min(1.0, max(0.0, result))
