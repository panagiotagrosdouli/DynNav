"""C02 empirical residual intervals on authentic LILocBench observations.

Candidate XY alignment only; not a certified transform or covariance estimate.
Chronological holdout is not an independent site or exchangeable calibration.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from dynnav.recorded_dingo_adapter import DINGO_SHA256, load_dingo_recorded_dataset
from scripts.analyze_lilocbench_ground_truth import SOURCE_URL, read_tum_poses
from scripts.fit_dingo_odometry_to_ground_truth import (
    EXPECTED_GT_SHA256,
    associate,
    fit_rigid,
)


def evaluate_pairs(source: np.ndarray, target: np.ndarray) -> dict:
    if source.shape != target.shape or source.ndim != 2 or source.shape[1] != 2:
        raise ValueError("Expected paired XY arrays")
    if len(source) < 100 or not np.isfinite(source).all() or not np.isfinite(target).all():
        raise ValueError("Insufficient or invalid paired observations")
    n = len(source)
    fit_end, calibration_end = int(.4 * n), int(.7 * n)
    rot, translation = fit_rigid(source[:fit_end], target[:fit_end])
    residual = np.linalg.norm(source @ rot + translation - target, axis=1)
    fit = residual[:fit_end]
    cal = residual[fit_end:calibration_end]
    test = residual[calibration_end:]
    methods = {}
    for nominal in (.5, .9, .95):
        radii = {
            "fit_only": float(np.quantile(fit, nominal, method="higher")),
            "calibration_segment": float(np.quantile(cal, nominal, method="higher")),
        }
        methods[str(nominal)] = {
            name: {
                "radius_m": radius,
                "covered": int(np.count_nonzero(test <= radius)),
                "test_count": len(test),
                "empirical_coverage": float(np.mean(test <= radius)),
            }
            for name, radius in radii.items()
        }
    return {
        "split_indices": {
            "fit": [0, fit_end],
            "calibration": [fit_end, calibration_end],
            "test": [calibration_end, n],
        },
        "fit_rmse_m": float(np.sqrt(np.mean(fit**2))),
        "calibration_rmse_m": float(np.sqrt(np.mean(cal**2))),
        "test_rmse_m": float(np.sqrt(np.mean(test**2))),
        "methods": methods,
        "rotation": rot.tolist(),
        "translation_m": translation.tolist(),
    }


def evaluate(bag: Path, ground_truth: Path) -> dict:
    digest = hashlib.sha256(ground_truth.read_bytes()).hexdigest()
    if digest != EXPECTED_GT_SHA256:
        raise ValueError("Ground truth differs from frozen official source")
    data = load_dingo_recorded_dataset(bag)
    odom = [
        (p.stamp.time_ns * 1e-9, p.position_xyz_m[0], p.position_xyz_m[1])
        for p in data.poses
    ]
    gt = [(t, x, y) for t, x, y, _ in read_tum_poses(ground_truth)]
    source, target, pairing = associate(odom, gt, tolerance_s=.1)
    return {
        "contribution_id": "C02",
        "evidence_class": "real_recorded_candidate_xy_residual_interval_evaluation",
        "dataset": "LILocBench",
        "sequence": "dynamics_0",
        "bag_sha256": DINGO_SHA256,
        "ground_truth_sha256": digest,
        "ground_truth_source": SOURCE_URL,
        "source_license": data.provenance.license_id,
        "pairing": pairing,
        **evaluate_pairs(source, target),
        "clock_alignment_validated": False,
        "extrinsics_validated": False,
        "physical_robot_trials": 0,
        "limitations": [
            "Candidate XY fit, not a certified TF or sensor covariance calibration.",
            "One sequence with temporally dependent observations; no coverage guarantee.",
            "Nearest numeric timestamps do not certify synchronized clocks.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bag", type=Path)
    parser.add_argument("ground_truth", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = evaluate(args.bag, args.ground_truth)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    encoded = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
    args.output.write_text(encoded, encoding="utf-8")
    print(encoded)


if __name__ == "__main__":
    main()
