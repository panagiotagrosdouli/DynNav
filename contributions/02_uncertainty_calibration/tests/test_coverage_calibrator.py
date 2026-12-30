"""Coverage calibration must improve coverage, which median scaling does not."""

import sys
from pathlib import Path

import numpy as np
import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE / "code"), str(BASE / "experiments")]

import uncertainty_calibrator as cal  # noqa: E402
from eval_uncertainty_calibration import generate_synthetic_data  # noqa: E402


def split(seed, scale=1.0, n=4000):
    prediction, target, sigma = generate_synthetic_data(n, seed, scale)
    error = cal.absolute_error(prediction, target)
    return error[: n // 2], sigma[: n // 2], error[n // 2 :], sigma[n // 2 :]


@pytest.mark.parametrize("scale", [0.5, 1.0, 2.0])
def test_held_out_coverage_is_restored_whatever_the_raw_bias(scale):
    for seed in range(10):
        train_error, train_sigma, error, sigma = split(seed, scale)
        fitted = cal.CoverageCalibrator(10).fit(train_error, train_sigma).transform(sigma)
        median = cal.GlobalScaleCalibrator().fit(train_error, train_sigma).transform(sigma)
        assert abs(cal.coverage(error, fitted, 1.0) - 0.6827) < 0.04
        gap, raw_gap, median_gap = (cal.conditional_coverage_error(error, s, sigma) for s in (fitted, sigma, median))
        assert gap < 0.5 * median_gap
        # An unbiased sigma leaves nothing to gain; a biased one must improve clearly.
        assert gap < (raw_gap + 0.02 if scale == 1.0 else 0.4 * raw_gap)


def test_global_scale_is_the_finite_sample_quantile():
    error = np.arange(1.0, 100.0)
    fitted = cal.CoverageCalibrator(1, level=0.9).fit(error, np.ones(99))
    assert fitted.scales_[0] == 90.0


def test_invalid_use_is_rejected():
    with pytest.raises(ValueError, match="too few"):
        cal.CoverageCalibrator(1, level=0.99).fit([1.0, 2.0], [1.0, 1.0])
    with pytest.raises(RuntimeError):
        cal.CoverageCalibrator().transform([1.0])


def test_tied_sigmas_merge_bins_instead_of_failing():
    error = np.arange(1.0, 101.0) / 100
    fitted = cal.CoverageCalibrator(10).fit(error, np.ones(100))
    assert fitted.scales_.size == 1
    assert fitted.scales_[0] == pytest.approx(cal.CoverageCalibrator(1).fit(error, np.ones(100)).scales_[0])
    mixed = np.r_[np.full(95, 1.0), [2.0, 2.5, 3.0, 3.5, 4.0]]
    fitted = cal.CoverageCalibrator(10).fit(error, mixed)
    assert np.all(np.isfinite(fitted.transform(mixed))) and fitted.scales_.size == fitted.edges_.size + 1
