from collections import deque
from importlib import import_module

import numpy as np
import pytest

m = import_module("contributions.05_safe_mode_navigation.code.grid_candidate_source")


def test_risk_detour_and_metrics():
    free = np.ones((7, 9), dtype=bool)
    risk = np.zeros_like(free, dtype=float)
    risk[3, 4] = 0.9
    routes = m.generate(free, risk, (3, 2), (3, 6), 0.25)
    assert len(routes) == 2
    a, b = routes
    assert a.length_m == 1 and max(a.risk_samples) == 0.9
    assert b.length_m == 1.5 and max(b.risk_samples) == 0
    assert a.path_rc[0] == (3, 2) and a.path_rc[-1] == (3, 6)
    assert all(r.predictor_calls == 0 for r in routes)


def test_clearance_obstacles_and_boundary():
    free = np.ones((7, 7), dtype=bool)
    free[3, 3] = False
    d = m.clearance_lower_bound(free, 0.5)
    assert d[0, 0] == 0 and d[3, 3] == 0 and d[3, 4] == 0
    assert d[1, 1] == 0.5


def test_clearance_floor_blocks_narrow_corridor():
    free = np.zeros((3, 5), dtype=bool)
    free[1, :] = True
    risk = np.zeros_like(free, dtype=float)
    assert len(m.generate(free, risk, (1, 0), (1, 4), 0.25)) == 1
    assert m.generate(free, risk, (1, 0), (1, 4), 0.25,
                      clearance_floor_m=0.1) == ()


def test_closed_corridor_no_path():
    free = np.ones((3, 5), dtype=bool)
    free[:, 2] = False
    assert m.generate(free, np.zeros((3, 5)), (1, 0), (1, 4), 1) == ()


def test_predictor_callback_does_not_change_optimal_length():
    free = np.ones((5, 5), dtype=bool)
    risk = np.zeros((5, 5))
    base, = m.generate(free, risk, (0, 0), (4, 4), 1)
    pred, = m.generate(free, risk, (0, 0), (4, 4), 1,
                       predict=lambda n, g, grid: 999*n[0], budget=3)
    assert base.length_m == pred.length_m == 8
    assert pred.predictor_calls == 3


@pytest.mark.parametrize("free,risk", [(np.ones((2, 2), dtype=int), np.zeros((2, 2))),
    (np.ones((2, 2), dtype=bool), np.ones((2, 2))*1.1),
    (np.ones((2, 2), dtype=bool), np.zeros((2, 3)))])
def test_invalid_grid(free, risk):
    with pytest.raises(ValueError):
        m.generate(free, risk, (0, 0), (1, 1), 1)


def test_exhaustive_3x3_bfs_oracle():
    for bits in range(512):
        free = np.array([(bits >> i) & 1 for i in range(9)], dtype=bool).reshape(3, 3)
        start, goal = (0, 0), (2, 2)
        expected = None
        if free[start] and free[goal]:
            q = deque([(start, 0)])
            seen = {start}
            while q:
                (r, c), d = q.popleft()
                if (r, c) == goal:
                    expected = d
                    break
                for nr, nc in ((r+1,c), (r-1,c), (r,c+1), (r,c-1)):
                    if 0 <= nr < 3 and 0 <= nc < 3 and free[nr,nc] and (nr,nc) not in seen:
                        seen.add((nr,nc))
                        q.append(((nr,nc), d+1))
        actual = m.generate(free, np.zeros((3, 3)), start, goal, 1, caps=(1,))
        assert (actual[0].length_m if actual else None) == expected, bits
