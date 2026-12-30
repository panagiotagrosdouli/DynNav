"""Execute native planner paths in Gazebo using wheel odometry as feedback, world pose only for scoring."""
from __future__ import annotations

import sys
from pathlib import Path

# Folders of the repository modules imported below.
sys.path.extend(str(Path(__file__).resolve().parents[2] / folder) for folder in (
    "scripts/research_fleet",
))

import argparse
import csv
import json
import math
import subprocess
import time

import rclpy
from commission import pose, stamp
from feedback import METHODS, Feedback
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from plan_world import IDS, ROOT, module, registry
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Imu


def wrap(x):
    return math.atan2(math.sin(x), math.cos(x))


def xy_relative(p, initial):
    dx, dy = p[1]-initial[1], p[2]-initial[2]
    c, s = math.cos(initial[3]), math.sin(initial[3])
    return c*dx+s*dy, -s*dx+c*dy


def imu_yaw(msg):
    q = msg.orientation
    return math.atan2(2*(q.w*q.z+q.x*q.y),1-2*(q.y*q.y+q.z*q.z))


def integrate_wheel_imu(prev, curr, yaw_prev, yaw_now, xy):
    # Signed axle travel measured by wheel odometry; orientation measured by IMU.
    dyaw=wrap(curr[3]-prev[3])
    heading=prev[3]+.5*dyaw
    ds=(curr[1]-prev[1])*math.cos(heading)+(curr[2]-prev[2])*math.sin(heading)
    theta=yaw_prev+.5*wrap(yaw_now-yaw_prev)
    return [xy[0]+ds*math.cos(theta),xy[1]+ds*math.sin(theta)]


def error(p, target):
    return math.hypot(p[0]-target[0], p[1]-target[1])


def svg(rid, planned, observed, out):
    paths = [planned, observed]
    extent = max(.5, max(abs(v) for p in paths for q in p for v in q))
    scale = 132/extent
    def coords(rows):
        return " ".join(f"{180+x*scale:.2f},{175-y*scale:.2f}" for x,y in rows)
    out.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="460" height="340" viewBox="0 0 460 340"><rect width="460" height="340" fill="#ffffff"/><text x="20" y="24" font-size="16" font-family="sans-serif" fill="#1e293b">{rid} native planner mission</text><path d="M25 175H335M180 38V310" stroke="#94a3b8"/><polyline points="{coords(planned)}" fill="none" stroke="#f59e0b" stroke-dasharray="5 4" stroke-width="2.5"/><polyline points="{coords(observed)}" fill="none" stroke="#2563eb" stroke-width="2.5"/><circle cx="180" cy="175" r="4" fill="#1f2937"/><text x="340" y="76" font-size="12" font-family="sans-serif" fill="#f59e0b">Native plan</text><text x="340" y="94" font-size="12" font-family="sans-serif" fill="#2563eb">World pose</text><text x="20" y="327" font-size="12" font-family="sans-serif" fill="#475569">Measured Gazebo motion; known synthetic map, not physical robot data.</text></svg>\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--feedback", choices=("wheel", "wheel_imu"), default="wheel_imu")
    args = parser.parse_args()
    plans = json.loads((args.out / "plans.json").read_text())
    feedback=Feedback(module)
    if args.feedback!="wheel_imu" and set(plans).intersection(METHODS):
        raise ValueError("Additional sensor missions require wheel_imu")
    robots = registry(IDS)
    rclpy.init()
    node = rclpy.create_node("dynnav_native_missions")
    data = {r["id"]: {"odometry": [], "ground_truth": [], "index": 1, "waypoint_checks": [], "imu": [], "fused": [0.,0.], "fused_trace": []} for r in robots}
    pubs = {}
    subscriptions = []
    def cb(msg, rid, topic):
        row = pose(msg)
        if all(math.isfinite(v) for v in row):
            data[rid][topic].append(row)
    def on_imu(msg,rid):
        y=imu_yaw(msg)
        if math.isfinite(y):
            data[rid]["imu"].append([stamp(msg),y])
    for r in robots:
        rid = r["id"]
        prefix = "/model/" + r["namespace"]
        pubs[rid] = node.create_publisher(Twist, prefix+"/cmd_vel", 10)
        for t in ("odometry", "ground_truth"):
            subscriptions.append(node.create_subscription(Odometry, prefix+"/"+t, lambda m, i=rid, topic=t: cb(m, i, topic), qos_profile_sensor_data))
        subscriptions.append(node.create_subscription(Imu,prefix+"/imu",lambda m,i=rid:on_imu(m,i),qos_profile_sensor_data))
    def publish(rid, v=0., w=0.):
        msg = Twist()
        msg.linear.x, msg.angular.z = v, w
        pubs[rid].publish(msg)
    def ready():
        return all(len(d["odometry"])>=2 and len(d["ground_truth"])>=2 and len(d["imu"])>=2 and pubs[rid].get_subscription_count() for rid,d in data.items())
    failure = None
    initialized = False
    try:
        until = time.monotonic()+70
        while not ready() and time.monotonic()<until:
            rclpy.spin_once(node, timeout_sec=.05)
        if not ready():
            raise RuntimeError("Missing real ROS odometry/world-pose/bridge")
        for d in data.values():
            for t in ("odometry", "ground_truth", "imu"):
                d[t] = d[t][-1:]
            d["last_odom"]=d["odometry"][0]
            d["last_yaw"]=0.
        initialized = True
        start = min(d["odometry"][0][0] for d in data.values())
        last = -1.
        until = time.monotonic()+250
        while time.monotonic()<until:
            rclpy.spin_once(node, timeout_sec=.02)
            t = min(d["odometry"][-1][0] for d in data.values())-start
            if t > 140:
                raise TimeoutError("Mission exceeded 140 simulation seconds")
            if all(d["index"] >= len(plans[rid]["points_m"]) for rid,d in data.items()):
                break
            if t-last<.075:
                continue
            last=t
            for rid,d in data.items():
                points=plans[rid]["points_m"]
                if d["index"]>=len(points):
                    publish(rid)
                    continue
                # Ground truth never enters the feedback branch.
                if args.feedback=="wheel_imu":
                    curr=d["odometry"][-1]
                    it,iy=min(d["imu"][-12:],key=lambda row:abs(row[0]-curr[0]))
                    if abs(it-curr[0])>.15:
                        publish(rid)
                        continue
                    yaw=wrap(iy-d["imu"][0][1])
                    d["fused"]=integrate_wheel_imu(d["last_odom"],curr,d["last_yaw"],yaw,d["fused"])
                    d["last_odom"],d["last_yaw"]=curr,yaw
                    # Model origin is 4 cm behind axle. Correct the known SDF lever arm.
                    p=[d["fused"][0]-.04*(math.cos(yaw)-1),d["fused"][1]-.04*math.sin(yaw)]
                    d["fused_trace"].append([curr[0],*p,yaw])
                else:
                    p=xy_relative(d["odometry"][-1],d["odometry"][0])
                    yaw=wrap(d["odometry"][-1][3]-d["odometry"][0][3])
                target=points[d["index"]]
                if error(p,target)<.06:
                    # Ground truth is evaluated at waypoint arrival, never used to choose action.
                    actual=xy_relative(d["ground_truth"][-1],d["ground_truth"][0])
                    d["waypoint_checks"].append({"index":d["index"],"world_error_m":error(actual,target)})
                    d["index"]+=1
                    publish(rid)
                    continue
                heading=wrap(math.atan2(target[1]-p[1],target[0]-p[0])-yaw)
                v=0. if abs(heading)>.20 else min(.23,.9*error(p,target))
                w=max(-.6,min(.6,2.0*heading))
                if rid in METHODS:
                    wheel=wrap(curr[3]-d["odometry"][0][3])
                    discrepancy=error(xy_relative(curr,d["odometry"][0]),p)
                    v=feedback.apply(rid,v,w,curr[4],wheel,yaw,discrepancy,plans[rid]["details"])
                if rid=="C02":
                    details=plans[rid]["details"]
                    sigma=details["scale"]*(.01+.05*abs(curr[3] if args.feedback=="wheel_imu" else yaw))
                    v/=1+min(.5,5*sigma)
                    details["speed_updates"]=details.get("speed_updates",0)+1
                    details["max_sigma_rad"]=max(sigma,details.get("max_sigma_rad",0.))
                if not (math.isfinite(v) and math.isfinite(w) and 0<=v<=.23 and abs(w)<=.6):
                    raise RuntimeError("invalid bounded velocity")
                publish(rid,v,w)
        else:
            raise TimeoutError("Mission wall-clock deadline")
    except Exception as exc:
        failure=str(exc)
    finally:
        for _ in range(10):
            for rid in pubs:
                publish(rid)
            rclpy.spin_once(node,timeout_sec=.05)
    rows=[]
    for r in robots:
        rid=r["id"]
        d=data[rid]
        p=plans[rid]
        g=d["ground_truth"]
        trace=[xy_relative(x,g[0]) for x in g] if g else []
        end_error=error(trace[-1],p["points_m"][-1]) if trace else None
        outbound=next((x["world_error_m"] for x in d["waypoint_checks"] if x["index"]==p.get("outbound_index")),None)
        ok=initialized and not failure and d["index"]==len(p["points_m"]) and end_error is not None and end_error<.25 and (rid!="C04" or (outbound is not None and outbound<.25))
        rows.append({"id":rid,"valid":bool(ok),"waypoints_reached":d["index"]-1,"waypoints_required":len(p["points_m"])-1,"world_final_error_m":end_error,"outbound_world_error_m":outbound,"world_pose_samples":len(g),"planner_details":p["details"],"waypoint_checks":d["waypoint_checks"]})
        for topic in ("odometry","ground_truth"):
            with (args.out/f"{rid}_{topic}.csv").open("w",newline="") as f:
                w=csv.writer(f)
                w.writerow(["sim_time_s","x_m","y_m","yaw_rad","speed_m_s"])
                w.writerows(d[topic])
        for topic,header in (("imu",["sim_time_s","yaw_rad"]),("fused_trace",["sim_time_s","x_m","y_m","yaw_rad"])):
            with (args.out/f"{rid}_{topic}.csv").open("w",newline="") as f:
                w=csv.writer(f);w.writerow(header);w.writerows(d[topic])
        svg(rid,p["points_m"],trace,args.out/f"{rid}_mission.svg")
        # Retain bounded, observed trace in the job log for README visualization provenance.
        stride=max(1,len(trace)//45)
        points=trace[::stride]
        if trace and points[-1]!=trace[-1]:
            points.append(trace[-1])
        print("MISSION_TRACE "+json.dumps({"id":rid,"planned":p["points_m"],"observed":points},allow_nan=False),flush=True)
    report={"evidence":"actual native planner outputs executed by ROS2 feedback in Gazebo; independent simulated world-pose scoring; known synthetic maps", "source_revision":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),"feedback":args.feedback,"failure":failure,"robots":rows,"physical_robot_trials":0}
    (args.out/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print("MISSION_RESULT "+json.dumps(report,allow_nan=False),flush=True)
    node.destroy_node()
    rclpy.shutdown()
    if not all(r["valid"] for r in rows):
        raise SystemExit(1)


if __name__=="__main__":
    main()
