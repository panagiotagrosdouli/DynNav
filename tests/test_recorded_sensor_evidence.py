"""Strict provenance and scientific-claim guards for real recorded sensors."""

import pytest

from dynnav_dashboard.recorded_sensor_evidence import validate_report
from scripts.combine_recorded_dingo_sensors import combine


def lidar() -> dict:
    return {
        "bag_sha256": "a" * 64,
        "source_bag_size_bytes": 200,
        "scans_evaluated": 5,
        "topic_names": ["/scan"],
        "invalid_laser_frames": 0,
        "physical_robot_executed_c05": False,
        "physical_robot_trials": 0,
        "proxy_not_probability": True,
        "c05_safety_statistics": {"n_steps": 5},
    }


def odom() -> dict:
    return {
        "bag_sha256": "a" * 64,
        "bag_bytes": 200,
        "accepted_steps": 4,
        "rejected_steps": 0,
        "observed_planar_odometry_distance_m": 1.25,
        "odometry_topic": "/odom",
        "assumed_energy_per_meter_j": 20,
        "modeled_energy_j": 25,
        "energy_measurement_real": False,
        "real_link_quality_observed": False,
        "c06_controlled_original_robot": False,
        "physical_robot_trials": 0,
    }


def test_combined_report_marks_observations_vs_assumptions() -> None:
    result = validate_report(combine(lidar(), odom()))
    assert result["recorded_lidar_scans_evaluated"] == 5
    assert result["recorded_odometry_distance_m"] == 1.25
    assert result["physical_dynnav_robot_trials"] == 0
    assert result["modeled_energy_not_measured"] is True


def test_rejects_different_bags() -> None:
    x = odom()
    x["bag_sha256"] = "b" * 64
    with pytest.raises(ValueError, match="identical"):
        combine(lidar(), x)


def test_rejects_fake_hardware_claim() -> None:
    result = combine(lidar(), odom())
    result["physical_dynnav_robot_trials"] = 1
    with pytest.raises(ValueError, match="cannot claim"):
        validate_report(result)
