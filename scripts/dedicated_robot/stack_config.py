"""Load per-robot ROS stack settings while preserving frozen baseline constraints."""
import hashlib
import json
from pathlib import Path

NAV2 = dict(base_frame="base_footprint",track_unknown_space=True,
            goal_xy_tolerance_m=.10,goal_yaw_tolerance_rad=.25,
            progress_radius_m=.10,progress_timeout_s=20,
            max_velocity=[.20,0.,.60],min_velocity=[-.15,0.,-.60])
SLAM = dict(base_frame="base_footprint",odom_frame="odom",map_frame="map",
            scan_topic="/scan",use_sim_time=True,min_laser_range=.08,max_laser_range=8.)


def read_stack(robot, path):
    raw=Path(path).read_bytes()
    cfg=json.loads(raw)
    expected=dict(NAV2,planner="c01_ergo" if robot["id"]=="C01" else "baseline")
    if (cfg["schema_version"]!=1 or cfg["id"]!=robot["id"] or cfg["robot"]!=robot["name"]
            or cfg["model"]!=robot["namespace"] or cfg["simulation_only"] is not True
            or cfg["source_sdf"]!="model.sdf" or cfg["scenario"]!="scenario.json"
            or cfg["rviz"]!="robot.rviz" or cfg["native_ros_launch"]!="simulation.launch.py"
            or cfg["original_sensors"]!=robot["sensors"]
            or cfg["simulation_added_lidar"]!=("lidar" not in robot["sensors"])
            or cfg["nav2"]!=expected or cfg["slam"]!=SLAM
            or cfg["mission"]["name"]!=robot["mission"]
            or cfg["mission"]["claim_gate"]!=robot["claim_gate"]
            or cfg["mission"]["physical_robot_trials"]!=0):
        raise ValueError(f"{robot['id']} stack identity or frozen parameter mismatch")
    return cfg,hashlib.sha256(raw).hexdigest()


def verify_bundle(robot_id, robot_dir, bundle):
    """Reject mismatched/stale artifacts before bringing up any ROS processes."""
    b=Path(bundle).resolve()
    cfg=json.loads((robot_dir/"stack.json").read_text())
    m=json.loads((b/"manifest.json").read_text())
    def sha(p):
        return hashlib.sha256(p.read_bytes()).hexdigest()
    if (m["id"]!=robot_id or cfg["id"]!=robot_id or m["name"]!=cfg["robot"]
            or m["source_sha256"]!=sha(robot_dir/"model.sdf")
            or m["stack_sha256"]!=sha(robot_dir/"stack.json")
            or m["physical_robot_trials"]!=0):
        raise ValueError("bundle identity or source mismatch; regenerate")
    if m["world_variant"]=="research_scene" and m["scenario_sha256"]!=sha(robot_dir/"scenario.json"):
        raise ValueError("stale research scene; regenerate")
    if m["world_variant"] not in ("commissioning","research_scene"):
        raise ValueError("unknown bundle variant")
    expected={"world.sdf","robot.urdf","bridge.yaml","nav2.yaml"}
    if set(m["bundle_sha256"])!=expected or any(sha(b/f)!=m["bundle_sha256"][f] for f in expected):
        raise ValueError("generated bundle file hash mismatch")
    return b
