"""Held-out candidate trajectory-fit epistemic contract tests."""

import pytest

from dynnav_dashboard.real_trajectory_alignment import validate_candidate_alignment


def sample() -> dict:
    return {
        "evidence_class": "candidate_offline_odometry_to_ground_truth_trajectory_fit",
        "bag_sha256": "a" * 64,
        "ground_truth_sha256": "606f9392c1a992c9acdb5e680a9108ef7647ba8943d747435c90dfa56feaa38f",
        "map_to_odom_tf_validated": False,
        "gt_frame_and_base_link_extrinsic_validated": False,
        "geometric_transform_only_candidate": True,
        "physical_dynnav_robot_trials": 0,
        "matched_unique_ground_truth_pairs": 100,
        "training": {"pairs": 70, "rmse_m": .1, "median_error_m": .1, "p95_error_m": .2, "max_error_m": .3},
        "held_out_contiguous_later_30_percent": {"pairs": 30, "rmse_m": .15, "median_error_m": .13, "p95_error_m": .25, "max_error_m": .35},
        "rotation_matrix_xy_row_vector": [[1., 0.], [0., 1.]],
        "translation_xy_m": [0., 0.],
    }


def test_valid_candidate_holdout():
    assert validate_candidate_alignment(sample(), expected_bag_sha256="a" * 64)["training"]["pairs"] == 70


def test_rejects_fake_map_to_odom_validation():
    r = sample()
    r["map_to_odom_tf_validated"] = True
    with pytest.raises(ValueError, match="cannot claim"):
        validate_candidate_alignment(r, expected_bag_sha256="a" * 64)


def test_rejects_missing_heldout():
    r = sample()
    r["held_out_contiguous_later_30_percent"]["pairs"] = 0
    with pytest.raises(ValueError, match="reconcile"):
        validate_candidate_alignment(r, expected_bag_sha256="a" * 64)


def test_rejects_mismatched_bag():
    with pytest.raises(ValueError, match="matching source bag"):
        validate_candidate_alignment(sample(), expected_bag_sha256="b" * 64)
