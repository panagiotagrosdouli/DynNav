"""When does a planner need activation history in its state?

A path activates a set ``A`` of closure events. The robot must return from the
goal to a safe cell after the closures are drawn, and it succeeds with
probability ``R(A)``. The planning objective is

    J(path) = length(path) + weight * F(A),    F(A) = -log R(A).

``modular_plan`` searches positions only and charges every trigger the
single-hazard term ``w_i = F({i})``. For independent closures
``F(A) >= sum(w_i for i in A)``, so its value is a lower bound on the optimum.
One exact evaluation of its path then gives a certificate: the gap between the
exact and the charged cost bounds the regret, and a zero gap proves optimality.
``cautious=True`` charges ``-log(1 - p_i)`` for every trigger instead, an upper
bound on the loss; ``memoryless_plan`` keeps the better of the two paths.
``history_plan`` searches (position, active set) and closes any remaining gap.
"""

from __future__ import annotations

import heapq
import math
from collections import defaultdict
from dataclasses import dataclass, field

from dynnav.commitment_hazard import CommitmentHazardModel
from dynnav.planners.grid_map import GridCell, GridMap


@dataclass(frozen=True)
class InteractionPlan:
    path: tuple[GridCell, ...]
    active: frozenset[int]
    return_probability: float
    objective: float
    lower_bound: float
    expanded: int

    @property
    def length(self) -> int:
        """Number of steps in the path."""
        return len(self.path) - 1

    @property
    def certificate_gap(self) -> float:
        """Upper bound on the regret of this path."""
        return max(0.0, self.objective - self.lower_bound)


@dataclass
class ReturnProblem:
    """Exact return probability at ``goal`` for any set of active closures.

    Closure events are indexed by distinct closure cell. Cells that no event can
    close are merged into connected components, so each evaluation works on a
    small graph instead of the full grid.
    """

    grid: GridMap
    safe_cells: frozenset[GridCell]
    goal: GridCell
    model: CommitmentHazardModel
    cells: tuple[GridCell, ...] = field(init=False)
    probability: tuple[float, ...] = field(init=False)
    triggers: dict[tuple[GridCell, GridCell], int] = field(init=False)
    single: tuple[float, ...] = field(init=False)

    def __post_init__(self) -> None:
        self.model.validate(self.grid)
        self.model.require_independent_hazards("ReturnProblem")
        self.safe_cells = frozenset(self.safe_cells)
        if not self.safe_cells or not all(self.grid.passable(cell) for cell in self.safe_cells):
            raise ValueError("safe_cells must be non-empty and traversable")
        by_cell = {item.closure_cell: item.closure_probability for item in self.model.closures}
        if any(p >= 1.0 for p in by_cell.values()):
            raise ValueError("closure probabilities must be below one for a finite log-reliability")
        self.cells = tuple(sorted(by_cell))
        self.probability = tuple(by_cell[cell] for cell in self.cells)
        index = {cell: i for i, cell in enumerate(self.cells)}
        self.triggers = {item.trigger: index[item.closure_cell] for item in self.model.closures}
        self._build_graph()
        self._cache: dict[tuple[int, frozenset[int]], float] = {}
        # A simple path fires a hazard at most once when all its triggers leave
        # one cell or all enter one cell. Otherwise charge nothing, which keeps
        # the lower bound valid.
        sources, targets = defaultdict(set), defaultdict(set)
        for (source, target), i in self.triggers.items():
            sources[i].add(source)
            targets[i].add(target)
        self.single = tuple(
            self.log_loss(frozenset((i,))) if min(len(sources[i]), len(targets[i])) == 1 else 0.0
            for i in range(len(self.cells))
        )

    def _build_graph(self) -> None:
        hazard = {cell: i for i, cell in enumerate(self.cells)}
        self.node = dict(hazard)
        count = len(self.cells)
        free = [
            (x, y)
            for x in range(self.grid.width)
            for y in range(self.grid.height)
            if self.grid.passable((x, y)) and (x, y) not in hazard
        ]
        for seed in free:
            if seed in self.node:
                continue
            self.node[seed] = count
            stack = [seed]
            while stack:
                for other in self.grid.neighbors4(stack.pop()):
                    if other not in self.node:
                        self.node[other] = count
                        stack.append(other)
            count += 1
        self.links: list[set[int]] = [set() for _ in range(count)]
        for cell, node in self.node.items():
            for other in self.grid.neighbors4(cell):
                if self.node[other] != node:
                    self.links[node].add(self.node[other])
        self.safe_nodes = {self.node[cell] for cell in self.safe_cells}

    def _spread(self, origin: int, blocked: set[int]) -> set[int]:
        seen, stack = {origin}, [origin]
        while stack:
            for other in self.links[stack.pop()]:
                if other not in seen and other not in blocked:
                    seen.add(other)
                    stack.append(other)
        return seen

    def return_probability(self, active: frozenset[int], cell: GridCell | None = None) -> float:
        """Probability that ``cell`` (default: the goal) stays connected to a safe cell.

        The occupied cell counts as traversable, as in the rest of DynNav.
        """
        origin = self.node[self.goal if cell is None else cell]
        active = frozenset(active - {origin})
        key = (origin, active)
        if key not in self._cache:
            self._cache[key] = self._factor(origin, set(active), set())
        return self._cache[key]

    def _factor(self, origin: int, undecided: set[int], closed: set[int]) -> float:
        sure = self._spread(origin, undecided | closed)
        if sure & self.safe_nodes:
            return 1.0
        if not self._spread(origin, closed) & self.safe_nodes:
            return 0.0
        pivot = min(i for i in undecided if self.links[i] & sure)
        rest = undecided - {pivot}
        p = self.probability[pivot]
        return (1.0 - p) * self._factor(origin, rest, closed) + p * self._factor(origin, rest, closed | {pivot})

    def log_loss(self, active: frozenset[int]) -> float:
        """Return ``-ln R`` for a set of activated closures at the goal."""
        reliability = self.return_probability(active)
        return -math.log(reliability) if reliability > 0.0 else math.inf

    def activated(self, path: tuple[GridCell, ...]) -> frozenset[int]:
        """Return the closures that a path activates."""
        steps = zip(path, path[1:], strict=False)
        return frozenset(self.triggers[step] for step in steps if step in self.triggers)

    def objective(self, path: tuple[GridCell, ...], weight: float) -> float:
        """Return length plus ``weight`` times the log loss of a path."""
        return len(path) - 1 + weight * self.log_loss(self.activated(path))


def _check(problem: ReturnProblem, start: GridCell, weight: float) -> None:
    if not problem.grid.passable(start):
        raise ValueError("start must be traversable")
    if not math.isfinite(weight) or weight < 0.0:
        raise ValueError("weight must be finite and non-negative")


def cost_to_go(problem: ReturnProblem, charge: float, prices: tuple[float, ...] | None = None) -> dict[GridCell, float]:
    """Distance to the goal when trigger ``i`` costs ``charge * prices[i]`` extra."""
    prices = problem.single if prices is None else prices
    cost = {problem.goal: 0.0}
    heap = [(0.0, problem.goal)]
    while heap:
        value, cell = heapq.heappop(heap)
        if value > cost[cell]:
            continue
        for other in problem.grid.neighbors4(cell):
            step = 1.0
            hazard = problem.triggers.get((other, cell))
            if hazard is not None and charge:
                step += charge * prices[hazard]
            if value + step < cost.get(other, math.inf):
                cost[other] = value + step
                heapq.heappush(heap, (value + step, other))
    return cost


def modular_plan(
    problem: ReturnProblem,
    start: GridCell,
    weight: float,
    *,
    charge: float | None = None,
    cautious: bool = False,
) -> InteractionPlan | None:
    """Plan over positions only. ``charge=0`` gives the shortest path."""
    _check(problem, start, weight)
    charge = weight if charge is None else charge
    prices = tuple(-math.log(1.0 - p) for p in problem.probability) if cautious else problem.single
    cost = cost_to_go(problem, charge, prices)
    if start not in cost:
        return None
    path = [start]
    while path[-1] != problem.goal:
        cell = path[-1]

        def through(other: GridCell, cell: GridCell = cell) -> tuple[float, GridCell]:
            hazard = problem.triggers.get((cell, other))
            extra = charge * prices[hazard] if hazard is not None and charge else 0.0
            return (1.0 + extra + cost[other], other)

        path.append(min(through(other) for other in problem.grid.neighbors4(cell))[1])
    active = problem.activated(tuple(path))
    bound = cost[start] if charge == weight and not cautious else cost_to_go(problem, weight)[start]
    return InteractionPlan(
        tuple(path),
        active,
        problem.return_probability(active),
        problem.objective(tuple(path), weight),
        bound,
        len(cost),
    )


def memoryless_plan(problem: ReturnProblem, start: GridCell, weight: float) -> InteractionPlan | None:
    """Better of the single-hazard and the cautious plan; neither carries history."""
    plans = [modular_plan(problem, start, weight, cautious=flag) for flag in (False, True)]
    return min(plans, key=lambda plan: plan.objective) if plans[0] else None


def history_plan(
    problem: ReturnProblem,
    start: GridCell,
    weight: float,
    *,
    max_expanded: int = 2_000_000,
    informed: bool = True,
) -> InteractionPlan | None:
    """Minimise the objective exactly over (position, active set).

    ``informed=False`` guides the search by distance only; the result is the same.
    """
    _check(problem, start, weight)
    remaining = cost_to_go(problem, weight if informed else 0.0)
    if start not in remaining:
        return None
    losses: dict[frozenset[int], float] = {}

    def loss(active: frozenset[int]) -> float:
        if active not in losses:
            losses[active] = problem.log_loss(active)
        return losses[active]

    labels: dict[GridCell, list[tuple[int, frozenset[int]]]] = defaultdict(list)
    parent: dict[tuple[GridCell, frozenset[int], int], tuple] = {}
    heap = [(remaining[start], 0, start, frozenset(), 0)]
    labels[start].append((0, frozenset()))
    order = expanded = 0
    while heap:
        bound, _, cell, active, length = heapq.heappop(heap)
        if (length, active) not in labels[cell]:
            continue
        expanded += 1
        if expanded > max_expanded:
            raise RuntimeError("history search exceeded max_expanded")
        if cell == problem.goal:
            key = (cell, active, length)
            path = [cell]
            while key in parent:
                key = parent[key]
                path.append(key[0])
            return InteractionPlan(
                tuple(reversed(path)), active, problem.return_probability(active), bound, bound, expanded
            )
        for other in problem.grid.neighbors4(cell):
            if other not in remaining:
                continue
            hazard = problem.triggers.get((cell, other))
            following = active if hazard is None else active | {hazard}
            step = length + 1
            if any(g <= step and a <= following for g, a in labels[other]):
                continue
            value = weight * loss(following) if weight else 0.0
            if not math.isfinite(value):
                continue
            labels[other] = [(g, a) for g, a in labels[other] if not (step <= g and following <= a)]
            labels[other].append((step, following))
            parent[(other, following, step)] = (cell, active, length)
            order += 1
            heapq.heappush(heap, (step + value + remaining[other], order, other, following, step))
    return None


def certified_plan(
    problem: ReturnProblem, start: GridCell, weight: float, *, tolerance: float = 1e-9
) -> tuple[InteractionPlan | None, bool]:
    """Search positions first; search history only if the certificate asks for it.

    Returns the plan and whether the history search was needed.
    """
    cheap = memoryless_plan(problem, start, weight)
    if cheap is None or cheap.certificate_gap <= tolerance:
        return cheap, False
    return history_plan(problem, start, weight), True
