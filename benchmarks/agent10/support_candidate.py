"""Experimental exact support reduction; production estimators remain unchanged."""
from itertools import product

from benchmarks.agent10.hazard_candidate import _connectivity
from dynnav.recoverability_belief import _can_reach_safe_region


def independent_support(grid, start, safe_cells, hazard, *, max_hazard_cells=16):
    grid.validate()
    hazard.validate(grid)
    if type(max_hazard_cells) is not int or max_hazard_cells < 0:
        raise ValueError('max_hazard_cells must be a non-negative integer')
    cells = sorted(v for v in hazard.closure_probability if v != start)
    if len(cells) > max_hazard_cells:
        raise ValueError(f'exact enumeration limited to {max_hazard_cells} hazard cells; got {len(cells)}')
    if not cells:
        return float(_can_reach_safe_region(grid, start, safe_cells))
    probabilities = [float(hazard.closure_probability[v]) for v in cells]
    choices = [(False,) if p == 0.0 else (True,) if p == 1.0 else (False, True) for p in probabilities]
    reachable = _connectivity(grid, start, safe_cells, lazy=True)
    result = 0.0
    for flags in product(*choices):
        mass = 1.0
        closed = set()
        for v, p, flag in zip(cells, probabilities, flags, strict=True):
            mass *= p if flag else 1.0 - p
            if flag:
                closed.add(v)
        if mass and reachable(closed):
            result += mass
    return min(1.0, max(0.0, result))


def joint_support(grid, start, safe_cells, hazard, *, max_hazard_cells=16):
    grid.validate()
    hazard.validate(grid)
    if max_hazard_cells < 0:
        raise ValueError('max_hazard_cells must be non-negative')
    count = len(hazard.closure_cells - {start})
    if count > max_hazard_cells:
        raise ValueError(f'exact enumeration limited to {max_hazard_cells} hazard cells; got {count}')
    # Unique support keys surviving start-open conditioning are unchanged sets.
    support = hazard.realization_probability
    normalization = sum(0.0 + float(mass) for closed, mass in support.items() if start not in closed)
    if normalization <= 0.0:
        raise ValueError('cannot condition current cell as usable: joint model assigns it zero probability')
    reachable = _connectivity(grid, start, safe_cells, lazy=True)
    result = 0.0
    for closed, mass in support.items():
        if start in closed:
            continue
        p = (0.0 + float(mass)) / normalization
        if p and reachable(closed):
            result += p
    return min(1.0, max(0.0, result))
