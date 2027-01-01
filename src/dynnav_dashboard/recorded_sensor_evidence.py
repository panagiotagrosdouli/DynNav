"""Validate an aggregate offline recorded-sensor report before presentation."""

from __future__ import annotations

import json
import math

REQUIRED = {
    "bag_sha256",
    "bag_bytes",
    "recorded_lidar_scans_evaluated",
    "recorded_odometry_accepted_steps",
    "recorded_odometry_distance_m",
    "lidar_proximity_proxy_not_collision_probability",
    "modeled_energy_not_measured",
    "real_battery_or_wireless_link_measurements",
    "physical_dynnav_robot_trials",
    "planner_comparison_performed",
}


def validate_report(report: dict) -> dict:
    """Raise ``ValueError`` unless the report has the expected form and scope."""
    if not isinstance(report, dict) or REQUIRED - report.keys():
        raise ValueError("Missing recorded-sensor evidence fields")
    if report.get("evidence_class") != "prerecorded_physical_dingo_sensor_offline_replay":
        raise ValueError("Evidence class must identify offline real-data replay")
    sha = report["bag_sha256"]
    if not isinstance(sha, str) or len(sha) != 64 or any(c not in "0123456789abcdef" for c in sha):
        raise ValueError("Invalid original bag SHA-256")
    for key in ("recorded_lidar_scans_evaluated", "recorded_odometry_accepted_steps"):
        if not isinstance(report[key], int) or report[key] < 1:
            raise ValueError(f"Invalid recorded sample count: {key}")
    meters = report["recorded_odometry_distance_m"]
    if not isinstance(meters, int | float) or not math.isfinite(meters) or meters < 0:
        raise ValueError("Invalid measured odometry distance")
    if (
        report["physical_dynnav_robot_trials"] != 0
        or report["planner_comparison_performed"] is not False
        or report["lidar_proximity_proxy_not_collision_probability"] is not True
        or report["modeled_energy_not_measured"] is not True
        or report["real_battery_or_wireless_link_measurements"] is not False
    ):
        raise ValueError("Offline reports cannot claim physical efficacy, probability or battery/link evidence")
    return report


def parse_report(text: str) -> dict:
    """Read a report from JSON text and validate it."""
    return validate_report(json.loads(text))
