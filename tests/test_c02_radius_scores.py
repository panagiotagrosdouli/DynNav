"""Software-only checks, not physical measurements."""
import importlib

import numpy as np
import pytest

prefix = "contributions.02_uncertainty_calibration.code."
scores = importlib.import_module(prefix + "radius_scores")
cal = importlib.import_module(prefix + "uncertainty_calibrator")


def test_pinball_and_exceedance():
    result = scores.radius_diagnostics([0., 2.], [1., 1.], .9)
    assert result["coverage"] == .5
    assert result["mean_pinball_loss_m"] == pytest.approx(.5)
    assert result["mean_exceedance_m"] == .5
    assert result["max_exceedance_m"] == 1.


def test_fit_only_strata():
    threshold, strata = scores.motion_strata([0., 2.], [0., 1., 2.])
    assert threshold == 1.
    assert strata["above_fit_median"].tolist() == [False, False, True]


@pytest.mark.parametrize("errors,radii,level", [([-1.],[1.],.9),([1.],[-1.],.9),
    ([1.],[float("nan")],.9),([1.],[1.],1.),([1.,2.],[1.],.9)])
def test_bad_radii(errors,radii,level):
    with pytest.raises(ValueError):
        scores.radius_diagnostics(errors,radii,level)


@pytest.mark.parametrize("cls", [cal.GlobalScaleCalibrator, cal.QuantileBinCalibrator])
def test_negative_uncertainty_rejected(cls):
    with pytest.raises(ValueError):
        cls().fit([1.],[-1.])
    with pytest.raises(ValueError):
        cls().fit([-1.],[1.])
    fitted = cls().fit([1.,2.],[1.,2.])
    with pytest.raises(ValueError):
        fitted.transform([-1.])


def test_invalid_coverage_multiplier():
    with pytest.raises(ValueError):
        cal.coverage([1.],[1.],float("nan"))
