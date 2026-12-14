"""Validate and combine offline C05 LiDAR and C06 odometry reports.

Only recorded observations are real. Risk and energy values are modeled proxies.
No physical DynNav controller was run on the original Dingo robot.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path


def combine(lidar: dict, odom: dict) -> dict:
    """Reject mixed datasets and overclaimed physical measurements."""
    if lidar.get("bag_sha256") != odom.get("bag_sha256"):
        raise ValueError("LiDAR and odometry reports must use the identical ROS bag")
    sha = lidar.get("bag_sha256", "")
    if not isinstance(sha, str) or len(sha) != 64 or any(x not in "0123456789abcdef" for x in sha):
        raise ValueError("Missing or invalid bag SHA-256")
    if lidar.get("source_bag_size_bytes") != odom.get("bag_bytes"):
        raise ValueError("LiDAR and odometry bag sizes differ")
    if lidar.get("physical_robot_executed_c05") is not False or odom.get("c06_controlled_original_robot") is not False:
        raise ValueError("Offline evidence cannot assert physical control")
    if lidar.get("physical_robot_trials") != 0 or odom.get("physical_robot_trials") != 0:
        raise ValueError("Offline evidence cannot assert physical DynNav trials")
    if lidar.get("proxy_not_probability") is not True:
        raise ValueError("LiDAR score must be identified as a proximity proxy")
    if odom.get("energy_measurement_real") is not False or odom.get("real_link_quality_observed") is not False:
        raise ValueError("Battery and radio were not measured in this dataset")
    scans = lidar.get("scans_evaluated", 0)
    accepted = odom.get("accepted_steps", 0)
    distance = odom.get("observed_planar_odometry_distance_m")
    if not isinstance(scans, int) or scans < 1 or not isinstance(accepted, int) or accepted < 1:
        raise ValueError("No observed LiDAR scans / odometry steps")
    if not isinstance(distance, (int, float)) or not math.isfinite(distance) or distance < 0:
        raise ValueError("Invalid observed odometry distance")
    return {
        "evidence_class": "prerecorded_physical_dingo_sensor_offline_replay",
        "dataset": "LILocBench",
        "sequence": "dynamics_0",
        "bag_sha256": sha,
        "bag_bytes": odom["bag_bytes"],
        "recorded_lidar_scans_evaluated": scans,
        "lidar_topic_names": lidar["topic_names"],
        "invalid_laser_frames": lidar["invalid_laser_frames"],
        "recorded_odometry_accepted_steps": accepted,
        "recorded_odometry_rejected_steps": odom["rejected_steps"],
        "recorded_odometry_distance_m": distance,
        "odometry_topic": odom["odometry_topic"],
        "c05_offline_policy_statistics": lidar["c05_safety_statistics"],
        "assumed_energy_per_meter_j": odom["assumed_energy_per_meter_j"],
        "modeled_energy_j": odom["modeled_energy_j"],
        "modeled_energy_not_measured": True,
        "lidar_proximity_proxy_not_collision_probability": True,
        "real_battery_or_wireless_link_measurements": False,
        "physical_dynnav_robot_trials": 0,
        "planner_comparison_performed": False,
        "limitations": (
            "Authentic recorded LaserScan and Odometry were processed offline. "
            "The original robot was not controlled by DynNav C05/C06, "
            "proximity is not calibrated collision risk, and energy is modeled "
            "rather than measured. Sensor frame/time alignment has not been "
            "validated by this summary."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lidar", required=True, type=Path)
    parser.add_argument("--odometry", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    lidar = json.loads(args.lidar.read_text(encoding="utf-8"))
    odom = json.loads(args.odometry.read_text(encoding="utf-8"))
    combined = combine(lidar, odom)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(combined, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(combined, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
