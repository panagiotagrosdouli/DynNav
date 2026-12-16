"""Experimental low-memory structural recoverability; standard GridMap only."""
from array import array

import math

from dynnav.planners.grid_map import GridMap
from dynnav.recoverability import RecoverabilityState, RecoverabilityWeights


def compact_map(grid: GridMap, safe_cells: set, weights=None):
    cells = [(x, y) for x in range(grid.width) for y in range(grid.height)
             if grid.passable((x, y))]
    weights = weights or RecoverabilityWeights()
    weights.validate()
    if not cells:
        return {}
    index = {v: i for i, v in enumerate(cells)}
    n = len(cells)
    # Signed 64-bit indices: -1 denotes undiscovered vertices.
    discovery = array('q', [-1]) * n
    low = array('q', [0]) * n
    order = array('q')
    stack = array('q')
    cursor = bytearray(n)
    branches = bytearray(n)
    degrees = bytearray(n)
    failure = bytearray(n)
    for root in range(n):
        if discovery[root] >= 0:
            continue
        begin = len(order)
        discovery[root] = low[root] = begin
        order.append(root)
        stack.append(root)
        has_safe = cells[root] in safe_cells
        while stack:
            v = stack[-1]
            d = cursor[v]
            if d == 4:
                stack.pop()
                if stack:
                    parent = stack[-1]
                    low[parent] = min(low[parent], low[v])
                    if low[v] >= discovery[parent]:
                        branches[parent] += 1
                continue
            cursor[v] += 1
            x, y = cells[v]
            neighbor = ((x+1, y), (x-1, y), (x, y+1), (x, y-1))[d]
            u = index.get(neighbor)
            if u is None:
                continue
            degrees[v] += 1
            if len(stack) > 1 and u == stack[-2]:
                continue
            if discovery[u] >= 0:
                low[v] = min(low[v], discovery[u])
                continue
            discovery[u] = low[u] = len(order)
            order.append(u)
            stack.append(u)
            branches[u] = 1
            has_safe = has_safe or cells[u] in safe_cells
        if not has_safe:
            for i in range(begin, len(order)):
                failure[order[i]] = 1
    # Release construction buffers before allocating the public result map.
    del index, discovery, low, order, stack, cursor
    scale = max(weights.escape_deficit, weights.bottleneck_exposure, weights.return_failure)
    a, b, c = (weights.escape_deficit / scale, weights.bottleneck_exposure / scale,
               weights.return_failure / scale)
    total = math.fsum((a, b, c))
    result = {}
    for i, v in enumerate(cells):
        options = branches[i]
        deficit = 1.0 / (1.0 + float(options))
        degree = degrees[i]
        bottleneck = 1.0 if degree <= 1 else (0.75 if degree == 2 else (0.25 if degree == 3 else 0.0))
        f = float(failure[i])
        score = math.fsum((a * deficit, b * bottleneck, c * f)) / total
        result[v] = RecoverabilityState(options, deficit, bottleneck, f, score)
    return result
