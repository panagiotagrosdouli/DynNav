"""Regression fixtures for readiness and map validation, not live mission evidence."""
from pathlib import Path
from types import SimpleNamespace as NS
import sys
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from occupancy_export import validate_grid, save


def grid():
    return NS(header=NS(frame_id="map"),data=[0,-1,100,0],
              info=NS(width=2,height=2,resolution=.1,
                      origin=NS(position=NS(x=0.,y=0.,z=0.),
                                orientation=NS(x=0.,y=0.,z=0.,w=1.))))


@pytest.mark.parametrize("kind",["wrong_frame","nonfinite_origin","nonplanar","bad_quaternion","bad_cell","bad_resolution"])
def test_invalid_map(kind):
    g=grid()
    if kind=="wrong_frame": g.header.frame_id="odom"
    elif kind=="nonfinite_origin": g.info.origin.position.x=float("nan")
    elif kind=="nonplanar": g.info.origin.orientation.x=.1
    elif kind=="bad_quaternion": g.info.origin.orientation.w=0.
    elif kind=="bad_cell": g.data[0]=101
    else: g.info.resolution=0.
    with pytest.raises(ValueError):
        validate_grid(g)


def test_valid_map_export(tmp_path):
    g=grid()
    assert validate_grid(g)==0.
    save(g,tmp_path)
    assert (tmp_path/"map.pgm").is_file()
    assert (tmp_path/"occupancy.json").is_file()


def test_clock_stall_and_rollback(monkeypatch):
    pytest.importorskip("rclpy")
    import probe_live_slam as mod
    now=[10.]
    monkeypatch.setattr(mod.time,"monotonic",lambda:now[0])
    node=NS(first_clock=None,last_clock=None,clock_progress_time=None,
            scan_time=10.,odom_time=10.,map_info={},accepted_grid=grid(),
            pending={},pending_times={},states={},state_times={},lifecycle_clients={},
            tf=NS(can_transform=lambda *args:True),base_frame="base_link",
            action=NS(server_is_ready=lambda:True))
    def clock(sec):
        mod.Probe.on_clock(node,NS(clock=NS(sec=sec,nanosec=0)))
    clock(1)
    assert node.accepted_grid is not None
    clock(2)
    assert mod.Probe.snapshot(node)["checks"]["clock_advanced"]
    now[0]=16.
    clock(2)
    assert not mod.Probe.snapshot(node)["checks"]["clock_advanced"]
    clock(1)
    assert node.accepted_grid is None and node.scan_time is None and node.odom_time is None


def test_invalid_latest_map_invalidates_prior_map():
    pytest.importorskip("rclpy")
    from probe_live_slam import Probe
    node=NS(map_info=None,accepted_grid=None)
    Probe.on_map(node,grid())
    assert node.accepted_grid is not None
    invalid=grid()
    invalid.data[0]=101
    Probe.on_map(node,invalid)
    assert node.accepted_grid is None and node.map_info is None


def test_lifecycle_not_ready_if_service_disappears(monkeypatch):
    pytest.importorskip("rclpy")
    import probe_live_slam as mod
    monkeypatch.setattr(mod.time,"monotonic",lambda:10.)
    node=NS(first_clock=1,last_clock=2,clock_progress_time=10.,scan_time=10.,
            odom_time=10.,map_info={},base_frame="base_footprint",
            pending={},pending_times={},states={"controller_server":"active"},
            state_times={"controller_server":10.},
            lifecycle_clients={"controller_server":NS(service_is_ready=lambda:False)},
            tf=NS(can_transform=lambda *args:True),action=NS(server_is_ready=lambda:True))
    assert not mod.Probe.snapshot(node)["checks"]["nav2_lifecycle_active"]
    assert not node.states
