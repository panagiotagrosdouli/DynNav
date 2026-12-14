"""Reproduce the recorded cross-site min/coverage versus ROS scan q10 proxy audit.

The range bounds are experimental assumptions, not recovered sensor metadata.
No middleware, collision labels, actuation or policy tuning.
"""
import argparse
import json
import math
from pathlib import Path
import struct

from eval_native_cross_site_pareto import SOURCES, proxy, read_site
from lidar_proximity import proximity_proxy


def f32(value):
    return struct.unpack("f", struct.pack("f", value))[0]


def audit(site, rows):
    result = dict(n=0, min_critical=0, q10_critical=0, min_only_critical=0,
                  q10_only_critical=0, coverage_faults=0, q10_empty=0)
    differences = []
    for _, ranges in rows:
        minimum, fault = proxy(site, ranges)
        minimum = 1.0 if fault else minimum
        q10, quantile = proximity_proxy([f32(x) for x in ranges], f32(.05), f32(8.))
        a, b = minimum >= .95, q10 >= .95
        result["n"] += 1
        result["min_critical"] += int(a)
        result["q10_critical"] += int(b)
        result["min_only_critical"] += int(a and not b)
        result["q10_only_critical"] += int(b and not a)
        result["coverage_faults"] += int(fault)
        result["q10_empty"] += int(quantile is None)
        differences.append(abs(minimum - q10))
    if not differences:
        raise ValueError("No recorded scans")
    result["mean_abs_difference"] = math.fsum(differences) / len(differences)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--expected", type=Path)
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    sites = {site: {"sha": SOURCES[site][1], **audit(site, read_site(site, args.cache))}
             for site in SOURCES}
    if args.expected:
        reference = json.loads(args.expected.read_text())["sites"]
        if sites.keys() != reference.keys():
            raise AssertionError("Site mismatch")
        for site, observed in sites.items():
            for key, value in observed.items():
                target = reference[site][key]
                if key == "mean_abs_difference":
                    if not math.isclose(value, target, rel_tol=0, abs_tol=1e-10):
                        raise AssertionError((site, key, value, target))
                elif value != target:
                    raise AssertionError((site, key, value, target))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({"scope": "Native Python offline comparison of pinned recorded scans; no ROS middleware or collision labels",
                                      "assumed_range_m": [.05, 8.], "critical_threshold": .95,
                                      "sites": sites}, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
