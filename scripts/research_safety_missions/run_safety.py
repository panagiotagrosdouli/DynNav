"""Execute original C05 and C18 algorithms with actual rendered LiDAR and ROS2 actuation."""
from __future__ import annotations

import sys
from pathlib import Path

# Folders of the repository modules imported below.
sys.path.extend(str(Path(__file__).resolve().parents[2] / folder) for folder in (
    "scripts/research_fleet",
))

import argparse
import csv
import importlib.util
import json
import math
import subprocess
import time

import numpy as np
import rclpy
from build_safety_world import IDS, ROOT, WALLS, registry
from commission import controller_c05, pose, stamp
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,ROOT/path)
    m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m


def scan_features(msg):
    raw=np.asarray(msg.ranges,dtype=float)
    angles=msg.angle_min+np.arange(len(raw))*msg.angle_increment
    # Forward cone; original proximity_proxy handles invalid ranges explicitly.
    sector=np.abs(angles)<=math.pi/6
    valid=sector&np.isfinite(raw)&(raw>=msg.range_min)&(raw<=msg.range_max)
    points=raw[valid]*np.cos(angles[valid])
    if not len(points):return None,None
    return raw[sector],float(points.min()+.05) # sensor origin x=+0.05 in SDF


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    robots=registry(IDS);a.out.mkdir(parents=True,exist_ok=True)
    prox=load("contributions/05_safe_mode_navigation/code/lidar_proximity.py","native_proximity")
    cb=load("contributions/18_formal_safety_shields/formal_safety_shields.py","native_cbf")
    c05=controller_c05();c18=cb.CBFSafetyFilter(cb.CBFConfig(safety_radius=.55,alpha=1.5))
    rclpy.init();node=rclpy.create_node("dynnav_lidar_safety_missions")
    data={r["id"]:dict(pose=[],scan=None,scan_count=0,commands=[],last_scan=-1.) for r in robots};pubs={};subs=[]
    def on_pose(msg,rid):
        row=pose(msg)
        if all(math.isfinite(x) for x in row):data[rid]["pose"].append(row)
    def on_scan(msg,rid):
        data[rid]["scan"]=msg;data[rid]["scan_count"]+=1
    for r in robots:
        rid=r["id"];ns="/model/"+r["namespace"]
        pubs[rid]=node.create_publisher(Twist,ns+"/cmd_vel",10)
        subs.append(node.create_subscription(Odometry,ns+"/ground_truth",lambda m,i=rid:on_pose(m,i),qos_profile_sensor_data))
        subs.append(node.create_subscription(LaserScan,ns+"/scan",lambda m,i=rid:on_scan(m,i),qos_profile_sensor_data))
    def publish(rid,v=0.):
        msg=Twist();msg.linear.x=float(v);pubs[rid].publish(msg)
    failure=None
    try:
        until=time.monotonic()+70
        while time.monotonic()<until:
            rclpy.spin_once(node,timeout_sec=.05)
            if all(len(d["pose"])>2 and d["scan"] is not None and pubs[rid].get_subscription_count() for rid,d in data.items()):break
        else:raise RuntimeError("Missing simulator scan/pose/bridge")
        start=min(d["pose"][-1][0] for d in data.values())
        for d in data.values():d["pose"]=d["pose"][-1:]
        deadline=time.monotonic()+130
        while time.monotonic()<deadline:
            rclpy.spin_once(node,timeout_sec=.02)
            t=min(d["pose"][-1][0] for d in data.values())-start
            if t>=33.:break
            for rid,d in data.items():
                m=d["scan"]
                if m is None:continue
                ts=stamp(m)
                # Independent pose is not read by either controller. Use monotonic
                # scan timestamps to process exactly one state transition per scan.
                if ts<=d["last_scan"]:continue
                d["last_scan"]=ts
                sector,dist=scan_features(m)
                risk=None;state=None;margin=None;feasible=None
                if rid=="C05":
                    risk,q10=prox.proximity_proxy(sector if sector is not None else [],m.range_min,m.range_max)
                    result=c05.update(risk)
                    v=.25*result.speed_scale;state=result.state.value
                else:
                    if dist is None:
                        v=0.;feasible=False
                    else:
                        # One conservative planar wall proxy from actual frontal
                        # LiDAR. The projected 2D command is aligned with the
                        # unicycle's forward axis in this straight approach only.
                        solution,info=c18.filter_verified(np.array([.25,0.]),np.zeros(2),[np.array([dist,0.])])
                        feasible=info["constraint_feasible"];margin=info["minimum_cbf_margin"]
                        v=float(np.clip(solution[0],0.,.25)) if feasible else 0.
                publish(rid,v)
                d["commands"].append(dict(t=ts-start,scan_stamp=ts,frontal_range_m=dist,risk=risk,state=state,command_m_s=v,cbf_margin=margin,cbf_feasible=feasible))
        else:raise TimeoutError("Wall approach did not complete")
    except Exception as e:failure=str(e)
    finally:
        for _ in range(10):
            for r in robots:publish(r["id"])
            rclpy.spin_once(node,timeout_sec=.05)
    results=[]
    for r in robots:
        rid=r["id"];d=data[rid];g=d["pose"];cmd=d["commands"]
        # The independent scoring reference is the known static wall face.
        # Robot model is approximately rectangular; include yaw in footprint extent.
        if g:
            x0,y0=g[0][1:3]
            clearance=[WALLS[rid]-(q[1]-x0)-(.04+abs(math.cos(q[3]))*r["length_m"]/2+abs(math.sin(q[3]))*r["width_m"]/2) for q in g]
            displacement=g[-1][1]-x0
        else:clearance=[];displacement=0.
        states=sorted(set(x["state"] for x in cmd if x["state"] is not None))
        emergency=next((x for x in cmd if x["state"]=="EMERGENCY_STOP"),None)
        stop_speed=None
        if emergency:
            samples=[q[4] for q in g if emergency["scan_stamp"]+.5<=q[0]<=emergency["scan_stamp"]+1.5]
            if samples:stop_speed=max(samples)
        good=not failure and len(cmd)>=30 and len(g)>=100 and bool(clearance) and min(clearance)>.05 and displacement>.3
        if rid=="C05":
            good=good and set(states)=={"NORMAL","SAFE_MODE","EMERGENCY_STOP"} and stop_speed is not None and stop_speed<.04
        else:
            good=good and all(x["cbf_feasible"] and x["cbf_margin"] is not None and x["cbf_margin"]>=-1e-8 for x in cmd) and any(x["command_m_s"]<.1 for x in cmd) and cmd[-1]["command_m_s"]<.04
        results.append(dict(id=rid,valid=bool(good),scan_messages=d["scan_count"],commands=len(cmd),world_pose_samples=len(g),displacement_m=displacement,minimum_conservative_body_clearance_m=min(clearance) if clearance else None,states=states,emergency_stop_speed_m_s=stop_speed,final_command_m_s=cmd[-1]["command_m_s"] if cmd else None,cbf_corrections=sum(x["cbf_feasible"] is True and x["command_m_s"]<.249 for x in cmd),physical_robot_trials=0))
        (a.out/f"{rid}_commands.json").write_text(json.dumps(cmd,indent=2,allow_nan=False)+"\n")
        with (a.out/f"{rid}_world_pose.csv").open("w",newline="") as f:
            w=csv.writer(f);w.writerow(["sim_time_s","x_m","y_m","yaw_rad","speed_m_s"]);w.writerows(g)
        if g:
            step=max(1,len(g)//50);trace=g[::step]
            print("SAFETY_TRACE "+json.dumps(dict(id=rid,world_pose=trace,commands=cmd[::max(1,len(cmd)//50)]),allow_nan=False),flush=True)
    report=dict(evidence="actual ROS2 LiDAR feedback and original C05/C18 controllers in Gazebo; static straight wall approach, no physical or formal multi-step certification",source_revision=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),failure=failure,robots=results,physical_robot_trials=0)
    (a.out/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print("SAFETY_RESULT "+json.dumps(report,allow_nan=False),flush=True)
    node.destroy_node();rclpy.shutdown()
    if not all(r["valid"] for r in results):raise SystemExit(1)

if __name__=="__main__":main()
