"""Regression tests for legacy calibration inputs."""

import math

import pytest

from neural_uncertainty.calibration_methods import (
    AffineCalibrator,
    HistogramCalibrator,
    compute_calibration_metrics,
)


@pytest.mark.parametrize(
    "sigma,error",
    [([], []), ([1], [1, 2]), ([[1]], [[1]]), ([float("nan")], [1]), ([-1], [1]), ([1], [-1])],
)
def test_invalid_samples(sigma, error):
    with pytest.raises(ValueError):
        compute_calibration_metrics(sigma, error)
    for calibrator in (AffineCalibrator(), HistogramCalibrator()):
        with pytest.raises(ValueError):
            calibrator.fit(sigma, error)


@pytest.mark.parametrize("bins", [0, -1, True, 1.5])
def test_invalid_bins(bins):
    with pytest.raises(ValueError):
        HistogramCalibrator(bins)
    with pytest.raises(ValueError):
        compute_calibration_metrics([1], [1], bins)


def test_unit_gaussian_nll():
    result = compute_calibration_metrics([1], [1])
    assert result.nll == pytest.approx((math.log(2 * math.pi) + 1) / 2)
    assert result.mae == result.mse == result.ece == 0
