"""Offline read-only ROS2 MCAP physical-capture intake (operator-attested source)."""
import argparse
import hashlib
import json
from pathlib import Path
import math
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"scripts/dedicated_robot"))
from record_mission import validate_bag


def session_contract(session):
    for key in ("session_id","site_id","robot_model","source_revision","clock_basis",
                "operator_attestation","calibration_reference","license_or_permission"):
        if not isinstance(session.get(key),str) or not session[key].strip():
            raise ValueError("missing session metadata: "+key)
    if session.get("source_class")!="operator_attested_physical_recording":
        raise ValueError("explicit physical source attestation required")
    topics=session.get("required_topics")
    if not isinstance(topics,dict) or not topics:
        raise ValueError("explicit observed required topics/types needed")
    for topic,msgtype in topics.items():
        if not isinstance(topic,str) or not topic.startswith("/") or not isinstance(msgtype,str) or "/msg/" not in msgtype:
            raise ValueError("invalid topic/type declaration")
    if "/clock" in topics:
        raise ValueError("simulation clock cannot be required for physical evidence")
    return topics


def inspect(bag,session):
    required=session_contract(session)
    metadata=validate_bag(bag,required)
    if metadata["topic_counts"].get("/clock",0):
        raise ValueError("recorded /clock requires separate clock/source review")
    import rosbag2_py
    from rclpy.serialization import deserialize_message
    from rosidl_runtime_py.utilities import get_message
    reader=rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=str(bag),storage_id="mcap"),
                rosbag2_py.ConverterOptions("",""))
    types={x.name:x.type for x in reader.get_all_topics_and_types()}
    if any(types.get(k)!=v for k,v in required.items()):
        raise ValueError("recorded topic/type mismatch")
    classes={k:get_message(v) for k,v in required.items()}
    stats={k:dict(messages=0,header_messages=0,zero_header=0,backward_header=0,
                  frames=[],first_bag_ns=None,last_bag_ns=None) for k in required}
    previous={}
    while reader.has_next():
        topic,raw,stamp=reader.read_next()
        if topic not in required:
            continue
        row=stats[topic]
        m=deserialize_message(raw,classes[topic])
        stamp=int(stamp)
        if stamp<0:
            raise ValueError("negative bag record timestamp")
        row["messages"]+=1
        if row["first_bag_ns"] is None:
            row["first_bag_ns"]=stamp
        if row["last_bag_ns"] is not None and stamp<row["last_bag_ns"]:
            raise ValueError("backward bag record time")
        row["last_bag_ns"]=stamp
        h=getattr(m,"header",None)
        if h is not None:
            row["header_messages"]+=1
            ns=int(h.stamp.nanosec)
            sec=int(h.stamp.sec)
            if sec<0 or not 0<=ns<1_000_000_000:
                raise ValueError("invalid recorded header")
            t=sec*10**9+ns
            row["zero_header"]+=int(t==0)
            row["backward_header"]+=int(topic in previous and t<previous[topic])
            previous[topic]=t
            if h.frame_id not in row["frames"]:
                row["frames"].append(h.frame_id)
        if required[topic]=="sensor_msgs/msg/LaserScan":
            lo,hi=m.range_min,m.range_max
            if not math.isfinite(lo) or not math.isfinite(hi) or not 0<=lo<hi or not len(m.ranges):
                raise ValueError("malformed original scan")
            row["valid_range_returns"]=row.get("valid_range_returns",0)+sum(
                math.isfinite(v) and lo<=v<=hi for v in m.ranges)
    for k,row in stats.items():
        if row["messages"]!=metadata["topic_counts"][k]:
            raise ValueError("decoded message count mismatch: "+k)
    checks=dict(decoded_required_topics=True,nonzero_required_topics=all(r["messages"]>0 for r in stats.values()),
                scan_returns_available=all(r.get("valid_range_returns",1)>0 for r in stats.values()),
                no_zero_or_backward_headers=all(r["zero_header"]==0 and r["backward_header"]==0 for r in stats.values()))
    return dict(passed=all(checks.values()),checks=checks,bag=metadata,decoded=stats,
                source_attestation=session,physical_provenance_independently_verified=False,
                calibration_independently_verified=False,actuation_commanded=False,
                scope="offline storage and message integrity only; not physical efficacy or safety certification")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bag",type=Path,required=True)
    parser.add_argument("--session",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    args.out.parent.mkdir(parents=True,exist_ok=True)
    report=dict(passed=False,physical_provenance_independently_verified=False,actuation_commanded=False)
    try:
        raw=args.session.read_bytes()
        report.update(inspect(args.bag,json.loads(raw)))
        report["session_manifest_sha256"]=hashlib.sha256(raw).hexdigest()
    except Exception as exc:
        report["failure"]=f"{type(exc).__name__}: {exc}"
    args.out.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(json.dumps(report,indent=2))
    return 0 if report["passed"] else 1


if __name__=="__main__":
    raise SystemExit(main())
