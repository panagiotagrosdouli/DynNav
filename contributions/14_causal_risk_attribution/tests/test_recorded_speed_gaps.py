"""Synthetic numerical regression, not evidence of physical interventions."""
import importlib.util
from pathlib import Path

import numpy as np
import pytest

spec=importlib.util.spec_from_file_location("c14_speed_gap_evaluator",Path(__file__).resolve().parents[1]/"experiments"/"eval_real_dingo_hypothetical_scm.py")
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

def test_speed_changes_exclude_missing_interval():
    rates=np.array([[1.,1.,0.],[2.,2.,1.],[4.,20.,3.],[5.,22.,4.]])
    dv,t=m.consecutive_speed_changes(rates)
    np.testing.assert_allclose(dv,[1.,2.])
    np.testing.assert_allclose(t,[2.,5.])

def test_invalid_interval_rejected():
    with pytest.raises(ValueError,match="chronology"):
        m.consecutive_speed_changes([[1.,1.,1.],[2.,2.,1.]])
