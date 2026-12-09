"""Regression fixtures only; not scientific observations."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "experiments" / "audit_full_rate_recorded_lidar.py"
SPEC = importlib.util.spec_from_file_location("c05_full_rate", SCRIPT)
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


def test_single_close_beam_is_not_equivalent_to_lower_decile():
    q, q10, minimum, m, n = module.scan_distances([.3]+[4.0]*99, .1, 30.)
    assert n == 100
    assert q10 == 4.0 and q == 0
    assert minimum == .3 and m == 1


def test_no_valid_beam_fails_closed_in_both_rules():
    assert module.scan_distances([float("nan")], .1, 30.) == (1., None, None, 1., 0)


def test_displacement_rate_uses_only_prior_poses():
    poses = [
        SimpleNamespace(stamp=SimpleNamespace(time_ns=t), position_xyz_m=(x, 0., 0.))
        for t, x in [(0, 0.), (100_000_000, .02), (500_000_000, 99.)]
    ]
    assert module.prior_displacement_rate(poses, 0) is None
    assert module.prior_displacement_rate(poses, 1) == pytest.approx(.2)
    assert module.prior_displacement_rate(poses, 2) is None
