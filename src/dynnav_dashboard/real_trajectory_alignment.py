"""Validate held-out real odometry-vs-GT trajectory fit without claiming map TF."""

from __future__ import annotations

import json
import math


def validate_candidate_alignment(report: dict, *, expected_bag_sha256: str) -> dict:
    """Raise ``ValueError`` unless the report has the expected form and scope."""
    if (
        not isinstance(report, dict)
        or report.get("evidence_class") != "candidate_offline_odometry_to_ground_truth_trajectory_fit"
    ):
        raise ValueError("Unexpected trajectory registration evidence")
    if report.get("bag_sha256") != expected_bag_sha256:
        raise ValueError("Ground-truth comparison must use the matching source bag")
    if report.get("ground_truth_sha256") != "606f9392c1a992c9acdb5e680a9108ef7647ba8943d747435c90dfa56feaa38f":
        raise ValueError("Unknown source ground truth")
    if (
        report.get("map_to_odom_tf_validated") is not False
        or report.get("gt_frame_and_base_link_extrinsic_validated") is not False
    ):
        raise ValueError("Candidate trajectory fit cannot claim verified map frame or body extrinsic")
    if report.get("geometric_transform_only_candidate") is not True or report.get("physical_dynnav_robot_trials") != 0:
        raise ValueError("Unverified trajectory fit cannot claim physical efficacy")
    count = report.get("matched_unique_ground_truth_pairs")
    training = report.get("training")
    held = report.get("held_out_contiguous_later_30_percent")
    if not isinstance(count, int) or count < 30 or not isinstance(training, dict) or not isinstance(held, dict):
        raise ValueError("Insufficient held-out evidence")
    if training.get("pairs", 0) + held.get("pairs", 0) != count or held.get("pairs", 0) < 1:
        raise ValueError("Train/holdout split does not reconcile")
    for key in ("rmse_m", "median_error_m", "p95_error_m", "max_error_m"):
        for segment in (training, held):
            v = segment.get(key)
            if not isinstance(v, float | int) or not math.isfinite(v) or v < 0:
                raise ValueError("Invalid residual metric")
    matrix = report.get("rotation_matrix_xy_row_vector")
    shift = report.get("translation_xy_m")
    if (
        not isinstance(matrix, list)
        or len(matrix) != 2
        or any(not isinstance(row, list) or len(row) != 2 for row in matrix)
    ):
        raise ValueError("Invalid candidate SE2 rotation")
    if not isinstance(shift, list) or len(shift) != 2:
        raise ValueError("Invalid candidate SE2 translation")
    if not all(isinstance(v, float | int) and math.isfinite(v) for row in matrix for v in row) or not all(
        isinstance(v, float | int) and math.isfinite(v) for v in shift
    ):
        raise ValueError("Nonfinite candidate SE2 parameters")
    return report


def parse_candidate_alignment(raw: str, *, expected_bag_sha256: str) -> dict:
    """Read a report from JSON text and validate it."""
    return validate_candidate_alignment(json.loads(raw), expected_bag_sha256=expected_bag_sha256)
