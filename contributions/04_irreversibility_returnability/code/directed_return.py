"""Exact directed, integer-resource return reference for a static graph.

A cost is a declared nonnegative resource expenditure (not a probability).
No recharging, time-varying topology or robot dynamics are inferred.
"""

from dataclasses import dataclass
from heapq import heappop, heappush


@dataclass(frozen=True)
class ReturnPrefix:
    vertex: int
    spent: int
    return_cost: int | None
    margin: int | None
    feasible: bool


def _graph(vertex_count, edges, safe):
    if type(vertex_count) is not int or vertex_count <= 0:
        raise ValueError("vertex_count must be a positive integer")
    safe = tuple(safe)
    if not safe or any(type(v) is not int or not 0 <= v < vertex_count for v in safe):
        raise ValueError("safe vertices must be a nonempty subset of the graph")
    safe = frozenset(safe)
    costs = {}
    reverse = [[] for _ in range(vertex_count)]
    for u, v, cost in edges:
        if any(type(x) is not int or not 0 <= x < vertex_count for x in (u, v)):
            raise ValueError("invalid directed edge endpoint")
        if type(cost) is not int or cost < 0:
            raise ValueError("edge costs must be nonnegative integers")
        if (u, v) in costs:
            raise ValueError("parallel arcs require an explicit action identity")
        costs[u, v] = cost
        reverse[v].append((u, cost))
    return costs, reverse, safe


def _distances(reverse, safe):
    distance = [None] * len(reverse)
    queue = []
    for vertex in safe:
        distance[vertex] = 0
        heappush(queue, (0, vertex))
    while queue:
        cost, vertex = heappop(queue)
        if distance[vertex] != cost:
            continue
        for predecessor, weight in reverse[vertex]:
            candidate = cost + weight
            old = distance[predecessor]
            if old is None or candidate < old:
                distance[predecessor] = candidate
                heappush(queue, (candidate, predecessor))
    return tuple(distance)


def directed_return_costs(vertex_count, edges, safe):
    """Minimum resource needed to reach any safe vertex; None if unreachable.

    Multi-source Dijkstra traverses reversed edges, not outgoing edges from
    the safe set. Exact integer arithmetic avoids finite infinity sentinels.
    """
    _, reverse, safe = _graph(vertex_count, edges, safe)
    return _distances(reverse, safe)


def certify_outbound_prefixes(vertex_count, edges, safe, path, budget):
    """Return a budget-feasibility certificate at every executed path prefix.

    A prefix is feasible iff a return path exists and spent + min_return <=
    budget. This is a static graph model; a later closure requires re-evaluation
    with new edges and the actual remaining budget. A negative margin is kept.
    """
    if type(budget) is not int or budget < 0:
        raise ValueError("budget must be a nonnegative integer")
    costs, reverse, safe = _graph(vertex_count, edges, safe)
    path = tuple(path)
    if not path or any(type(v) is not int or not 0 <= v < vertex_count for v in path):
        raise ValueError("path must contain valid vertices")
    distance = _distances(reverse, safe)
    rows = []
    spent = 0
    for index, vertex in enumerate(path):
        if index:
            edge = (path[index - 1], vertex)
            if edge not in costs:
                raise ValueError("path contains an unavailable directed edge")
            spent += costs[edge]
        required = distance[vertex]
        margin = None if required is None else budget - spent - required
        rows.append(ReturnPrefix(vertex, spent, required, margin, margin is not None and margin >= 0))
    return tuple(rows)
