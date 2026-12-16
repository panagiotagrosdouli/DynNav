"""Independent synthetic contract checks for a pinned Nav2 report verifier.

Usage: python verify_nav2_report.py /path/to/verify_mission.py
No ROS, Gazebo, physical robot, or recorded-data validation is performed.
"""

import argparse
import copy
import hashlib
import importlib.util
import math
from pathlib import Path


SHA = "a" * 40


def fixture(mission):
    report = {"id": mission, "passed": True, "physical_robot_trials": 0,
              "legs": [], "planning_attempts": []}
    for i in range(2 if mission == "C04" else 1):
        start, goal = ([0.0, 0.0], [1.0, 0.0]) if i == 0 else ([1.0, 0.0], [0.0, 0.0])
        final = goal.copy()
        hashes = {"map_sha256": "b" * 64, "map_geometry_sha256": "c" * 64}
        report["legs"].append(dict(hashes, leg=i, passed=True, status=4, error_code=0,
                                   start_map_xy=start, goal_map_xy=goal, final_map_xy=final,
                                   points=[start, goal], final_error_m=math.dist(final, goal),
                                   odom_displacement_m=1.0))
        report["planning_attempts"].append(dict(hashes, leg=i, native_path_validated=True))
    return report


def verify_contract(module):
    checks = []
    for mission in ("C01", "C03", "C04", "C07"):
        checks.append((f"valid_{mission}", fixture(mission), mission, SHA, True))
    base = fixture("C04")
    # The producer computes final_error_m from final_map_xy and goal_map_xy.
    # Check inconsistent summaries independently rather than trusting that scalar.
    cases = (
        ("aborted_action", "legs", "status", 6),
        ("nonzero_action_error", "legs", "error_code", 1),
        ("reported_goal_error_over_limit", "legs", "final_error_m", 0.151),
        ("too_little_odometry", "legs", "odom_displacement_m", 0.299),
        ("native_path_not_validated", "planning_attempts", "native_path_validated", False),
        ("contradictory_map_digest", "planning_attempts", "map_sha256", "d" * 64),
        ("far_from_goal_despite_zero_reported_error", "legs", "final_map_xy", [1.0, 0.0]),
        ("contradictory_native_planning_failure", "planning_attempts", "planning_failure", "synthetic failure"),
    )
    for name, section, key, value in cases:
        report = copy.deepcopy(base)
        report[section][1][key] = value
        checks.append((name, report, "C04", SHA, False))
    checks.append(("wrong_revision", base, "C04", "d" * 40, False))
    report = copy.deepcopy(base)
    report["legs"].pop()
    checks.append(("missing_return_leg", report, "C04", SHA, False))
    failed = 0
    for name, report, mission, revision, accepted in checks:
        try:
            module.verify(report, mission, revision, SHA)
            observed = True
        except ValueError:
            observed = False
        if observed != accepted:
            failed += 1
            print(f"FAIL {name}: {'accepted' if observed else 'rejected'}, "
                  f"expected {'accept' if accepted else 'reject'}")
        else:
            print(f"PASS {name}")
    print(f"{len(checks) - failed}/{len(checks)} contract checks passed")
    return int(bool(failed))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    payload = args.source.read_bytes()
    print("source Git blob:", hashlib.sha1(f"blob {len(payload)}\0".encode() + payload).hexdigest())
    spec = importlib.util.spec_from_file_location("candidate_nav2_report", args.source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return verify_contract(module)


if __name__ == "__main__":
    raise SystemExit(main())
