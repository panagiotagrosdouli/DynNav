"""Exercise native C06 telemetry with a declared constant-load model.

Actual dedicated simulator clock/odometry supply time only. BatteryState
values are explicitly synthetic model outputs, not measured battery data.
No RSSI source is present; never manufacture one. No velocity output.
"""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time

import rclpy
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import BatteryState
from std_msgs.msg import String

from record_mission import stop_process

ROOT = Path(__file__).resolve().parents[2]
MODEL_POWER_W = 23.0
MODEL_VOLTAGE_V = 12.0
MODEL_TOPIC = "/c06/model/battery_state"
RSSI_TOPIC = "/c06/unavailable/rssi_dbm"


class Probe(Node):
    def __init__(self):
        super().__init__("c06_live_model_probe")
        self.enabled = False
        self.last_stamp = None
        self.samples = []
        self.reports = []
        self.odom_count = 0
        self.pub = self.create_publisher(BatteryState,MODEL_TOPIC,qos_profile_sensor_data)
        self.create_subscription(Odometry,"/odom",self.odom,qos_profile_sensor_data)
        self.create_subscription(String,"/dynnav/c06/telemetry",self.receive,10)

    def odom(self,msg):
        if msg.header.frame_id != "odom" or msg.child_frame_id != "base_footprint":
            return
        t = msg.header.stamp.sec*10**9+msg.header.stamp.nanosec
        if t <= 0 or (self.last_stamp is not None and t <= self.last_stamp):
            return
        self.last_stamp=t
        self.odom_count+=1
        if self.enabled and (not self.samples or t-self.samples[-1]>=200_000_000):
            b=BatteryState()
            b.header.stamp=msg.header.stamp
            b.header.frame_id="base_footprint"
            b.present=True
            b.voltage=MODEL_VOLTAGE_V
            b.current=-MODEL_POWER_W/MODEL_VOLTAGE_V
            self.samples.append(t)
            self.pub.publish(b)

    def receive(self,msg):
        row=json.loads(msg.data)
        row["arrival_monotonic_s"]=time.monotonic()
        self.reports.append(row)

    def until(self,condition,seconds=25):
        deadline=time.monotonic()+seconds
        while rclpy.ok() and time.monotonic()<deadline:
            if condition():
                return
            rclpy.spin_once(self,timeout_sec=.05)
        if not condition():
            raise RuntimeError("C06 phase timeout")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    args=parser.parse_args()
    if os.environ.get("ROS_DOMAIN_ID")!="76" or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")!="LOCALHOST":
        parser.error("isolated simulation only")
    args.out.mkdir(parents=True,exist_ok=True)
    rclpy.init()
    node=Probe()
    report=dict(passed=False,physical_robot_trials=0,modeled_load_W=MODEL_POWER_W,
                measured_battery=False,measured_rssi=False,checks={})
    child=None
    try:
        env=dict(os.environ)
        package=str(ROOT/"ros2_ws/src/dynnav_c06_resources")
        env["PYTHONPATH"]=package+os.pathsep+env.get("PYTHONPATH","")
        with (args.out/"resources.log").open("w") as log:
            child=subprocess.Popen(
                [sys.executable,"-m","dynnav_c06_resources.resources_node","--ros-args",
                 "-p","robot_id:=C06","-p","data_mode:=synthetic_middleware",
                 "-p","use_sim_time:=true","-p",f"battery_topic:={MODEL_TOPIC}",
                 "-p",f"rssi_topic:={RSSI_TOPIC}"],
                env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,
                start_new_session=True)
            node.until(lambda: bool(node.reports) and node.pub.get_subscription_count()>0
                       and node.odom_count>=10)
            initial=node.reports[-1]
            report["checks"]["missing_at_start"]=(not initial["battery_fresh"]
                and initial["observed_discharge_wh"] is None and initial["rssi_dbm"] is None)
            node.enabled=True
            node.until(lambda: bool(node.reports) and node.reports[-1]["battery_fresh"]
                       and node.reports[-1]["valid_intervals"]>=10)
            node.enabled=False
            paused=time.monotonic()
            count=node.odom_count
            node.until(lambda: not node.reports[-1]["battery_fresh"] and node.odom_count>=count+10)
            # Arrival staleness and simulated integration time are distinct.
            # Keep the first stale report, then wait for a real simulated gap.
            stale_observed=node.reports[-1]
            node.until(lambda: node.last_stamp-node.samples[-1]>2_200_000_000)
            stale=stale_observed
            report["dropout_observed_after_s"]=stale["arrival_monotonic_s"]-paused
            report["checks"]["stale_battery_not_power"]=(stale["discharge_power_w"] is None
                 and 0<=report["dropout_observed_after_s"]<=4.)
            node.enabled=True
            node.until(lambda: node.reports[-1]["battery_fresh"]
                       and node.reports[-1]["valid_intervals"]>=stale["valid_intervals"]+3)
            node.enabled=False
            final=node.reports[-1]
            report["checks"]["resume"]=(final["gaps"]>=1 and final["valid_intervals"]>stale["valid_intervals"])
            report["checks"]["constant_model_energy_identity"]=(
                math.isclose(final["observed_discharge_wh"],MODEL_POWER_W*final["covered_s"]/3600,
                             rel_tol=1e-6,abs_tol=1e-9)
                and math.isclose(final["discharge_power_w"],MODEL_POWER_W,rel_tol=1e-6))
            report["checks"]["no_rssi_fabrication"]=all(
                r["rssi_dbm"] is None and not r["rssi_receipt_fresh"]
                and r["rssi_received_count"]==0 for r in node.reports)
            report["checks"]["passive_scope"]=all(
                not r["actuation_commanded"] and not r["mission_feasibility_established"]
                and r["data_mode_declared"]=="synthetic_middleware" for r in node.reports)
            report["checks"]["live_odom_and_supervisor"]=node.odom_count>count and child.poll() is None
            report["final"]=final
            report["passed"]=all(report["checks"].values())
    except (OSError,ValueError,RuntimeError,KeyError) as exc:
        report["failure"]=f"{type(exc).__name__}: {exc}"
    finally:
        if child is not None:
            report["supervisor_stop"]=stop_process(child)
        report.update(model_sample_stamps_ns=node.samples,telemetry=node.reports,
                      actual_odom_count=node.odom_count,
                      scope="actual ROS and Gazebo timing, constant assumed load, no physical measurement or actuation")
        (args.out/"c06_resources.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        print(json.dumps({k:v for k,v in report.items() if k not in ("model_sample_stamps_ns","telemetry")}),flush=True)
        node.destroy_node()
        rclpy.try_shutdown()
    return 0 if report["passed"] else 1


if __name__=="__main__":
    raise SystemExit(main())
