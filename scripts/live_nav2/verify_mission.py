"""Fail-closed verification of a successful live Nav2 mission report.

This checks report consistency and source identity, not physical measurements,
ROS execution, or artifact authenticity. Failed runs must still be retained.
"""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path


def finite_number(value):
    if type(value) not in (int, float):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def planar_xy(value):
    return (isinstance(value, list | tuple) and len(value) == 2
            and all(finite_number(v) for v in value))


def described_xy(value):
    """Return the finite map coordinate in a planning-attempt descriptor."""
    if not isinstance(value, dict) or not planar_xy(value.get("map_xy")):
        raise ValueError("invalid planning coordinate descriptor")
    return tuple(value["map_xy"])


def check_geometry(geometry, expected_hash, i):
    """Bind the recorded geometry to Grid's canonical SHA-256 serialization."""
    fields = {"frame", "shape", "resolution_m", "origin_xyz", "origin_quaternion", "yaw_rad"}
    if (not isinstance(geometry, dict) or set(geometry) != fields
            or geometry["frame"] != "map"):
        raise ValueError(f"leg {i}: invalid map geometry")
    shape = geometry["shape"]
    if (not isinstance(shape, list) or len(shape) != 2
            or not all(type(v) is int and v > 0 for v in shape)):
        raise ValueError(f"leg {i}: invalid map geometry shape")
    resolution, yaw = geometry["resolution_m"], geometry["yaw_rad"]
    if not finite_number(resolution) or resolution <= 0 or not finite_number(yaw):
        raise ValueError(f"leg {i}: invalid map geometry scalar")
    canonical = dict(geometry, resolution_m=float(resolution), yaw_rad=float(yaw))
    for key, length in (("origin_xyz", 3), ("origin_quaternion", 4)):
        vector = geometry[key]
        if (not isinstance(vector, list) or len(vector) != length
                or not all(finite_number(v) for v in vector)):
            raise ValueError(f"leg {i}: invalid map geometry {key}")
        canonical[key] = [float(v) for v in vector]
    # Grid emits integer dimensions and floating-point ROS geometry fields.
    # This proves consistency of the recorded geometry, not map authenticity.
    actual = hashlib.sha256(json.dumps(canonical, sort_keys=True,
                                       allow_nan=False).encode()).hexdigest()
    if actual != expected_hash:
        raise ValueError(f"leg {i}: map geometry digest mismatch")


def check_path(leg, attempt, i):
    points = leg.get("points")
    if (not isinstance(points, list) or len(points) < 2
            or not all(planar_xy(point) for point in points)):
        raise ValueError(f"leg {i}: invalid controller path evidence")
    if any(not 0. < math.dist(a, b) < math.inf for a, b in zip(points, points[1:], strict=False)):
        raise ValueError(f"leg {i}: invalid controller path segment")

    geometry = attempt.get("geometry")
    resolution = leg.get("map_resolution_m")
    if (not finite_number(resolution) or resolution <= 0
            or not isinstance(geometry, dict)
            or not finite_number(geometry.get("resolution_m"))
            or geometry["resolution_m"] != resolution):
        raise ValueError(f"leg {i}: inconsistent map resolution")

    check_geometry(geometry, leg["map_geometry_sha256"], i)

    start = leg.get("start_map_xy")
    if not planar_xy(start) or tuple(start) != described_xy(attempt.get("start")):
        raise ValueError(f"leg {i}: inconsistent planning start")
    # Native paths begin at the center of the grid cell containing the map
    # pose. A pose at a cell corner is half a cell diagonal from the center.
    # This numerical consistency bound is not a collision/clearance check.
    center_bound = resolution / math.sqrt(2.) + 1e-9
    if math.dist(start, points[0]) > center_bound:
        raise ValueError(f"leg {i}: controller path disconnected from start")
    if not planar_xy(leg.get("goal_map_xy")) or tuple(points[-1]) != tuple(leg["goal_map_xy"]):
        raise ValueError(f"leg {i}: controller path endpoint differs from action goal")
    return center_bound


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
    home = None
    prior_final = None
    for i, (leg, attempt) in enumerate(zip(legs, attempts, strict=False)):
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
        center_bound = check_path(leg, attempt, i)
        if mission_id == "C04":
            # Retain the conservative recorded-pose gate pending a timestamped
            # handoff protocol. These are separate TF queries; even exact
            # agreement cannot prove uninterrupted motion, and a nonzero
            # difference can be a legitimate localization update.
            if i:
                gap = math.dist(leg["start_map_xy"], prior_final)
                if gap > 1e-6:
                    # The action result can be emitted before the robot has
                    # fully settled. Accept a bounded settling displacement
                    # only when the stationary handoff records the same two
                    # poses and proves the gate passed.
                    transition = report.get("interleg_transition")
                    expected_gap = transition.get("map_gap_m") if isinstance(transition, dict) else None
                    if (not isinstance(transition, dict)
                            or transition.get("stationary_gate_passed") is not True
                            or tuple(transition.get("outbound_final_map_xy", ())) != prior_final
                            or tuple(transition.get("return_start_map_xy", ())) != tuple(leg["start_map_xy"])
                            or not finite_number(expected_gap)
                            or not math.isclose(expected_gap, gap, rel_tol=0., abs_tol=1e-9)
                            or gap > leg["map_resolution_m"]):
                        raise ValueError("return leg start contradicts outbound final pose "
                                         f"under the recorded-pose gate (map delta={gap:.9g} m; "
                                         "continuous motion unverified)")
            reported_home = described_xy(attempt.get("home"))
            if i == 0:
                home = reported_home
                if home != tuple(leg['start_map_xy']):
                    raise ValueError('outbound home differs from recorded planning start')
                if attempt.get("target") is not None:
                    raise ValueError("outbound leg has an unexpected return target")
            elif (reported_home != home or described_xy(attempt.get("target")) != home
                  or math.dist(goal, home) > center_bound):
                raise ValueError("return leg does not target the original home cell")
            prior_final = tuple(final)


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
