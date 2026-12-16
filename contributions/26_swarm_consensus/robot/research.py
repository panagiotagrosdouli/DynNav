"""C26: read-only four-model Gazebo pose consensus over actual ROS 2 topics."""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
NAMES=("c26","c26_peer1","c26_peer2","c26_peer3")
ROUNDS=12


def consensus_topic(i):
    if type(i) is not int or not 0 <= i < len(NAMES):
        raise ValueError("invalid agent index")
    return f"/c26/consensus/agent_{i}"


def neighbors(i):
    return ((i-1)%len(NAMES),(i+1)%len(NAMES))


def update(value, peer_values):
    a=np.asarray([value,*peer_values],dtype=float)
    if a.shape!=(3,2) or not np.isfinite(a).all():
        raise ValueError("two finite neighbor states required")
    return a.mean(axis=0).tolist()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--clearance",required=True,type=float)
    args=parser.parse_args()
    if os.environ.get("ROS_DOMAIN_ID")!="76" or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")!="LOCALHOST":
        parser.error("isolated simulation only")
    if not math.isfinite(args.clearance) or args.clearance<=0:
        parser.error("invalid clearance")
    import rclpy
    from rclpy.executors import SingleThreadedExecutor
    from rclpy.node import Node
    from rclpy.qos import qos_profile_sensor_data
    from nav_msgs.msg import Odometry
    from std_msgs.msg import Float64MultiArray
    sys.path.insert(0,str(ROOT/"scripts/dedicated_robot"))
    from record_mission import stop_process

    args.out.mkdir(parents=True,exist_ok=True)
    config=args.out/"evaluation_bridge.json"
    config.write_text(json.dumps([dict(ros_topic_name="/c26/evaluation/"+name,
        gz_topic_name="/model/"+name+"/ground_truth",ros_type_name="nav_msgs/msg/Odometry",
        gz_type_name="gz.msgs.Odometry",direction="GZ_TO_ROS") for name in NAMES],indent=2))

    class Agent(Node):
        def __init__(self,i):
            super().__init__("c26_consensus_"+str(i))
            self.i=i
            self.pose=None
            self.value=None
            self.round=0
            self.inbox={}
            self.receipts=[]
            self.pub=self.create_publisher(Float64MultiArray,consensus_topic(i),10)
            self.pose_sub=self.create_subscription(Odometry,"/c26/evaluation/"+NAMES[i],
                                                    self.on_pose,qos_profile_sensor_data)
            self.peer_subs=[self.create_subscription(Float64MultiArray,consensus_topic(j),
                              lambda msg,j=j:self.on_peer(j,msg),10) for j in neighbors(i)]

        def on_pose(self,msg):
            p=msg.pose.pose.position
            t=msg.header.stamp.sec*10**9+msg.header.stamp.nanosec
            if (self.pose is None and msg.header.frame_id=="world"
                    and msg.child_frame_id==NAMES[self.i]+"/truth" and t>0
                    and all(math.isfinite(v) for v in (p.x,p.y))):
                self.pose=dict(stamp_ns=t,xy=[p.x,p.y])

        def on_peer(self,j,msg):
            data=list(msg.data)
            if (len(data)!=3 or not all(math.isfinite(v) for v in data)
                    or data[0]!=int(data[0]) or not 0<=data[0]<ROUNDS):
                return
            key=(int(data[0]),j)
            if key not in self.inbox:
                self.inbox[key]=data[1:]
                self.receipts.append(dict(round=key[0],sender=j,value=data[1:]))

        def send(self):
            msg=Float64MultiArray()
            msg.data=[float(self.round),*self.value]
            self.pub.publish(msg)

        def ready(self):
            return all((self.round,j) in self.inbox for j in neighbors(self.i))

        def advance(self):
            if not self.ready():
                raise RuntimeError("missing neighbor messages")
            self.value=update(self.value,[self.inbox[(self.round,j)] for j in neighbors(self.i)])
            self.round+=1

    report=dict(id="C26",passed=False,physical_robot_trials=0,actuation_commanded=False,
                ground_truth_used_for_navigation=False,byzantine_tolerance_established=False,
                independent_processes=False)
    rclpy.init()
    executor=SingleThreadedExecutor()
    agents=[]
    bridge=None

    def until(predicate,seconds):
        deadline=time.monotonic()+seconds
        while rclpy.ok() and time.monotonic()<deadline:
            if predicate():
                return
            executor.spin_once(timeout_sec=.05)
        if not predicate():
            raise RuntimeError("consensus phase deadline")

    try:
        for i in range(len(NAMES)):
            agent=Agent(i)
            agents.append(agent)
            executor.add_node(agent)
        with (args.out/"evaluation_bridge.log").open("w") as log:
            bridge=subprocess.Popen(["ros2","run","ros_gz_bridge","parameter_bridge",
                "--ros-args","-p",f"config_file:={config.resolve()}"],stdout=log,
                stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,start_new_session=True)
            until(lambda:all(a.pose is not None and a.pub.get_subscription_count()>=2 for a in agents),45)
            initial=np.asarray([a.pose["xy"] for a in agents])
            if min(math.dist(a,b) for i,a in enumerate(initial) for b in initial[i+1:])<.5:
                raise RuntimeError("distinct simulated model positions not established")
            mean=initial.mean(axis=0)
            for a in agents:
                a.value=a.pose["xy"][:]
            trace=[dict(round=0,values=initial.tolist(),
                        max_error_m=float(np.linalg.norm(initial-mean,axis=1).max()))]
            for k in range(ROUNDS):
                for a in agents:
                    a.send()
                until(lambda:all(a.ready() for a in agents),5)
                for a in agents:
                    a.advance()
                values=np.asarray([a.value for a in agents])
                trace.append(dict(round=k+1,values=values.tolist(),
                                  max_error_m=float(np.linalg.norm(values-mean,axis=1).max())))
            expected=ROUNDS*2
            checks=dict(distinct_models=len(initial)==4,
                every_neighbor_message_received=all(len(a.receipts)==expected for a in agents),
                mean_preserved=all(np.allclose(np.asarray(row["values"]).mean(axis=0),mean,atol=1e-10,rtol=0) for row in trace),
                converged_within_1cm=trace[-1]["max_error_m"]<=.01)
            report.update(passed=all(checks.values()),checks=checks,trace=trace,
                          reference_mean_xy=mean.tolist(),scope="Four distinct stationary simulated model pose samples in common world frame; four ROS 2 nodes exchange ring-neighbor state messages under a single-process synchronous scheduler. Read-only mean consensus; no BFT, independent network/process, decentralized localization or coordinated motion claim.")
    except Exception as exc:
        report.update(passed=False,failure=f"{type(exc).__name__}: {exc}")
    finally:
        if bridge is not None:
            report["bridge_stop"]=stop_process(bridge)
        report["agents"]=[dict(name=NAMES[a.i],pose=a.pose,received=a.receipts) for a in agents]
        (args.out/"research.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        for a in agents:
            executor.remove_node(a)
            a.destroy_node()
        executor.shutdown()
        rclpy.try_shutdown()
    return 0 if report["passed"] else 1


if __name__=="__main__":
    raise SystemExit(main())
