"""SE(3) math checks for sampled recorded odometry-frame projection."""

import math
from types import SimpleNamespace

import pytest

from scripts.project_dingo_lidar_odom_offline import project_sample, quaternion, transform_point


def vec(x=0.0, y=0.0, z=0.0):
    return SimpleNamespace(x=x, y=y, z=z)


def test_quaternion_rotates_laser_beam_about_z():
    q = (0.0, 0.0, math.sqrt(0.5), math.sqrt(0.5))
    x, y, z = transform_point((1, 0, 0), (2, 3, 0), q)
    assert x == pytest.approx(2)
    assert y == pytest.approx(4)
    assert z == pytest.approx(0)


def test_compose_base_laser_odom_translations():
    scan = SimpleNamespace(
        angle_min=0.0, angle_increment=0.1, range_min=0.1, range_max=10.0,
        ranges=[2.0, math.inf],
    )
    pose = SimpleNamespace(position=vec(5, 0, 0), orientation=SimpleNamespace(x=0, y=0, z=0, w=1))
    odom = SimpleNamespace(pose=SimpleNamespace(pose=pose))
    points = project_sample(scan, odom, ((1, 0, 0), (0, 0, 0, 1)), beam_stride=1)
    assert len(points) == 1
    assert points[0] == pytest.approx((8, 0, 0))


def test_reject_zero_quaternion():
    with pytest.raises(ValueError, match="unit length"):
        quaternion((0, 0, 0, 0))


def test_reject_nonfinite_range_geometry():
    scan = SimpleNamespace(angle_min=0.0, angle_increment=0.0, range_min=0.1, range_max=10.0, ranges=[1.0])
    pose = SimpleNamespace(position=vec(), orientation=SimpleNamespace(x=0, y=0, z=0, w=1))
    odom = SimpleNamespace(pose=SimpleNamespace(pose=pose))
    with pytest.raises(ValueError, match="geometry"):
        project_sample(scan, odom, ((0, 0, 0), (0, 0, 0, 1)))
