"""Regression fixtures for readiness and map validation, not live mission evidence."""

import sys
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from clock_epoch import ClockResetError, require_epoch, wait_until
from occupancy_export import save, validate_grid


def grid():
    return NS(
        header=NS(frame_id="map"),
        data=[0, -1, 100, 0],
        info=NS(
            width=2,
            height=2,
            resolution=0.1,
            origin=NS(position=NS(x=0.0, y=0.0, z=0.0), orientation=NS(x=0.0, y=0.0, z=0.0, w=1.0)),
        ),
    )


@pytest.mark.parametrize(
    "kind", ["wrong_frame", "nonfinite_origin", "nonplanar", "bad_quaternion", "bad_cell", "bad_resolution"]
)
def test_invalid_map(kind):
    g = grid()
    if kind == "wrong_frame":
        g.header.frame_id = "odom"
    elif kind == "nonfinite_origin":
        g.info.origin.position.x = float("nan")
    elif kind == "nonplanar":
        g.info.origin.orientation.x = 0.1
    elif kind == "bad_quaternion":
        g.info.origin.orientation.w = 0.0
    elif kind == "bad_cell":
        g.data[0] = 101
    else:
        g.info.resolution = 0.0
    with pytest.raises(ValueError):
        validate_grid(g)


def test_valid_map_export(tmp_path):
    g = grid()
    assert validate_grid(g) == 0.0
    save(g, tmp_path)
    assert (tmp_path / "map.pgm").is_file()
    assert (tmp_path / "occupancy.json").is_file()


def test_clock_stall_and_rollback(monkeypatch):
    pytest.importorskip("rclpy")
    import probe_live_slam as mod

    now = [10.0]
    monkeypatch.setattr(mod.time, "monotonic", lambda: now[0])
    node = NS(
        first_clock=None,
        last_clock=None,
        clock_progress_time=None,
        clock_epoch=0,
        scan_time=10.0,
        odom_time=10.0,
        map_info={},
        accepted_grid=grid(),
        pending={},
        pending_times={},
        states={},
        state_times={},
        lifecycle_clients={},
        tf=NS(can_transform=lambda *args: True),
        base_frame="base_link",
        action=NS(server_is_ready=lambda: True),
    )

    def clock(sec):
        mod.Probe.on_clock(node, NS(clock=NS(sec=sec, nanosec=0)))

    clock(1)
    assert node.accepted_grid is not None
    clock(2)
    assert mod.Probe.snapshot(node)["checks"]["clock_advanced"]
    now[0] = 16.0
    clock(2)
    assert not mod.Probe.snapshot(node)["checks"]["clock_advanced"]
    clock(1)
    assert node.accepted_grid is None and node.scan_time is None and node.odom_time is None
    assert node.clock_epoch == 1
    assert mod.Probe.snapshot(node)["clock_epoch"] == 1
    clock(1)
    assert node.clock_epoch == 1
    clock(2)
    clock(0)
    assert node.clock_epoch == 2


def test_invalid_latest_map_invalidates_prior_map():
    pytest.importorskip("rclpy")
    from probe_live_slam import Probe

    node = NS(map_info=None, accepted_grid=None)
    Probe.on_map(node, grid())
    assert node.accepted_grid is not None
    invalid = grid()
    invalid.data[0] = 101
    Probe.on_map(node, invalid)
    assert node.accepted_grid is None and node.map_info is None


def test_lifecycle_not_ready_if_service_disappears(monkeypatch):
    pytest.importorskip("rclpy")
    import probe_live_slam as mod

    monkeypatch.setattr(mod.time, "monotonic", lambda: 10.0)
    node = NS(
        first_clock=1,
        last_clock=2,
        clock_progress_time=10.0,
        scan_time=10.0,
        clock_epoch=0,
        odom_time=10.0,
        map_info={},
        base_frame="base_footprint",
        pending={},
        pending_times={},
        states={"controller_server": "active"},
        state_times={"controller_server": 10.0},
        lifecycle_clients={"controller_server": NS(service_is_ready=lambda: False)},
        tf=NS(can_transform=lambda *args: True),
        action=NS(server_is_ready=lambda: True),
    )
    assert not mod.Probe.snapshot(node)["checks"]["nav2_lifecycle_active"]
    assert not node.states


class FakeExecutor:
    def __init__(self):
        self.now = 0
        self.epoch = 0
        self.spins = 0
        self.running = True
        self.reset_at = None

    def spin(self):
        self.spins += 1
        self.now += 1
        if self.spins == self.reset_at:
            self.epoch += 1

    def wait(self, predicate, expected=0, seconds=3):
        return wait_until(
            predicate,
            seconds,
            spin=self.spin,
            running=lambda: self.running,
            monotonic=lambda: self.now,
            epoch=lambda: self.epoch,
            expected=expected,
        )


def test_unchanged_epoch_can_complete():
    executor = FakeExecutor()
    assert executor.wait(lambda: executor.spins == 2)
    assert executor.spins == 2


def test_reset_before_wait_is_rejected_without_spinning():
    executor = FakeExecutor()
    executor.epoch = 1
    with pytest.raises(ClockResetError):
        executor.wait(lambda: True)
    assert executor.spins == 0


def test_reset_and_success_in_same_dispatch_cannot_pass():
    executor = FakeExecutor()
    executor.reset_at = 1
    with pytest.raises(ClockResetError):
        executor.wait(lambda: True)


def test_reset_while_waiting_for_result():
    executor = FakeExecutor()
    executor.reset_at = 2
    with pytest.raises(ClockResetError):
        executor.wait(lambda: executor.spins == 3)


def test_cleanup_can_still_wait_after_reset():
    executor = FakeExecutor()
    executor.reset_at = 1
    assert executor.wait(lambda: executor.spins == 2, expected=None)
    assert executor.epoch == 1


def test_stalled_clock_still_times_out_in_wall_time():
    executor = FakeExecutor()
    assert not executor.wait(lambda: False)
    assert executor.spins == 3


def test_shutdown_does_not_dispatch_callbacks():
    executor = FakeExecutor()
    executor.running = False
    assert not executor.wait(lambda: True)
    assert executor.spins == 0


def test_reset_during_predicate_is_rejected():
    executor = FakeExecutor()

    def predicate():
        executor.epoch += 1
        return True

    with pytest.raises(ClockResetError):
        executor.wait(predicate)


def test_unrestricted_startup_and_explicit_new_epoch():
    require_epoch(None, 3)
    require_epoch(3, 3)
    with pytest.raises(ClockResetError):
        require_epoch(2, 3)
