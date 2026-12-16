"""Synthetic unit fixtures, not real measurement evidence."""
import importlib

import pytest

rssi = importlib.import_module("contributions.06_energy_connectivity.experiments.eval_real_mir100_rssi")
nbv = importlib.import_module("contributions.07_next_best_view.experiments.eval_recorded_scan_novelty")


def test_rssi_strata_preserve_original_result():
    train = [("a",-40.,0.,0.,"r")]*5 + [("a",-80.,1.,0.,"r")]*5
    test = [("a",-45.,0.,0.,"r"),("a",-60.,2.,0.,"r"),("b",-75.,0.,0.,"r")]
    strata = {}
    original = rssi.evaluate(train,test)
    assert rssi.evaluate(train,test,diagnostics=strata)==original
    assert sum(v["n"] for v in strata.values())==len(test)
    assert strata["supported_cell"]["spatial_mae_db"]==5.
    assert strata["known_anchor_only"]["spatial_mae_db"]==0.
    assert strata["unknown_anchor"]["spatial_mae_db"]==15.


def test_rssi_empty_stratum_is_not_zero_error():
    strata = {}
    rows = [("a",-50.,0.,0.,"r")]
    rssi.evaluate(rows,rows,diagnostics=strata)
    assert strata["unknown_anchor"]["n"]==0
    assert strata["unknown_anchor"]["spatial_mae_db"] is None


def test_novelty_signed_errors_and_zero_gain():
    rows = [dict(observed_new_cells=0,optimistic_ray_score=5,previous_gain=0,prefix_mean_gain=2),
            dict(observed_new_cells=4,optimistic_ray_score=2,previous_gain=4,prefix_mean_gain=2)]
    result = nbv.novelty_diagnostics(rows)
    assert result["optimistic_ray_score"]["mean_signed_error_cells"]==1.5
    assert result["optimistic_ray_score"]["overprediction"]==1
    assert result["optimistic_ray_score"]["underprediction"]==1
    assert result["optimistic_ray_score"]["zero_observed_gain"]["mean_prediction_cells"]==5.
    assert result["previous_gain"]["exact"]==2


def test_novelty_empty_rejected():
    with pytest.raises(ValueError):
        nbv.novelty_diagnostics([])
