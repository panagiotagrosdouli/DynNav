import itertools
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from interval_risk import IntervalCandidate, choose_interval, fractional_cvar, minimax_regret, objective_interval


def test_fractional_tail_not_rounded():
    assert fractional_cvar([0, 0.2, 0.8, 1], 0.625) == pytest.approx(14 / 15)
    assert fractional_cvar([0, 0.2, 0.8, 1], 0) == pytest.approx(0.5)
    assert fractional_cvar([0, 1], 0.99) == pytest.approx(1)


def test_tail_matches_threshold_formula():
    for scores in itertools.product((0.0, 0.25, 1.0), repeat=4):
        for alpha in (0, 0.25, 0.625, 0.9, 0.99):
            reference = min(t + sum(max(0, x-t) for x in scores) / ((1-alpha)*len(scores)) for t in scores)
            assert fractional_cvar(scores, alpha) == pytest.approx(reference)


def test_interval_matches_all_corners():
    c = IntervalCandidate("a", 2, 1, (0.0, 0.3, 0.5), (0.5, 0.4, 1.0))
    values = [2 + 3*fractional_cvar(x, 0.5) for x in itertools.product(*zip(c.lower_scores, c.upper_scores, strict=False))]
    assert objective_interval(c, 3, 0.5) == pytest.approx((min(values), max(values)))


def test_regret_matches_independent_box_corners():
    for a, b, c in itertools.product(((0, 0), (0, 2), (1, 3), (3, 4)), repeat=3):
        box = dict(zip("abc", (a, b, c), strict=False))
        corners = list(itertools.product(*box.values()))
        expected = {name: max(x[i] - min(x) for x in corners) for i, name in enumerate(box)}
        assert minimax_regret(box) == expected
    assert minimax_regret({"only": (1, 5)}) == {"only": 0}


P = SimpleNamespace(issued=True, quality_ok=True, radius_m=0.1, timestamp_s=10.0, horizon_s=1.0)
K = dict(now_s=10.05, horizon_s=1.0, max_age_s=0.2, footprint_m=0.2, radius_cap_m=0.4, lambda_value=5)
A = IntervalCandidate("a", 1, 0.5, (0.0,), (1.0,))
B = IntervalCandidate("b", 2, 0.5, (0.1,), (0.2,))


def test_gate_chooses_minimax_and_is_order_invariant():
    assert choose_interval(P, [A, B], **K)["name"] == "b"
    assert choose_interval(P, [B, A], **K)["name"] == "b"
    assert choose_interval(P, [A, B], regret_cap=1, **K)["reason"] == "regret_cap_exceeded"


def test_gate_rejects_bad_inputs():
    for change in ({"issued": False}, {"radius_m": None}, {"radius_m": float("nan")}, {"timestamp_s": 9}, {"horizon_s": 2}, {"quality_ok": False}):
        packet = SimpleNamespace(**(vars(P) | change))
        assert choose_interval(packet, [A, B], **K)["action"] == "HOLD"
    assert choose_interval(P, [A, A], **K)["reason"] == "invalid_candidate"
    bad = IntervalCandidate("bad", 1, 1, (0.9,), (0.1,))
    assert choose_interval(P, [B, bad], **K)["reason"] == "invalid_candidate"
    narrow = IntervalCandidate("narrow", 1, 0.1, (0,), (1,))
    assert choose_interval(P, [narrow], **K)["reason"] == "no_eligible_candidate"


@pytest.mark.parametrize("scores,alpha", [([], 0.5), ([float("nan")], 0.5), ([1.2], 0.5), ([0], 1), ([0], float("nan"))])
def test_cvar_rejects_invalid(scores, alpha):
    with pytest.raises(ValueError):
        fractional_cvar(scores, alpha)
