import hashlib
import json
import math

import numpy as np
import pytest

from dynnav.recorded_dingo_adapter import DINGO_SHA256, DINGO_SOURCE
from scripts.real_robot.plan_native_slam_map import evaluate
from ros2_ws.src.dynnav_nav2.dynnav_nav2.occupancy_grid_conversion import OccupancyGridSpec
from ros2_ws.src.dynnav_nav2.dynnav_nav2.path_conversion import grid_cell_to_world


def fixture_map(tmp_path):
    grid = np.array([[0,0,-1],[0,0,100],[0,0,0]],dtype=np.int16)
    origin = [2.,3.,0.]
    quat = [0.,0.,math.sqrt(.5),math.sqrt(.5)]
    digest = hashlib.sha256(grid.astype("<i2").tobytes()).hexdigest()
    report = dict(passed=True,source=DINGO_SOURCE,source_sha256=DINGO_SHA256,actuation_commanded=False,
                  map_updates=[dict(grid_sha256=digest,shape=list(grid.shape),resolution_m=.5,
                                    origin_xyz_m=origin,origin_quaternion_xyzw=quat)])
    (tmp_path/"report.json").write_text(json.dumps(report))
    np.savez(tmp_path/"slam_map.npz",occupancy=grid,resolution_m=.5,origin_xyz_m=origin,origin_quaternion_xyzw=quat)
    return grid,report


def test_synthetic_fixture_planning_contract(tmp_path):
    grid,_ = fixture_map(tmp_path)
    result = evaluate(tmp_path/"report.json",tmp_path/"slam_map.npz")
    assert result["passed"] and result["physical_dynnav_trials"] == 0
    assert all(grid[y,x] == 0 for x,y in result["path_cells"])
    assert result["path_length_m"] == (len(result["path_cells"])-1)*.5
    assert result["path_world_xy_m"][0] == pytest.approx((1.75,3.25))


def test_rejects_modified_map_receipt(tmp_path):
    _,report = fixture_map(tmp_path)
    report["map_updates"][0]["grid_sha256"] = "0"*64
    (tmp_path/"report.json").write_text(json.dumps(report))
    with pytest.raises(ValueError,match="digest"):
        evaluate(tmp_path/"report.json",tmp_path/"slam_map.npz")


@pytest.mark.parametrize("value", [-2,101,0.5])
def test_bad_ros_occupancy_value(value):
    with pytest.raises(ValueError):
        OccupancyGridSpec(1,1,(value,)).validate()


def test_rotated_cell_center():
    assert grid_cell_to_world((0,0),.5,origin_xy=(2,3),yaw=math.pi/2) == pytest.approx((1.75,3.25))


def test_second_session_receipt_and_source_mismatch(tmp_path):
    from scripts.real_robot.native_slam_sources import source_spec

    _,report=fixture_map(tmp_path)
    source=source_spec("lt_changes_0")
    report.update(sequence=source["sequence"],source=source["source"],source_sha256=source["sha256"])
    receipt=tmp_path/"report.json"
    receipt.write_text(json.dumps(report))
    result=evaluate(receipt,tmp_path/"slam_map.npz")
    assert result["sequence"]=="lt_changes_0"
    assert result["source_sha256"]==source["sha256"]
    report["source_sha256"]=DINGO_SHA256
    receipt.write_text(json.dumps(report))
    with pytest.raises(ValueError,match="provenance"):
        evaluate(receipt,tmp_path/"slam_map.npz")
