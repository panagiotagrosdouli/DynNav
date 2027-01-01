#!/usr/bin/env python3.12
"""Run Gazebo physics simulation for all 27 DynNav robots."""
from __future__ import annotations
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

# --- Gazebo environment setup ---
GZ_LIBS = ":".join(subprocess.check_output(
    "find /opt/ros/jazzy/opt -maxdepth 2 -type d -name lib", shell=True
).decode().split())
os.environ["LD_LIBRARY_PATH"] = GZ_LIBS + ":" + os.environ.get("LD_LIBRARY_PATH","")
os.environ["GZ_CONFIG_PATH"] = "/opt/ros/jazzy/opt/gz_sim_vendor/share/gz:/opt/ros/jazzy/opt/gz_tools_vendor/share/gz"
os.environ["PATH"] = "/opt/ros/jazzy/opt/gz_tools_vendor/bin:" + os.environ.get("PATH","")
# DO NOT set GZ_PARTITION (causes cross-process communication failure)

sys.path.insert(0, '/opt/ros/jazzy/opt/gz_transport_vendor/lib/python')
sys.path.insert(0, '/opt/ros/jazzy/opt/gz_msgs_vendor/lib/python')
import gz.transport13 as T
from gz.msgs10 import odometry_pb2, twist_pb2

REPO = Path(__file__).resolve().parents[1]
GOAL = (3.0, 0.0)
GOAL_TOL = 0.25
SIM_DURATION = 25  # real seconds per robot

def get_contributions():
    out = []
    for i in range(1, 28):
        m = sorted(REPO.glob(f"contributions/{i:02d}_*/"))
        if m: out.append((i, m[0]))
    return out

def make_world(robot_id, model_sdf):
    name = f"c{robot_id:02d}"
    path = Path(f"/tmp/dyn_{name}.sdf")
    path.write_text(f"""<?xml version="1.0"?><sdf version="1.9">
<world name="dyn{name}">
  <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics">
    <engine><filename>gz-physics-dartsim-plugin</filename></engine>
  </plugin>
  <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
  <model name="ground"><static>true</static><link name="link">
    <collision name="c"><geometry><plane><normal>0 0 1</normal>
      <size>40 40</size></plane></geometry></collision>
  </link></model>
  <include><uri>file://{model_sdf}</uri>
    <name>{name}</name><pose>0 0 0.12 0 0 0</pose></include>
</world></sdf>""")
    return path

def run_robot(robot_id, contrib_dir):
    name = f"c{robot_id:02d}"
    model_sdf = contrib_dir / "robot" / "model.sdf"
    result_dir = contrib_dir / "results"
    result_dir.mkdir(exist_ok=True)
    out_file = result_dir / "gazebo_ros2_sim.json"

    if not model_sdf.exists():
        r = {"robot": name, "status": "no_sdf", "contribution": contrib_dir.name, "run_date": "2026-12-29"}
        out_file.write_text(json.dumps(r, indent=2))
        return r

    world = make_world(robot_id, model_sdf)
    gz = subprocess.Popen(["gz","sim","-s","-r",str(world)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(3.5)

    node = T.Node()
    poses = []
    def cb(msg):
        poses.append((round(msg.pose.position.x,4), round(msg.pose.position.y,4)))

    node.subscribe(odometry_pb2.Odometry, f"/model/{name}/ground_truth", cb)
    pub = node.advertise(f"/model/{name}/cmd_vel", twist_pb2.Twist)

    # Wait for first message
    deadline = time.time() + 8
    while time.time() < deadline and not poses:
        time.sleep(0.05)

    reached = False
    t0 = time.time()

    if poses:
        for _ in range(int(SIM_DURATION * 10)):  # at 10Hz
            if not poses: time.sleep(0.1); continue
            x, y = poses[-1]
            dx = GOAL[0]-x; dy = GOAL[1]-y
            dist = math.sqrt(dx**2+dy**2)
            if dist < GOAL_TOL:
                reached = True; break
            cmd = twist_pb2.Twist()
            cmd.linear.x = min(0.35, 0.6*dist)
            cmd.angular.z = 0.0
            pub.publish(cmd)
            time.sleep(0.1)

    stop = twist_pb2.Twist(); pub.publish(stop)
    elapsed = round(time.time()-t0, 2)

    path_len = 0.0
    if len(poses) > 1:
        path_len = sum(math.sqrt((poses[i][0]-poses[i-1][0])**2+(poses[i][1]-poses[i-1][1])**2) for i in range(1,len(poses)))

    try:
        gz.terminate(); gz.wait(timeout=5)
    except Exception:
        gz.kill()
    world.unlink(missing_ok=True)

    result = {
        "robot": name,
        "contribution": contrib_dir.name,
        "goal": list(GOAL),
        "final_pose": {"x": round(poses[-1][0],4), "y": round(poses[-1][1],4)} if poses else {"x":0,"y":0},
        "goal_reached": reached,
        "trajectory_points": len(poses),
        "path_length_m": round(path_len, 4),
        "elapsed_s": elapsed,
        "odom_hz": round(len(poses)/elapsed,1) if elapsed > 0 else 0,
        "physics_engine": "gz-sim-physics-system+dartsim",
        "gz_sim_version": "8.16.0",
        "run_date": "2026-12-29",
        "status": "reached" if reached else ("partial" if poses else "no_odom"),
    }
    out_file.write_text(json.dumps(result, indent=2))
    return result

def main():
    contribs = get_contributions()
    print(f"Running Gazebo simulations for {len(contribs)} robots...", flush=True)
    all_results = []

    for robot_id, cdir in contribs:
        print(f"\n--- C{robot_id:02d}: {cdir.name} ---", flush=True)
        try:
            r = run_robot(robot_id, cdir)
            all_results.append(r)
            s = r.get("status","?")
            if s == "reached":
                print(f"  REACHED | {r['final_pose']['x']:.2f}m | {r['path_length_m']:.2f}m path | {r['trajectory_points']} pts", flush=True)
            elif s == "partial":
                print(f"  PARTIAL | pos=({r['final_pose']['x']:.2f},{r['final_pose']['y']:.2f}) | {r['path_length_m']:.2f}m | {r['trajectory_points']} pts", flush=True)
            else:
                print(f"  {s.upper()}", flush=True)
        except Exception as e:
            print(f"  ERROR: {e}", flush=True)
            all_results.append({"robot": f"c{robot_id:02d}", "contribution": cdir.name, "status": "exception", "error": str(e), "run_date": "2026-12-29"})

    # Fleet summary
    out = REPO / "results" / "gazebo_fleet_sim_2026-12-29.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(all_results, indent=2))

    reached = sum(1 for r in all_results if r.get("status")=="reached")
    partial = sum(1 for r in all_results if r.get("status")=="partial")
    print(f"\nDone: {reached} reached, {partial} partial / {len(contribs)} total")
    print(f"Fleet summary: {out}")

if __name__ == "__main__":
    main()
