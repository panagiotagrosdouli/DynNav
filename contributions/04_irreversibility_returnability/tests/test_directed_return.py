"""Known answers and independent Bellman-Ford checks for directed recovery."""

import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from directed_return import certify_outbound_prefixes, directed_return_costs  # noqa: E402


def test_one_way_and_multiple_safe_vertices():
    edges = [(0, 1, 2), (1, 2, 3), (3, 0, 1)]
    assert directed_return_costs(4, edges, {0}) == (0, None, None, 1)
    assert directed_return_costs(4, edges, {0, 2}) == (0, 3, 0, 1)


def test_budget_not_just_connectivity():
    edges = [(0, 1, 2), (1, 0, 5), (1, 2, 1), (2, 0, 1)]
    rows = certify_outbound_prefixes(3, edges, {0}, [0, 1, 2], 4)
    assert [r.return_cost for r in rows] == [0, 2, 1]
    assert [r.margin for r in rows] == [4, 0, 0]
    assert all(r.feasible for r in rows)
    rows = certify_outbound_prefixes(3, edges, {0}, [0, 1, 2], 3)
    assert [r.feasible for r in rows] == [True, False, False]


def test_trap_and_zero_cost_cycles():
    edges = [(0, 1, 0), (1, 1, 0), (1, 2, 0)]
    rows = certify_outbound_prefixes(3, edges, {0}, [0, 1, 1, 2], 0)
    assert [r.feasible for r in rows] == [True, False, False, False]
    assert rows[-1].return_cost is None
    assert directed_return_costs(3, edges, {2}) == (0, 0, 0)


def test_large_exact_integer_and_empty_edges():
    assert directed_return_costs(2, [(0, 1, 10**400)], {1}) == (10**400, 0)
    assert directed_return_costs(2, [], {1}) == (None, 0)


def test_invalid_model_and_path():
    for edges in ([(0, 2, 1)], [(0, 1, -1)], [(0, 1, 1.5)], [(0, 1, 1), (0, 1, 2)]):
        with pytest.raises(ValueError):
            directed_return_costs(2, edges, {0})
    with pytest.raises(ValueError):
        directed_return_costs(2, [], set())
    with pytest.raises(ValueError):
        certify_outbound_prefixes(2, [(0, 1, 1)], {0}, [1, 0], 5)
    with pytest.raises(ValueError):
        certify_outbound_prefixes(2, [], {0}, [0], -1)


def forward_reference(n, edges, start, safe):
    """Independent forward Bellman-Ford, not reverse adjacency or heap."""
    d = {start: 0}
    for _ in range(n - 1):
        previous = dict(d)
        for u, v, c in edges:
            if u in previous:
                candidate = previous[u] + c
                if v not in d or candidate < d[v]:
                    d[v] = candidate
    return min((d[v] for v in safe if v in d), default=None)


def test_seeded_directed_reference():
    for seed in range(150):
        rng = random.Random(seed)
        n = rng.randrange(2, 9)
        edges = [(u, v, rng.randrange(8)) for u in range(n) for v in range(n)
                 if u != v and rng.random() < .3]
        safe = set(rng.sample(range(n), rng.randrange(1, n + 1)))
        result = directed_return_costs(n, edges, safe)
        assert result == tuple(forward_reference(n, edges, s, safe) for s in range(n))
        costs = {(u, v): c for u, v, c in edges}
        path = [rng.randrange(n)]
        for _ in range(8):
            choices = [v for u, v in costs if u == path[-1]]
            if not choices:
                break
            path.append(rng.choice(choices))
        budget = rng.randrange(20)
        spent = 0
        for index, row in enumerate(certify_outbound_prefixes(n, edges, safe, path, budget)):
            if index:
                spent += costs[path[index - 1], path[index]]
            expected = forward_reference(n, edges, path[index], safe)
            assert row.spent == spent
            assert row.return_cost == expected
            assert row.feasible == (expected is not None and spent + expected <= budget)


@pytest.mark.parametrize("safe", [(0, False), (False, 0), (1, True), (True, 1),
                                  (0, 0.0), (0.0, 0), (1, 1.0), (1.0, 1)])
def test_safe_vertex_types_checked_before_deduplication(safe):
    with pytest.raises(ValueError):
        directed_return_costs(2, [], iter(safe))
    with pytest.raises(ValueError):
        certify_outbound_prefixes(2, [], iter(safe), [0], 0)


def test_duplicate_valid_safe_vertices_and_generator():
    assert directed_return_costs(2, [(1, 0, 3)], iter([0, 0])) == (0, 3)
    assert certify_outbound_prefixes(2, [], iter([0, 0]), [0], 0)[0].feasible
