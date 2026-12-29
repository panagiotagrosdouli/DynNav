"""Read-only native ROS2 command/odometry audit of three original C03 simulation bags.

Pair by strictly prior-or-equal bag receipt time within 100 ms. This is not
calibrated actuator latency, independent motion truth or a causal diagnosis.
"""
import argparse
import bisect
import hashlib
import json
import math
import statistics
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

SOURCES={
    16933522956:(49654238684,"d11d685377ba1b13e690813414b7e996734a526d","2a31219565cb9fb0c55a3a04b0f8fa9d23852ccb5b81e4399c2528379b760dd0"),
    16933429879:(49655654133,"83752ca58e18755d0f634da5a2b86f8629713655","5f5f5bcece07551e04189232471fdb980c79cf92c984ad474901eb5fd8047d17"),
    16936945772:(49657748275,"3b327170a6d8f8eb95d4e86eb29ca05a11f2fbec","ae35d61bb71bab809ed42cf56cf70f9367028e8a6d9d20f248c1fa9db48df976"),
}


def stats(values):
    if not values:return None
    return dict(n=len(values),rmse=math.sqrt(statistics.mean(v*v for v in values)),max_abs=max(map(abs,values)))


def compare(cmd,odom):
    if len(cmd)<2 or len(odom)<2:raise ValueError("insufficient streams")
    cmd=sorted(cmd);odom=sorted(odom);stamps=[r[0] for r in cmd]
    if len({tuple(r[1]) for r in odom})!=1:raise ValueError("odometry frame changed")
    pairs=[]
    for t,_frame,_x,_y,v,w in odom:
        i=bisect.bisect_right(stamps,t)-1
        if i<0 or t-stamps[i]>100_000_000:continue
        ct,cv,cw=cmd[i];pairs.append((t,cv,cw,v,w))
    if not pairs:raise ValueError("no causal receipt-time pairs")
    def active(r):return abs(r[1])>=.05 or abs(r[2])>=.1
    def summarize(rows):
        return dict(n=len(rows),linear_error_m_s=stats([r[3]-r[1] for r in rows]),
                    angular_error_rad_s=stats([r[4]-r[2] for r in rows]),
                    nonzero_command_count=sum(map(active,rows)),
                    commanded_translation_but_low_measured_speed_count=sum(abs(r[1])>=.05 and abs(r[3])<.02 for r in rows))
    return dict(matched_pairs=summarize(pairs),active_pairs=summarize([r for r in pairs if active(r)]),
        final_five_receipt_seconds=summarize([r for r in pairs if r[0]>=odom[-1][0]-5_000_000_000]),
        unmatched_odometry=len(odom)-len(pairs),odometry_frames=list(odom[0][1]),
        odometry_path_length_m=sum(math.hypot(b[2]-a[2],b[3]-a[3]) for a,b in zip(odom,odom[1:], strict=False)))


def analyze(path,artifact_id):
    import rosbag2_py
    from geometry_msgs.msg import Twist
    from nav_msgs.msg import Odometry
    from rclpy.serialization import deserialize_message
    run,revision,sha=SOURCES[artifact_id]
    with tempfile.TemporaryDirectory() as tmp,zipfile.ZipFile(path) as z:
        if z.testzip() is not None:raise ValueError("archive CRC failed")
        if z.read("source_revision.txt").decode().strip()!=revision:raise ValueError("source revision mismatch")
        recording=json.loads(z.read("recording.json"))
        mission=json.loads(z.read("mission/mission.json"))
        mcap=z.read("bag/bag_0.mcap")
        if hashlib.sha256(mcap).hexdigest()!=sha or recording["bag"]["mcap_sha256"]!={"bag_0.mcap":sha}:
            raise ValueError("MCAP hash mismatch")
        bag=Path(tmp)/"bag";bag.mkdir()
        (bag/"bag_0.mcap").write_bytes(mcap);(bag/"metadata.yaml").write_bytes(z.read("bag/metadata.yaml"))
        reader=rosbag2_py.SequentialReader()
        reader.open(rosbag2_py.StorageOptions(uri=str(bag),storage_id="mcap"),rosbag2_py.ConverterOptions("",""))
        types={x.name:x.type for x in reader.get_all_topics_and_types()}
        if types.get("/cmd_vel")!="geometry_msgs/msg/Twist" or types.get("/odom")!="nav_msgs/msg/Odometry":
            raise ValueError("unexpected native message types")
        counts=Counter();cmd=[];odom=[]
        while reader.has_next():
            topic,raw,t=reader.read_next();counts[topic]+=1
            if topic=="/cmd_vel":
                m=deserialize_message(raw,Twist);values=(m.linear.x,m.angular.z)
                if not all(map(math.isfinite,values)):raise ValueError("nonfinite command")
                cmd.append((int(t),*values))
            elif topic=="/odom":
                m=deserialize_message(raw,Odometry)
                values=(m.pose.pose.position.x,m.pose.pose.position.y,m.twist.twist.linear.x,m.twist.twist.angular.z)
                if not all(map(math.isfinite,values)):raise ValueError("nonfinite odometry")
                odom.append((int(t),(m.header.frame_id,m.child_frame_id),*values))
        del reader
    if counts!=Counter(recording["bag"]["topic_counts"]):raise ValueError("native decoded counts mismatch")
    leg=mission["legs"][0]
    return dict(artifact_id=artifact_id,run_id=run,source_revision=revision,source_mcap_sha256=sha,topic_counts=dict(counts),
                mission_passed=mission["passed"],action_status=leg["status"],error_code=leg["error_code"],
                final_map_error_m=leg["final_error_m"],odom_displacement_m=leg["odom_displacement_m"],**compare(cmd,odom))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--data",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    report=dict(passed=False,physical_robot_trials=0,scope="simulation-only native CDR decoding and command/odometry receipt-time comparison",rows=[])
    try:
        for i in SOURCES:report["rows"].append(analyze(a.data/f"{i}.zip",i))
        report["passed"]=True
    except Exception as exc:report["failure"]=f"{type(exc).__name__}: {exc}"
    (a.out/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(json.dumps(report,indent=2,allow_nan=False))
    return 0 if report["passed"] else 1


if __name__=="__main__":raise SystemExit(main())
