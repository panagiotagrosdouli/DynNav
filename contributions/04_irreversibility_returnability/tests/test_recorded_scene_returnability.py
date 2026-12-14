"""Regression fixture only, not a scientific data source."""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("rosbags")
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
from eval_recorded_scene_returnability import compare_topology, nearest
from dynnav.mapping.occupancy_grid import OccupancyBeliefGrid, OccupancyGridMetadata


def test_nearest_rejects_excessive_gap():
    assert nearest([0,2,4],3,.5) is None
    assert nearest([0,2,4],3,1) == 1


def test_unknown_is_not_a_measured_blockage():
    meta=OccupancyGridMetadata(5,1,.2)
    a,b=OccupancyBeliefGrid(meta),OccupancyBeliefGrid(meta)
    for x in range(5):
        a._add_evidence((x,0),-3.,1.)
    for x in (0,1,3,4):
        b._add_evidence((x,0),-3.,2.)
    r=compare_topology(a,b,[(0,0)])
    assert r["prior_free_later_occupied_cells"]==0
    assert r["prior_free_later_unknown_or_ambiguous_cells"]==1
    g=r["anchors"][0]["graphs"]
    assert g["observed_block_only"]["reachable_cells"]==5
    assert g["common_free_only"]["reachable_cells"]==2
    b._add_evidence((2,0),3.,3.)
    r=compare_topology(a,b,[(0,0)])
    assert r["prior_free_later_occupied_cells"]==1
    assert r["anchors"][0]["graphs"]["observed_block_only"]["reachable_cells"]==2
