"""C25 passive defensive observation-quality and abstention diagnostic."""
import argparse
import hashlib
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from attack_impact_evaluator import geometry_change, min_xy_distance, mitigation_from_severity, simple_attack_detector


def cloud(ranges, angle_min, increment, lower, upper):
    ranges=np.asarray(ranges,dtype=float)
    if ranges.shape!=(1080,) or not all(math.isfinite(x) for x in (angle_min,increment,lower,upper)):
        raise ValueError("invalid scan geometry")
    if increment<=0 or not 0<=lower<upper:
        raise ValueError("invalid scan metadata")
    valid=np.isfinite(ranges)&(ranges>=lower)&(ranges<=upper)
    if valid.sum()<32:
        raise ValueError("insufficient valid returns")
    angle=angle_min+np.arange(len(ranges))*increment
    return np.column_stack((ranges[valid]*np.cos(angle[valid]),
                            ranges[valid]*np.sin(angle[valid]),np.zeros(valid.sum())))


def decision(reference, observation, age_s):
    # Missing or stale input is an availability failure, not an attack label.
    if observation is None or not math.isfinite(age_s) or not 0<=age_s<=.5:
        return dict(available=False,alarm=None,recommendation="abstain_request_fresh_observation")
    geom=geometry_change(reference,observation)
    before,after=min_xy_distance(reference),min_xy_distance(observation)
    severity=float(np.clip(max(0.,before-after)+.25*geom,0.,1.))
    return dict(available=True,geometry_change=geom,reference_min_m=before,
                observed_min_m=after,severity=severity,
                alarm=simple_attack_detector(geometry_delta=geom,odom_error=0.,loss_increase=0.),
                recommendation=mitigation_from_severity(severity))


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
    from rclpy.node import Node
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import LaserScan

    args.out.mkdir(parents=True,exist_ok=True)
    records,raw,clouds=[],[],[]
    rejected=0
    report=dict(id="C25",passed=False,actuation_commanded=False,physical_robot_trials=0,
                attack_labels_available=False,network_or_sensor_injection=False)
    rclpy.init()
    node=Node("c25_passive_defensive_probe")

    def collect(msg):
        nonlocal rejected
        stamp=msg.header.stamp.sec*10**9+msg.header.stamp.nanosec
        if msg.header.frame_id!="scan_link" or stamp<=0 or (records and stamp<=records[-1]["stamp_ns"]):
            rejected+=1
            return
        try:
            pc=cloud(msg.ranges,msg.angle_min,msg.angle_increment,msg.range_min,msg.range_max)
        except ValueError:
            rejected+=1
            return
        records.append(dict(stamp_ns=stamp,valid_returns=len(pc),
                            source_sha256=hashlib.sha256(msg.ranges.tobytes()).hexdigest(),
                            angle_min=msg.angle_min,angle_increment=msg.angle_increment,
                            range_min=msg.range_min,range_max=msg.range_max))
        raw.append(np.array(msg.ranges,dtype=np.float32))
        clouds.append(pc)

    try:
        node.create_subscription(LaserScan,"/scan",collect,qos_profile_sensor_data)
        deadline=time.monotonic()+45
        while rclpy.ok() and len(records)<30 and time.monotonic()<deadline:
            rclpy.spin_once(node,timeout_sec=.1)
        if len(records)!=30:
            raise RuntimeError("insufficient original live scans")
        np.savez_compressed(args.out/"original_scan_ranges.npz",ranges=np.stack(raw))
        # Fixed chronological reference; no attack labels are inferred.
        reference=clouds[0]
        trace=[dict(stamp_ns=r["stamp_ns"],**decision(reference,c,0.))
               for r,c in zip(records[1:],clouds[1:], strict=False)]
        # Availability fixtures are local function calls only; no ROS messages
        # are altered, suppressed or republished. Age is explicitly declared.
        availability=dict(missing=decision(reference,None,0.),
                          stale=decision(reference,clouds[-1],1.),
                          recovered=decision(reference,clouds[-1],0.))
        checks=dict(original_observations=len(records)==30,
                    finite_geometry=all(math.isfinite(r["geometry_change"]) for r in trace),
                    missing_abstains=not availability["missing"]["available"],
                    stale_abstains=not availability["stale"]["available"],
                    recovery_available=availability["recovered"]["available"])
        report.update(passed=all(checks.values()),checks=checks,trace=trace,
                      observed_alarm_count=sum(r["alarm"] for r in trace),
                      availability_fixtures=availability,
                      scope="Passive stationary simulated scan-change diagnostic; native defensive detector and local missing/stale-input policy fixtures. No labeled attack detection, network traffic generation, mitigation actuation or measured recovery latency.")
    except Exception as exc:
        report.update(passed=False,failure=f"{type(exc).__name__}: {exc}")
    finally:
        report.update(original_scans=records,rejected_observations=rejected)
        (args.out/"research.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        node.destroy_node()
        rclpy.try_shutdown()
    return 0 if report["passed"] else 1


if __name__=="__main__":
    raise SystemExit(main())
