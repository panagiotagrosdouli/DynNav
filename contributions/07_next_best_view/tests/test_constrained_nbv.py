"""Known answers and matched finite-candidate reference checks."""
import importlib.util
import random
import sys
from pathlib import Path

import pytest

FILE = Path(__file__).resolve().parents[1] / "code" / "nbv_scoring.py"
SPEC = importlib.util.spec_from_file_location("nbv_hard_reference", FILE)
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def select(candidates):
    return MOD.constrained_nbv(candidates, min_returnability=.7,
                               max_path_risk=.3, min_connectivity=.5)


def test_soft_bonus_does_not_enforce_recovery():
    risky = MOD.ViewCandidate("risky", 100, 1, .1, 0, 1)
    safe = MOD.ViewCandidate("safe", 1, 1, .1, .8, 1)
    assert MOD.score_candidates([risky, safe])[0].selected_by_safe
    result = select([risky, safe])
    assert result.selected == "safe"
    assert result.rejected == (("risky", ("returnability",)),)


def test_abstention_and_boundary():
    assert select([]).selected is None
    bad = MOD.ViewCandidate("bad", 10, 1, .4, .6, .4)
    assert select([bad]).rejected == (("bad", ("returnability", "path_risk", "connectivity")),)
    assert select([bad]).selected is None
    edge = MOD.ViewCandidate("edge", 1, 1, .3, .7, .5)
    assert select([edge]).selected == "edge"


def test_invalid_input_rejected():
    for c in (MOD.ViewCandidate("x", float('nan'), 1, 0, 1),
              MOD.ViewCandidate("x", 1, 0, 0, 1),
              MOD.ViewCandidate("x", 1, 1, -.1, 1),
              MOD.ViewCandidate("x", 1, 1, 0, 2)):
        with pytest.raises(ValueError):
            select([c])
    good = MOD.ViewCandidate("good", 1, 1, 0, 1)
    with pytest.raises(ValueError):
        select([good, good])
    with pytest.raises(ValueError):
        MOD.constrained_nbv([good], min_returnability=float('nan'), max_path_risk=.3)


def test_ties_and_permutation_invariance():
    a = MOD.ViewCandidate("a", 2, 1, .2, .8)
    b = MOD.ViewCandidate("b", 4, 2, .2, .8)
    assert select([a, b]) == select([b, a])
    assert select([b, a]).selected == "a"


def test_random_exhaustive_reference():
    for seed in range(200):
        rng = random.Random(seed)
        candidates = [MOD.ViewCandidate(str(i), rng.randrange(20), rng.randrange(1, 8),
                                       rng.random(), rng.random(), rng.random())
                      for i in range(20)]
        eligible = [c for c in candidates if c.returnability >= .7
                    and c.path_risk <= .3 and c.connectivity >= .5]
        expected = sorted(eligible, key=lambda c: (-c.information_gain / c.travel_cost, c.name))
        result = select(candidates)
        assert result.selected == (expected[0].name if expected else None)
        assert result.eligible == tuple(c.name for c in expected)
        assert set(result.eligible) | {name for name, _ in result.rejected} == {c.name for c in candidates}
        rng.shuffle(candidates)
        assert select(candidates) == result
