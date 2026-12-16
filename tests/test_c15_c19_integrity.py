"""Synthetic input regression fixtures; not physical or recorded-data validation."""
import importlib.util
import sys
from pathlib import Path
import numpy as np
import pytest

ROOT=Path(__file__).resolve().parents[1]
def load(name,relative):
    spec=importlib.util.spec_from_file_location(name,ROOT/relative)
    module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module
    spec.loader.exec_module(module)
    return module

fed=load("c16_integrity","contributions/16_federated_nav_learning/experiments/eval_real_dingo_pseudoclient_fedavg.py")
shield=load("c18_integrity","contributions/18_formal_safety_shields/formal_safety_shields.py")
mission=load("c19_integrity","contributions/19_llm_mission_planner/llm_mission_planner.py")

@pytest.mark.parametrize("pred,true",[(np.zeros((2,3)),np.zeros((1,3))),(np.zeros((0,3)),np.zeros((0,3))),(np.full((2,3),np.nan),np.zeros((2,3)))])
def test_c16_invalid_metrics(pred,true):
    with pytest.raises(ValueError):
        fed.metric(pred,true)

def test_c16_valid_metrics():
    result=fed.metric([[3.,4.,1.]],[[0.,0.,0.]])
    assert result=={"translation_rmse_m":5.,"heading_rmse_rad":1.}

def test_c18_history_is_snapshot():
    m=shield.STLMonitor([("x",shield.STLAtom(lambda x:x[0]))])
    state=np.array([1.,2.])
    m.update(state)
    state[0]=-10.
    assert m.is_safe()
    assert m._trajectory[0][0]==1.

def test_c18_invalid_state_does_not_enter_history():
    m=shield.STLMonitor([("x",shield.STLAtom(lambda x:x[0]))])
    m.update(np.array([1.,2.]))
    with pytest.raises(ValueError):
        m.update(np.array([np.nan,2.]))
    assert len(m._trajectory)==1

def test_c18_invalid_predicate_does_not_enter_history():
    m=shield.STLMonitor([("x",shield.STLAtom(lambda x:float("nan")))])
    with pytest.raises(ValueError):
        m.update(np.array([1.,2.]))
    assert not m._trajectory

def test_c19_unapproved_label_clears_stale_coordinates():
    planner=mission.LLMMissionPlanner()
    m=mission.Mission("test",[mission.Waypoint("office",1,metric_xy=(1,2)),mission.Waypoint("officex",2,metric_xy=(3,4))])
    with pytest.raises(ValueError,match="Unknown mission zone"):
        planner.resolve_to_metric(m,{"office":(1,2)})
    assert all(w.metric_xy is None for w in m.waypoints)

def test_c19_exact_grid_coordinates():
    planner=mission.LLMMissionPlanner()
    m=planner._keyword_fallback("go to office")
    assert planner.resolve_to_metric(m,{"office":(1,2)}).waypoints[0].metric_xy==(1,2)
    assert type(m.waypoints[0].metric_xy[0]) is int

def test_c19_unknown_substring_not_destination():
    assert not mission.LLMMissionPlanner()._keyword_fallback("officeholder").waypoints

def test_c19_nonfinite_coordinates_rejected():
    planner=mission.LLMMissionPlanner()
    m=planner._keyword_fallback("go to office")
    with pytest.raises(ValueError,match="Invalid coordinate"):
        planner.resolve_to_metric(m,{"office":(float("nan"),2)})
