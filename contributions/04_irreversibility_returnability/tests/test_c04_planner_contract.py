"""C04 regression tests: software controls, not physical robot trials."""
import sys
from collections import deque
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from irreversibility_planner import astar_irreversibility_constrained as hard
from irreversibility_safe_mode import SafeModeConfig, run_irreversibility_with_safe_mode
from returnability_map import ReturnabilityConfig, compute_return_cost_grid, normalize_returnability
from returnability_planner import astar_soft_I_R as soft


def bfs(mask, start, goal):
    if not (mask[start] and mask[goal]):
        return None
    q = deque([(start, 0)])
    seen = {start}
    while q:
        (y, x), d = q.popleft()
        if (y, x) == goal:
            return d
        for a, b in ((y-1,x),(y+1,x),(y,x-1),(y,x+1)):
            if 0 <= a < mask.shape[0] and 0 <= b < mask.shape[1] and mask[a,b] and (a,b) not in seen:
                seen.add((a,b))
                q.append(((a,b),d+1))
    return None


@pytest.mark.parametrize("bad", [(-1,0),(0,3),(0.5,0),(True,0)])
def test_bad_coordinates(bad):
    f = np.ones((3,3), bool); i = np.zeros(f.shape)
    with pytest.raises(ValueError):
        compute_return_cost_grid(f,i,bad)
    assert not hard(f,i,bad,(2,2)).success
    assert not soft(f,i,i,bad,(2,2)).success


@pytest.mark.parametrize("value", [np.nan,np.inf,-.01,1.01])
def test_bad_scores(value):
    f = np.ones((3,3), bool); i = np.zeros(f.shape); i[1,1] = value
    with pytest.raises(ValueError):
        compute_return_cost_grid(f,i,(0,0))
    with pytest.raises(ValueError):
        hard(f,i,(0,0),(2,2))
    with pytest.raises(ValueError):
        soft(f,i,np.zeros(f.shape),(0,0),(2,2))


def test_sentinel_and_normalization():
    f = np.ones((1,5),bool); i = np.zeros(f.shape)
    with pytest.raises(ValueError):
        compute_return_cost_grid(f,i,(0,0),ReturnabilityConfig(unreachable_cost=4))
    r = normalize_returnability(np.array([[0.,3.,4.,5.]]),5.)
    assert r[0,1] == pytest.approx(.25)
    assert r[0,3] == 0


@pytest.mark.parametrize("step", [.05,.3,1.,2.])
def test_hard_matches_bfs(step):
    rng = np.random.default_rng(20261211)
    for _ in range(100):
        f = rng.random((7,9)) > .2
        i = rng.choice([.1,.37,.61,.9], size=f.shape)
        start, goal = (0,0),(6,8)
        f[start]=f[goal]=True; i[start]=i[goal]=.1
        d = bfs(f & (i<=.61),start,goal)
        res = hard(f,i,start,goal,tau=.61,step_cost=step)
        assert res.success == (d is not None)
        if d is not None:
            assert res.cost == pytest.approx(d*step)
            assert len(res.path) == d+1


def test_exact_relaxation_does_not_round_past_budget():
    f = np.ones((1,4), bool); i = np.array([[.1,.37,.1,.1]])
    res = run_irreversibility_with_safe_mode(f,i,(0,0),(0,3),.2,
        cfg=SafeModeConfig(tau_step=.3,max_tau_gap=.18))
    assert res.success and res.tau_used == pytest.approx(.37)
    assert res.max_I_on_path == pytest.approx(.37)
    stop = run_irreversibility_with_safe_mode(f,i,(0,0),(0,3),.2,
        cfg=SafeModeConfig(tau_step=.3,max_tau_gap=.16))
    assert not stop.success and stop.mode == "SAFE_STOP"


def test_invalid_weights_and_unimplemented_motion():
    f = np.ones((2,2),bool); i = np.zeros(f.shape)
    for kwargs in ({"lam":-1},{"mu":np.nan},{"step_cost":0},{"tau_cap":np.nan}):
        with pytest.raises(ValueError):
            soft(f,i,i,(0,0),(1,1),**kwargs)
    with pytest.raises(ValueError):
        hard(f,i,(0,0),(1,1),use_8conn=True)
