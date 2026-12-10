"""Synthetic known-answer contracts for the recorded mapping integration."""
import math

import pytest

from dynnav.mapping.occupancy_grid import OccupancyBeliefGrid, OccupancyGridMetadata, PlanarLaserScan
from dynnav.recorded_dataset import LaserScanObservation, ObservationStamp, PoseObservation
from scripts.recorded_dingo_mapping_planner import (
    RecordedTF, conservative_grid, planar_sensor_geometry, plan_to_past_pose, select_prior_tf,
)


def scan(header=100, bag=100):
    return LaserScanObservation(ObservationStamp(header*1000000, "sensor_header", "scan_front_link",
                                                bag_record_time_ns=bag*1000000),
                                "laser_scan", "/laser_scan_front/scan", (1.,), 0., 1., 0.1, 10., 0., 0.)


def tf(bag, header, translation=(1., 0., 0.), q=(0., 0., 0., 1.)):
    return RecordedTF(bag*1000000, header*1000000, translation, q)


def test_tf_requires_strict_prior_bag_and_nonfuture_header():
    good = tf(90, 90)
    assert select_prior_tf((good, tf(100, 99), tf(99, 101), tf(101, 80)), scan()) == good
    assert select_prior_tf((tf(100, 100),), scan()) is None


def test_tf_rejects_stale_and_conflicting_records():
    assert select_prior_tf((tf(0, 99),), scan(), tolerance_ms=99.) is None
    with pytest.raises(ValueError, match="Conflicting"):
        select_prior_tf((tf(90, 90), tf(90, 90, translation=(2., 0., 0.))), scan())


def test_composed_sensor_pose_and_tilt():
    pose = PoseObservation(ObservationStamp(0, "sensor_header", "odom"), (2., 3., 0.),
                           (0., 0., math.sqrt(.5), math.sqrt(.5)), "base_link")
    origin, yaw = planar_sensor_geometry(pose, tf(1, 1))
    assert origin == pytest.approx((2., 4.))
    assert yaw == pytest.approx(math.pi/2)
    assert planar_sensor_geometry(pose, tf(1, 1, q=(math.sqrt(.5), 0., 0., math.sqrt(.5)))) is None


def test_unknown_blocked_and_real_astar_matches_reference():
    belief = OccupancyBeliefGrid(OccupancyGridMetadata(6, 3, 1.))
    belief.update_scan((.5, 1.5), 0., PlanarLaserScan((4.,), 0., 1., .1, 10., 0.))
    grid = conservative_grid(belief)
    assert grid.passable((1, 1)) and grid.passable((3, 1))
    assert not grid.passable((4, 1))
    assert not grid.passable((0, 1))
    assert not grid.passable((2, 0))
    plan = plan_to_past_pose(belief, (3.5, 1.5), (1.5, 1.5))
    assert plan["status"] == "planned" and plan["steps"] == 2
    assert plan_to_past_pose(belief, (3.5, 1.5), (.5, 1.5))["status"] == "blocked_endpoint"
    assert plan_to_past_pose(belief, (3.5, 1.5), (3.5, 1.5))["status"] == "same_cell"


def test_wider_bag_window_never_allows_future_header_or_bag():
    observation = scan(header=300, bag=300)
    eligible = tf(150, 275)
    records = (eligible, tf(290, 301), tf(301, 299))
    assert select_prior_tf(records, observation) is None
    assert select_prior_tf(records, observation, bag_tolerance_ms=200.) == eligible
    assert select_prior_tf((tf(150, 199),), observation, bag_tolerance_ms=200.) is None
