"""Fail-closed verification of a successful live Nav2 mission report.

This checks report consistency and source identity, not physical measurements,
ROS execution, or artifact authenticity. Failed runs must still be retained.
"""
import argparse
import json
import math
from pathlib import Path
import re


def finite_number(value):
    if type(value) not in (int, float):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def planar_xy(value):
    return (isinstance(value, (list, tuple)) and len(value) == 2
            and all(finite_number(v) for v in value))


def verify(report, mission_id, recorded_sha, expected_sha):
    if not re.fullmatch(r"[0-9a-f]{40}", expected_sha) or recorded_sha.strip() != expected_sha:
        raise ValueError("source revision mismatch")
    if mission_id not in ("C01", "C03", "C04", "C07"):
        raise ValueError("unsupported mission")
    if report.get("id") != mission_id or report.get("passed") is not True or "failure" in report:
        raise ValueError("mission did not report success")
    if type(report.get("physical_robot_trials")) is not int or report["physical_robot_trials"] != 0:
        raise ValueError("simulation-only scope missing")
    legs = report.get("legs")
    attempts = report.get("planning_attempts")
    count = 2 if mission_id == "C04" else 1
    if not isinstance(legs, list) or not isinstance(attempts, list) or len(legs) != count or len(attempts) != count:
        raise ValueError("incorrect mission leg count")
    for i, (leg, attempt) in enumerate(zip(legs, attempts)):
        if not isinstance(leg, dict) or not isinstance(attempt, dict):
            raise ValueError(f"leg {i}: invalid report record")
        if "planning_failure" in attempt:
            raise ValueError(f"leg {i}: contradictory native planning failure")
        if (type(leg.get("leg")) is not int or type(attempt.get("leg")) is not int
                or leg["leg"] != i or attempt["leg"] != i
                or attempt.get("native_path_validated") is not True):
            raise ValueError(f"leg {i}: native path evidence missing")
        for key in ("map_sha256", "map_geometry_sha256"):
            value = leg.get(key)
            if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value) or value != attempt.get(key):
                raise ValueError(f"leg {i}: inconsistent {key}")
        if leg.get("passed") is not True or type(leg.get("status")) is not int or leg["status"] != 4 or type(leg.get("error_code")) is not int or leg["error_code"] != 0:
            raise ValueError(f"leg {i}: action failed")
        for key, lower, upper in (("final_error_m", 0., .15), ("odom_displacement_m", .30, math.inf)):
            value = leg.get(key)
            if not finite_number(value) or not lower <= value <= upper:
                raise ValueError(f"leg {i}: strict {key} gate failed")
        goal, final = leg.get("goal_map_xy"), leg.get("final_map_xy")
        if not planar_xy(goal) or not planar_xy(final):
            raise ValueError(f"leg {i}: invalid planar goal/final coordinates")
        measured_error = math.dist(final, goal)
        # Numerical agreement only: the independent 0.15 m bound is exact.
        if (not math.isfinite(measured_error) or measured_error > .15
                or not math.isclose(measured_error, leg["final_error_m"], rel_tol=0., abs_tol=1e-9)):
            raise ValueError(f"leg {i}: inconsistent coordinate-derived final error")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--id", required=True, choices=("C01", "C03", "C04", "C07"))
    parser.add_argument("--expected-sha", required=True)
    args = parser.parse_args()
    verify(json.loads((args.out / "mission.json").read_text()), args.id,
           (args.out / "source_revision.txt").read_text(), args.expected_sha)
    print(f"Report consistency PASS: {args.id} at {args.expected_sha}")


if __name__ == "__main__":
    main()
