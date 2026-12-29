"""Replay the exact pinned Dingo ROS1 LaserScan/Odometry on isolated ROS 2 DDS.

Independent C++ acknowledgements and receipt rows are compared to Python's
canonical field digest. No ROS1 header sequence field exists in ROS2; all
remaining fields are copied. This is a transport/integration test, not a
real-time replay, localization error measurement, or robot motion trial.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import struct
import subprocess
import sys
import time
from array import array
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/dedicated_robot"))
from dynnav.recorded_dingo_adapter import (
    DINGO_BYTES,
    DINGO_SOURCE,
    ODOM_TOPIC,
    SCAN_TOPIC,
    dingo_provenance,
)
from record_mission import stop_process

SCAN_FIELDS = ("angle_min", "angle_max", "angle_increment", "time_increment",
               "scan_time", "range_min", "range_max")
COUNTS = {"scan": 2400, "odom": 2328}
TOPICS = {"scan": SCAN_TOPIC, "odom": ODOM_TOPIC}


class Digest:
    def __init__(self):
        self.state = 14695981039346656037

    def bytes(self, data):
        for byte in data:
            self.state = ((self.state ^ byte) * 1099511628211) & ((1 << 64)-1)

    def integer(self, value, size):
        self.bytes(int(value).to_bytes(size, "little", signed=False))

    def scalar(self, value, size):
        v = float(value)
        if math.isnan(v):
            self.integer(0x7fc00000 if size == 4 else 0x7ff8000000000000, size)
        else:
            self.bytes(struct.pack("<f" if size == 4 else "<d", v))

    def string(self, value):
        raw = value.encode("utf-8")
        self.integer(len(raw), 8)
        self.bytes(raw)

    def sequence(self, values, size):
        self.integer(len(values), 8)
        for value in values:
            self.scalar(value, size)

    def header(self, h):
        self.integer(int(getattr(h.stamp,"sec",getattr(h.stamp,"secs",-1))) & 0xffffffff, 4)
        self.integer(int(getattr(h.stamp,"nanosec",getattr(h.stamp,"nsecs",-1))), 4)
        self.string(h.frame_id)


def field_digest(kind, m):
    d = Digest()
    d.header(m.header)
    if kind == "scan":
        for key in SCAN_FIELDS:
            d.scalar(getattr(m, key), 4)
        d.sequence(m.ranges, 4)
        d.sequence(m.intensities, 4)
    elif kind == "odom":
        d.string(m.child_frame_id)
        p, q = m.pose.pose.position, m.pose.pose.orientation
        l, a = m.twist.twist.linear, m.twist.twist.angular
        for value in (p.x,p.y,p.z,q.x,q.y,q.z,q.w):
            d.scalar(value, 8)
        d.sequence(m.pose.covariance, 8)
        for value in (l.x,l.y,l.z,a.x,a.y,a.z):
            d.scalar(value, 8)
        d.sequence(m.twist.covariance, 8)
    else:
        raise ValueError("unexpected stream")
    return d.state


def convert(kind, source, cls):
    m = cls()
    h = source.header
    sec = int(getattr(h.stamp, "sec", getattr(h.stamp, "secs", -1)))
    nsec = int(getattr(h.stamp, "nanosec", getattr(h.stamp, "nsecs", -1)))
    if not 0 <= sec < (1 << 31) or not 0 <= nsec < 1_000_000_000:
        raise ValueError("header timestamp outside ROS2 range")
    m.header.stamp.sec, m.header.stamp.nanosec = sec, nsec
    m.header.frame_id = h.frame_id
    if kind == "scan":
        for key in SCAN_FIELDS:
            setattr(m, key, float(getattr(source,key)))
        m.ranges = array("f", source.ranges)
        m.intensities = array("f", source.intensities)
    elif kind == "odom":
        m.child_frame_id = source.child_frame_id
        for src, dst in ((source.pose.pose.position,m.pose.pose.position),
                         (source.pose.pose.orientation,m.pose.pose.orientation),
                         (source.twist.twist.linear,m.twist.twist.linear),
                         (source.twist.twist.angular,m.twist.twist.angular)):
            for key in ("x","y","z","w") if hasattr(src,"w") else ("x","y","z"):
                setattr(dst,key,float(getattr(src,key)))
        m.pose.covariance = [float(v) for v in source.pose.covariance]
        m.twist.covariance = [float(v) for v in source.twist.covariance]
    else:
        raise ValueError("unexpected stream")
    return m


def wait(node, predicate, seconds, process):
    import rclpy
    deadline = time.monotonic()+seconds
    while rclpy.ok() and time.monotonic()<deadline:
        if process.poll() is not None:
            raise RuntimeError("native receiver exited")
        if predicate():
            return
        rclpy.spin_once(node, timeout_sec=.05)
    if not predicate():
        raise RuntimeError("DDS acknowledgement deadline exceeded")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bag", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    if os.environ.get("ROS_DOMAIN_ID")!="177" or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")!="LOCALHOST":
        p.error("isolated ROS2 replay only; use domain 177 with localhost discovery")
    args.out.mkdir(parents=True, exist_ok=True)
    report = dict(passed=False, evidence_class="original_physical_recording_replayed_on_ros2",
                  source=DINGO_SOURCE, license=dingo_provenance().license_id,
                  source_sha256=None, physical_dynnav_trials=0, actuation_commanded=False,
                  clock_alignment_validated=False, localization_accuracy_validated=False,
                  timing_scope="acknowledged transport, not real-time playback",
                  digest_scope="all ROS2 representable fields, canonical NaN, FNV-1a noncryptographic parity")
    node = process = None
    initialized = False
    expected = []
    counts = dict.fromkeys(COUNTS,0)
    valid = invalid = 0
    try:
        if args.bag.stat().st_size != DINGO_BYTES:
            raise ValueError("source size mismatch")
        report["source_sha256"] = dingo_provenance().verify_source(args.bag)
        import rclpy
        from nav_msgs.msg import Odometry
        from rclpy.node import Node
        from rosbags.highlevel import AnyReader
        from sensor_msgs.msg import LaserScan
        from std_msgs.msg import UInt64
        rclpy.init()
        initialized = True
        node = Node("dynnav_recorded_sensor_python")
        types = {"scan": LaserScan, "odom": Odometry}
        acknowledgements = {"scan": [], "odom": []}
        pubs = {k:node.create_publisher(t,"/dynnav/recorded/"+k,10) for k,t in types.items()}
        subs = {k:node.create_subscription(UInt64,"/dynnav/recorded/"+k+"_ack",
                  lambda m,k=k:acknowledgements[k].append(int(m.data)),10) for k in types}
        binary = Path(subprocess.check_output(
            ["ros2","pkg","prefix","dynnav_nav2_cpp"],text=True).strip()) / "lib/dynnav_nav2_cpp/recorded_sensor_receiver"
        with (args.out/"cpp.log").open("w") as log:
            process = subprocess.Popen([str(binary),str((args.out/"cpp_receipts.csv").resolve())],
                stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,start_new_session=True)
            wait(node,lambda:all(pubs[k].get_subscription_count()==1 and subs[k].get_publisher_count()==1
                                for k in types),30,process)
            with AnyReader([args.bag]) as reader:
                selected = {}
                for kind, topic in TOPICS.items():
                    matches = [c for c in reader.connections if c.topic==topic and
                        c.msgtype.endswith("/"+types[kind].__name__)]
                    if len(matches)!=1:
                        raise ValueError("expected exactly one original connection: "+topic)
                    selected[matches[0].id]=kind
                connections = [c for c in reader.connections if c.id in selected]
                for connection, bag_ns, raw in reader.messages(connections=connections):
                    kind = selected[connection.id]
                    source = reader.deserialize(raw,connection.msgtype)
                    m = convert(kind,source,types[kind])
                    checksum = field_digest(kind,m)
                    if field_digest(kind,source)!=checksum:
                        raise ValueError("ROS1 to ROS2 field conversion mismatch")
                    pubs[kind].publish(m)
                    before = counts[kind]
                    wait(node,lambda:len(acknowledgements[kind])>before,5,process)
                    if len(acknowledgements[kind])!=before+1 or acknowledgements[kind][-1]!=checksum:
                        raise ValueError("C++ field parity mismatch")
                    counts[kind]+=1
                    expected.append(dict(kind=kind,index=counts[kind],sec=m.header.stamp.sec,
                                         nanosec=m.header.stamp.nanosec,digest=checksum,bag_record_ns=bag_ns))
                    if kind=="scan":
                        n=sum(math.isfinite(v) and m.range_min<=v<=m.range_max for v in m.ranges)
                        valid+=n
                        invalid+=len(m.ranges)-n
            if counts!=COUNTS:
                raise ValueError("incomplete original message counts")
            rclpy.spin_once(node,timeout_sec=.1)
            if any(len(acknowledgements[k])!=counts[k] for k in types):
                raise ValueError("unexpected duplicate acknowledgements")
        report["receiver_stop"] = stop_process(process)
        process = None
        if report["receiver_stop"]["returncode"]!=0:
            raise RuntimeError("native receiver did not shut down cleanly")
        with (args.out/"cpp_receipts.csv").open(newline="") as stream:
            observed = [{k:(v if k=="kind" else int(v)) for k,v in row.items()}
                        for row in csv.DictReader(stream)]
        if observed != [{k:v for k,v in row.items() if k!="bag_record_ns"} for row in expected]:
            raise ValueError("native C++ receipt log mismatch")
        report.update(passed=True, cpp_receipt_sha256=hashlib.sha256(
            (args.out/"cpp_receipts.csv").read_bytes()).hexdigest())
    except Exception as exc:
        report.update(passed=False,failure=f"{type(exc).__name__}: {exc}")
    finally:
        if process is not None:
            report["receiver_stop"]=stop_process(process)
        if node is not None:
            node.destroy_node()
        if initialized:
            rclpy.try_shutdown()
        report.update(observed_counts=counts,expected_counts=COUNTS,
                      valid_scan_returns=valid,invalid_or_out_of_range_returns=invalid)
        (args.out/"python_expected.json").write_text(json.dumps(expected,indent=2)+"\n")
        (args.out/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        print(json.dumps(report,indent=2),flush=True)
    return 0 if report["passed"] else 1


if __name__=="__main__":
    raise SystemExit(main())
