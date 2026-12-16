"""Finite-world, budgeted return policy reference; not a physical safety proof."""

from dataclasses import dataclass
from fractions import Fraction
from functools import cache


@dataclass(frozen=True)
class RecoveryResult:
    fixed_path: Fraction
    adaptive: Fraction
    clairvoyant: Fraction
    first_action: int | None
    adaptive_states: int


def recovery_bounds(vertices, edges, worlds, start, safe, budget):
    """Solve a static hidden-world recovery problem exactly (integer masses).

    Edges are indexed (source, target, positive integer attempt cost).
    Worlds are (positive integer mass, iterable of open edge indices).
    An attempt reveals whether its edge is open; blocked attempts consume
    the same budget and leave position unchanged. No other observations,
    closures, or hazards occur during recovery. The supplied world masses
    are conditional on all history available before recovery.
    """
    vertices, safe = frozenset(vertices), frozenset(safe)
    edges = tuple(edges)
    worlds = tuple((weight, frozenset(open_edges)) for weight, open_edges in worlds)
    if start not in vertices or not safe or not safe <= vertices:
        raise ValueError("invalid start or safe set")
    if type(budget) is not int or budget < 0 or budget > 100:
        raise ValueError("budget must be an integer in [0, 100]")
    if not worlds or len(worlds) > 16:
        raise ValueError("reference requires 1 to 16 worlds")
    outgoing = {v: [] for v in vertices}
    for i, (u, v, cost) in enumerate(edges):
        if u not in vertices or v not in vertices or type(cost) is not int or cost <= 0:
            raise ValueError("invalid edge or attempt cost")
        outgoing[u].append((i, v, cost))
    for weight, open_edges in worlds:
        if type(weight) is not int or weight <= 0 or any(
            type(i) is not int or not 0 <= i < len(edges) for i in open_edges
        ):
            raise ValueError("invalid world mass or edge index")
    masks = tuple(sum(1 << j for j, (_, opened) in enumerate(worlds) if i in opened)
                  for i in range(len(edges)))
    full = (1 << len(worlds)) - 1

    @cache
    def mass(mask):
        return sum(weight for j, (weight, _) in enumerate(worlds) if mask & (1 << j))

    @cache
    def adaptive(node, mask, left):
        if not mask or node in safe:
            return mass(mask), None
        best, action = 0, None
        for i, target, cost in outgoing[node]:
            if cost > left:
                continue
            opened = mask & masks[i]
            closed = mask ^ opened
            if not opened:  # Known blocked: strictly wasteful.
                continue
            score = (adaptive(target, opened, left - cost)[0]
                     + adaptive(node, closed, left - cost)[0])
            if score > best:
                best, action = score, i
        return best, action

    @cache
    def fixed(node, mask, left):
        if not mask or node in safe:
            return mass(mask)
        return max((fixed(target, mask & masks[i], left - cost)
                    for i, target, cost in outgoing[node] if cost <= left), default=0)

    value, action = adaptive(start, full, budget)
    states = adaptive.cache_info().currsize
    upper = sum(adaptive(start, 1 << j, budget)[0] for j in range(len(worlds)))
    total = mass(full)
    return RecoveryResult(Fraction(fixed(start, full, budget), total),
                          Fraction(value, total), Fraction(upper, total), action, states)
