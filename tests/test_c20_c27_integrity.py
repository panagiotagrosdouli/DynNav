"""Synthetic regression fixtures; separate from authentic replays."""
import importlib.util
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from dynnav.planners.grid_map import GridMap
from dynnav.recoverability_belief import TopologyHazardBelief,exact_safe_return_probability

ROOT=Path(__file__).resolve().parents[1]
def load(name,relative):
    spec=importlib.util.spec_from_file_location(name,ROOT/relative)
    m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m
    spec.loader.exec_module(m)
    return m

dingo=load("c20_c22_integrity","scripts/authentic_late/dingo_policy.py")
rgbd=load("c23_c24_integrity","scripts/authentic_late/rgbd_mapping.py")
navbot=load("c25_integrity","scripts/authentic_late/navbot_recorded.py")
swarm=load("c26_integrity","contributions/26_swarm_consensus/swarm_consensus.py")

def test_dingo_windows_exclude_source_gaps():
    seq=np.ones((40,6))
    idx=np.arange(40)
    idx[20:]+=3
    x,y,prev,d=dingo.history_windows(seq,idx,0,40,8)
    assert x.shape==(24,24)
    assert y.shape==(24,2)

@pytest.mark.parametrize("times",[[],[1,0],[1,1],[0,np.nan]])
def test_invalid_rgbd_time_axis(times):
    with pytest.raises(ValueError):
        rgbd.match(.5,times)

def test_rgbd_nearest_timestamp():
    assert rgbd.match(.9,[0.,1.,2.])==1

def test_navbot_excluded_rows_are_accounted_for(tmp_path):
    p=tmp_path/"flows.csv"
    rows=[{**dict.fromkeys(navbot.FEATURES,i+1),"Label":"Normal"} for i in range(120)]
    rows.append({**dict.fromkeys(navbot.FEATURES,1000),"Label":"scenario"})
    rows.append({**dict.fromkeys(navbot.FEATURES,-1),"Label":"scenario"})
    pd.DataFrame(rows).to_csv(p,index=False)
    report=navbot.evaluate(p)
    assert report["excluded_invalid_feature_rows"]==1
    assert report["excluded_rows_by_scenario"]=={"scenario":1}

def test_astar_cost_is_not_accumulated_heuristic():
    grid=np.zeros((4,4))
    path,cost=swarm.SwarmRobot(0)._local_astar(grid,(0,0),(3,3))
    assert len(path)==7 and cost==6

def test_blocked_start_rejected():
    grid=np.zeros((3,3));grid[0,0]=1
    path,cost=swarm.SwarmRobot(0)._local_astar(grid,(0,0),(2,2))
    assert path==[] and np.isinf(cost)

def proposal(i):
    return swarm.NavProposal(i,[(0,0),(0,1)],1.,1.)

def test_no_executable_path_without_quorum():
    r=swarm.BFTConsensus(5).reach_consensus([proposal(i) for i in range(3)])
    assert r.method=="insufficient_quorum" and not r.agreed_path

def test_duplicate_identity_rejected():
    with pytest.raises(ValueError,match="duplicate"):
        swarm.BFTConsensus(5).reach_consensus([proposal(0)]*4)

def test_coordinator_rejects_invalid_selected_path(monkeypatch):
    coordinator=swarm.SwarmCoordinator(5,0)
    monkeypatch.setattr(coordinator.consensus,"reach_consensus",lambda _:swarm.ConsensusResult([(0,0),(2,2)],1.,5,0,2,"test"))
    r=coordinator.plan(np.zeros((3,3)),(0,0),(2,2))
    assert r.method=="invalid_selected_path" and not r.agreed_path

@pytest.mark.parametrize("probability",[True,float("nan"),float("inf"),"0.5"])
def test_hazard_probability_rejects_invalid_values(probability):
    grid=GridMap.from_obstacles(3,1)
    with pytest.raises(ValueError):
        exact_safe_return_probability(grid,(2,0),{(0,0)},TopologyHazardBelief({(1,0):probability}))

def test_hazard_oracle_retains_known_answer():
    grid=GridMap.from_obstacles(3,1)
    assert exact_safe_return_probability(grid,(2,0),{(0,0)},TopologyHazardBelief({(1,0):.25}))==pytest.approx(.75)
