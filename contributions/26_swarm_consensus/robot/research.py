"""C26: four independent ROS processes exchanging passive pose estimates."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts/dedicated_robot"))
from consensus_topics import AGENT_COUNT, consensus_topic

N = AGENT_COUNT
ROUNDS = 20
MODELS = ["c26","c26_peer1","c26_peer2","c26_peer3"]
TOL = 1e-4


def neighbors(i):
    if i not in range(N):
        raise ValueError("invalid agent")
    return ((i-1)%N,(i+1)%N)


def update(own, left, right):
    a = np.asarray([own,left,right],dtype=float)
    if a.shape != (3,2) or not np.isfinite(a).all():
        raise ValueError("invalid neighbor state")
    return a.mean(axis=0)


def verify_bundle(bundle):
    m=json.loads((bundle/"manifest.json").read_text())
    raw=(bundle/"bridge.yaml").read_bytes()
    b=json.loads(raw)
    if (m.get("id")!="C26" or m.get("world_variant")!="commissioning"
            or m.get("swarm_consensus") is not True or m.get("swarm_models")!=MODELS
            or m.get("physical_robot_trials")!=0
            or hashlib.sha256(raw).hexdigest()!=m["bundle_sha256"]["bridge.yaml"]
            or any(x["direction"]=="ROS_TO_GZ" for x in b)):
        raise ValueError("verified passive C26 bundle required")
    for i,name in enumerate(MODELS):
        matches=[x for x in b if x["ros_topic_name"]==consensus_topic("pose", i)]
        if len(matches)!=1 or matches[0]["gz_topic_name"]!=f"/model/{name}/ground_truth" or matches[0]["direction"]!="GZ_TO_ROS":
            raise ValueError("invalid independent pose bridge")


def audit(reports):
    if len(reports)!=N or [r["agent"] for r in reports]!=list(range(N)) or any(not r["passed"] for r in reports):
        raise ValueError("missing independent agent reports")
    if len({r["pid"] for r in reports})!=N:
        raise ValueError("agents must have separate processes")
    starts=np.array([r["initial_pose"]["xy"] for r in reports],float)
    states=np.array([r["states"] for r in reports],float)
    stamps=[r["initial_pose"]["stamp_ns"] for r in reports]
    end_stamps=[r["final_pose"]["stamp_ns"] for r in reports]
    ends=np.array([r["final_pose"]["xy"] for r in reports],float)
    if (states.shape!=(N,ROUNDS+1,2) or starts.shape!=(N,2) or ends.shape!=(N,2)
            or not np.isfinite(states).all() or not np.isfinite(starts).all() or not np.isfinite(ends).all()
            or min(stamps)<=0 or any(b<=a for a,b in zip(stamps,end_stamps))
            or not np.allclose(states[:,0],starts,atol=1e-12,rtol=0)):
        raise ValueError("invalid state or pose trace")
    received=0
    for i,r in enumerate(reports):
        if r["model"]!=MODELS[i] or len(r["received"])!=2*ROUNDS:
            raise ValueError("invalid agent identity or receive trace")
        cache={}
        for msg in r["received"]:
            key=(msg["round"],msg["from"])
            if key in cache or msg["from"] not in neighbors(i) or not 0<=msg["round"]<ROUNDS:
                raise ValueError("unexpected neighbor message")
            if not np.allclose(msg["estimate"],states[msg["from"],msg["round"]],atol=1e-12,rtol=0):
                raise ValueError("sender/receiver state mismatch")
            cache[key]=msg["estimate"]
            received+=1
        for k in range(ROUNDS):
            a,b=neighbors(i)
            expected=update(states[i,k],cache[k,a],cache[k,b])
            if not np.allclose(states[i,k+1],expected,atol=1e-12,rtol=0):
                raise ValueError("consensus recurrence mismatch")
    centroid=starts.mean(axis=0)
    errors=np.linalg.norm(states-centroid[None,None,:],axis=2).max(axis=0)
    mean_error=np.linalg.norm(states.mean(axis=0)-centroid,axis=1).max()
    stationary=np.linalg.norm(ends-starts,axis=1)
    min_separation=min(math.dist(starts[i],starts[j]) for i in range(N) for j in range(i))
    checks=dict(distinct_models=min_separation>.75,initial_pose_skew_bounded=max(stamps)-min(stamps)<=2_000_000_000,
                stationary_observed=bool(np.all(stationary<.05)),mean_preserved=mean_error<1e-10,
                nontrivial_initial_error=errors[0]>.25,converged=errors[-1]<TOL,
                all_neighbor_messages_audited=received==N*ROUNDS*2)
    return dict(passed=bool(all(checks.values())),checks={k:bool(v) for k,v in checks.items()},
                agents=N,rounds=ROUNDS,topology="fixed bidirectional ring",received_messages_used=received,
                centroid_m=centroid.tolist(),max_centroid_error_m=errors.tolist(),
                max_mean_drift_m=float(mean_error),initial_pose_skew_ns=max(stamps)-min(stamps),
                individual_displacement_m=stationary.tolist(),min_initial_separation_m=min_separation,
                initial_poses_m=starts.tolist(),final_estimates_m=states[:,-1].tolist())


def agent(index,out):
    import rclpy
    from rclpy.node import Node
    from rclpy.qos import QoSProfile, ReliabilityPolicy, qos_profile_sensor_data
    from nav_msgs.msg import Odometry
    from std_msgs.msg import Float64MultiArray
    peers=neighbors(index)
    rclpy.init()
    node=Node(f"c26_consensus_agent_{index}")
    qos=QoSProfile(depth=64,reliability=ReliabilityPolicy.RELIABLE)
    pub=node.create_publisher(Float64MultiArray,consensus_topic("state", index),qos)
    pose=None
    cache={}
    states=[]
    used=[]
    initial=None
    failure=None

    def on_pose(msg):
        nonlocal pose
        t=msg.header.stamp.sec*10**9+msg.header.stamp.nanosec
        p=msg.pose.pose.position
        if (msg.header.frame_id=="world" and msg.child_frame_id==MODELS[index]+"/truth"
                and t>0 and (pose is None or t>pose["stamp_ns"]) and np.isfinite([p.x,p.y]).all()):
            pose=dict(stamp_ns=t,xy=[float(p.x),float(p.y)])

    def on_state(msg,peer):
        values=list(msg.data)
        if len(values)!=3 or not np.isfinite(values).all():
            return
        k=values[0]
        if k!=int(k) or not 0<=k<=ROUNDS:
            return
        cache.setdefault((int(k),peer),values[1:])

    subs=[node.create_subscription(Odometry,consensus_topic("pose", index),on_pose,qos_profile_sensor_data)]
    subs.extend(node.create_subscription(Float64MultiArray,consensus_topic("state", peer),
                lambda msg,p=peer:on_state(msg,p),qos) for peer in peers)

    def send(k):
        msg=Float64MultiArray()
        msg.data=[float(k),*map(float,states[k])]
        pub.publish(msg)

    try:
        until=time.monotonic()+35
        while rclpy.ok() and time.monotonic()<until:
            if pose is not None and pub.get_subscription_count()==2 and all(node.count_publishers(consensus_topic("state", p))==1 for p in peers):
                break
            rclpy.spin_once(node,timeout_sec=.05)
        else:
            raise RuntimeError("DDS discovery or own pose timeout")
        initial=pose.copy()
        states.append(initial["xy"])
        # Replay every completed local round while waiting. A slow neighbor
        # can retrieve a previous round without reading any shared memory.
        for k in range(ROUNDS):
            until=time.monotonic()+5
            next_send=0.
            while rclpy.ok() and time.monotonic()<until:
                if time.monotonic()>=next_send:
                    for q in range(k+1):
                        send(q)
                    next_send=time.monotonic()+.2
                if all((k,p) in cache for p in peers):
                    for p in peers:
                        used.append(dict(round=k,**{"from":p},estimate=cache[k,p]))
                    states.append(update(states[k],*[cache[k,p] for p in peers]).tolist())
                    break
                rclpy.spin_once(node,timeout_sec=.03)
            else:
                raise RuntimeError(f"neighbor receive timeout at round {k}")
        # Keep history available after local completion; the supervisor never
        # supplies initial values, messages or intermediate estimates.
        until=time.monotonic()+3
        while rclpy.ok() and time.monotonic()<until:
            for k in range(ROUNDS+1):
                send(k)
            end=time.monotonic()+.2
            while rclpy.ok() and time.monotonic()<end:
                rclpy.spin_once(node,timeout_sec=.03)
    except (Exception,KeyboardInterrupt) as exc:
        failure=f"{type(exc).__name__}: {exc}"
    finally:
        report=dict(agent=index,model=MODELS[index],pid=os.getpid(),initial_pose=initial,
                    final_pose=pose,states=states,received=used,passed=failure is None,failure=failure)
        (out/f"agent_{index}.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        node.destroy_node()
        rclpy.try_shutdown()
    return int(failure is not None)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--clearance",type=float,required=True)
    p.add_argument("--bundle",type=Path,required=True)
    p.add_argument("--agent",type=int,choices=range(N))
    a=p.parse_args()
    if os.environ.get("ROS_DOMAIN_ID")!="76" or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")!="LOCALHOST" or os.environ.get("ROS_DISTRO")!="jazzy":
        p.error("isolated Gazebo only")
    if not math.isfinite(a.clearance) or a.clearance<=0:
        p.error("invalid clearance")
    verify_bundle(a.bundle)
    a.out.mkdir(parents=True,exist_ok=True)
    if a.agent is not None:
        return agent(a.agent,a.out)
    children=[]
    logs=[]
    result=dict(id="C26",passed=False,actuation_commanded=False,physical_robot_trials=0,
                ground_truth_used_for_navigation=False,byzantine_tolerance_tested=False,
                scope="Four passive Gazebo models and independent local ROS 2 processes; actual DDS messages for fixed-ring centroid consensus only. No coordinated motion, authenticated/lossy transport, physical swarm, or BFT claim.")
    try:
        for i in range(N):
            log=(a.out/f"agent_{i}.log").open("w")
            logs.append(log)
            children.append(subprocess.Popen([sys.executable,__file__,"--agent",str(i),"--out",str(a.out),
                             "--bundle",str(a.bundle),"--clearance",str(a.clearance)],
                             stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL))
        until=time.monotonic()+150
        while any(proc.poll() is None for proc in children) and time.monotonic()<until:
            time.sleep(.1)
        if any(proc.poll()!=0 for proc in children):
            raise RuntimeError("agent failed or timed out; inspect individual logs and reports")
        reports=[json.loads((a.out/f"agent_{i}.json").read_text()) for i in range(N)]
        result.update(audit(reports))
    except (Exception,KeyboardInterrupt) as exc:
        result.update(passed=False,failure=f"{type(exc).__name__}: {exc}")
    finally:
        for proc in children:
            if proc.poll() is None:
                proc.terminate()
        for proc in children:
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        for log in logs:
            log.close()
        (a.out/"research.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
        print(json.dumps(result,allow_nan=False),flush=True)
    return int(not result["passed"])


if __name__=="__main__":
    raise SystemExit(main())
