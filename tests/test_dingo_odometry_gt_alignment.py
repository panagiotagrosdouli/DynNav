"""Unit tests for candidate recorded odometry vs GT XY alignment."""

import math

import numpy as np
import pytest

from scripts.fit_dingo_odometry_to_ground_truth import associate, evaluate_pairs, fit_rigid


def test_recover_known_rigid_transform():
    source = np.asarray([[0., 0.], [2., 0.], [1., 1.], [3., 2.]])
    theta = math.pi / 6
    rotation = np.asarray([[math.cos(theta), math.sin(theta)],
                           [-math.sin(theta), math.cos(theta)]])
    target = source @ rotation + np.asarray([10, -5])
    found_rotation, shift = fit_rigid(source, target)
    assert np.allclose(found_rotation, rotation, atol=1e-10)
    assert np.allclose(shift, [10, -5], atol=1e-10)


def test_holdout_residuals_are_separate():
    source = np.asarray([[i / 10., math.sin(i / 12.)] for i in range(100)])
    target = source + np.array([2., 4.])
    result = evaluate_pairs(source, target)
    assert result["training"]["pairs"] == 70
    assert result["held_out_contiguous_later_30_percent"]["pairs"] == 30
    assert result["held_out_contiguous_later_30_percent"]["rmse_m"] < 1e-10
    assert result["map_to_odom_tf_validated"] is False


def test_unique_timestamp_association():
    odom = [(i * 0.1, i * 0.2, 0.) for i in range(40)]
    gt = [(i * 0.1 + .005, i * 0.2 + 1, 0.) for i in range(40)]
    src, tgt, stats = associate(odom, gt, tolerance_s=.02)
    assert len(src) == len(tgt) == 40
    assert stats["matched_unique_ground_truth_pairs"] == 40


def test_degenerate_registration_fails():
    x = np.zeros((4, 2))
    with pytest.raises(ValueError, match="Degenerate"):
        fit_rigid(x, x)


def test_nonmatching_timestamps_fail():
    odom = [(i * 0.1, i, 0.) for i in range(40)]
    gt = [(100 + i * 0.1, i, 0.) for i in range(40)]
    with pytest.raises(ValueError, match="Insufficient"):
        associate(odom, gt, tolerance_s=.05)
