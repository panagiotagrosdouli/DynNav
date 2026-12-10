import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

pytest.importorskip("scipy")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
from audit_topology import audit


def graph(ids, edges):
    return SimpleNamespace(nodes=dict.fromkeys(ids), edges=[
        SimpleNamespace(src=u, dst=v, passable=True) for u, v in edges])


def test_exact_with_connected_and_disconnected_pairs():
    g = np.array([[0, 0, 1, 0], [0, 0, 1, 0]])
    r = np.array([[10, 11, -1, 12], [10, 11, -1, 12]])
    a = audit(g, r, graph([10, 11, 12], [(10, 11), (11, 10)]))
    assert a["exact_static_abstraction"]
    assert (a["true_positive"], a["true_negative"]) == (7, 8)
    assert a["unordered_distinct_pairs"] == 15


def test_spurious_wall_crossing():
    a = audit([[0, 1, 0]], [[0, -1, 1]], graph([0, 1], [(0, 1), (1, 0)]))
    assert a["false_positive"] == 1 and not a["exact_static_abstraction"]
    assert len(a["extra_directed_edges"]) == 2


def test_missing_passage():
    a = audit([[0, 0, 0]], [[0, 0, 1]], graph([0, 1], []))
    assert a["false_negative"] == 2 and not a["exact_static_abstraction"]
    assert len(a["missing_directed_edges"]) == 2


def test_disconnected_region():
    a = audit([[0, 1, 0]], [[9, -1, 9]], graph([9], []))
    assert a["disconnected_region_ids"] == [9] and a["false_positive"] == 1


def test_duplicate_edges():
    a = audit([[0, 0]], [[0, 1]], graph([0, 1], [(0, 1), (1, 0), (0, 1)]))
    assert a["duplicate_passable_edges"] == 1 and not a["exact_static_abstraction"]


def test_empty_map():
    a = audit([[1]], [[-1]], graph([], []))
    assert a["exact_static_abstraction"] and a["unordered_distinct_pairs"] == 0


@pytest.mark.parametrize("grid,regions,g", [
    ([[0, 1]], [[0, 1]], graph([0, 1], [])),
    ([[0]], [[1]], graph([0], [])),
    ([[0, 0]], [[0, 1]], graph([0, 1], [(0, 1)])),
])
def test_invalid_contract(grid, regions, g):
    with pytest.raises(ValueError):
        audit(grid, regions, g)
