"""Regression fixtures only: not experimental observations."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

path = Path(__file__).resolve().parents[1] / "experiments" / "eval_full_rate_recorded_safety.py"
spec = importlib.util.spec_from_file_location("c05_full_rate", path)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def test_forward_min_exposes_sparse_close_return_and_not_side_return():
    scan = SimpleNamespace(ranges_m=[3.]*361, angle_min_rad=-np.pi,
                           angle_increment_rad=np.pi/180, range_min_m=.1, range_max_m=10.)
    scan.ranges_m[90] = .2
    assert m.forward_proximity(scan)[1] == 3.
    scan.ranges_m[180] = .3
    assert m.forward_proximity(scan)[:2] == (1.,.3)
    assert m.proximity_proxy(scan.ranges_m,.1,10.)[0] == 0.


def test_empty_forward_observations_fail_closed():
    scan = SimpleNamespace(ranges_m=[float("nan")]*361, angle_min_rad=-np.pi,
                           angle_increment_rad=np.pi/180, range_min_m=.1, range_max_m=10.)
    risk, distance, sector, valid = m.forward_proximity(scan)
    assert risk == 1. and distance is None and sector > 0 and valid == 0


def test_all_beam_minimum_includes_side_return_and_fails_closed():
    scan = SimpleNamespace(ranges_m=[.2]+[4.0]*99, range_min_m=.1, range_max_m=30.)
    assert m.all_beam_minimum(scan) == (1., .2, 100)
    scan.ranges_m = [float("nan")]
    assert m.all_beam_minimum(scan) == (1., None, 0)


def test_recorded_motion_is_derived_only_from_prior_poses():
    poses = [SimpleNamespace(stamp=SimpleNamespace(time_ns=t), position_xyz_m=(x,0.,0.))
             for t,x in [(0,0.),(100_000_000,.02),(500_000_000,99.)]]
    data = SimpleNamespace(poses=poses)
    assert m.recorded_motion(data,0) is None
    assert m.recorded_motion(data,1) == pytest.approx(.2)
    assert m.recorded_motion(data,2) is None
