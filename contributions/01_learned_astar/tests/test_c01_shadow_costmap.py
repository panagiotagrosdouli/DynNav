"""Pure tests for external costmap evidence; no ROS hardware."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "experiments" / "c01_shadow_probe.py"
SPEC = importlib.util.spec_from_file_location("shadow", SCRIPT)
MOD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MOD)


def msg(data=(0, 0, 254, 0, 0, 0), stamp=1, origin_x=0.):
    return NS(header=NS(frame_id="map", stamp=NS(sec=stamp,nanosec=0)),
              metadata=NS(layer="master",size_x=3,size_y=2,resolution=1.,
                          origin=NS(position=NS(x=origin_x,y=0.,z=0.),
                                    orientation=NS(x=0.,y=0.,z=0.,w=1.))),
              data=data)


def test_digest_includes_raw_cells_and_geometry_but_not_time():
    a=MOD.snapshot_record(msg(),"map")
    assert a["sha256"]==MOD.snapshot_record(msg(stamp=2),"map")["sha256"]
    assert a["sha256"]!=MOD.snapshot_record(msg(origin_x=1.),"map")["sha256"]
    assert a["sha256"]!=MOD.snapshot_record(msg(data=(0,0,255,0,0,0)),"map")["sha256"]


def test_reject_malformed_or_wrong_frame():
    with pytest.raises(ValueError):
        MOD.snapshot_record(msg(data=(0,)),"map")
    with pytest.raises(ValueError):
        MOD.snapshot_record(msg(),"odom")


def test_bfs_optimal_and_invalid_paths():
    a=MOD.snapshot_record(msg(),"map")
    start=(.5,.5,0.)
    goal=(2.5,1.5,0.)
    path=[(.5,.5),(1.5,.5),(1.5,1.5),(2.5,1.5)]
    result=MOD.check_path(a,path,start,goal)
    assert result==dict(bfs_cost=3,observed_path_cost=3,matches_observed_grid=True)
    assert not MOD.check_path(a,[(.5,.5),(2.5,1.5)],start,goal)["matches_observed_grid"]
    assert not MOD.check_path(a,[(.5,.5),(1.5,.5),(2.5,.5),(2.5,1.5)],start,goal)["matches_observed_grid"]
    assert not MOD.check_path(a,[(.6,.5),*path[1:]],start,goal)["matches_observed_grid"]
