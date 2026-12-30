"""Pinned MR.CLAM groundtruth proximity evaluation; optional native ROS parity."""

import sys
from pathlib import Path

# Folders of the repository modules imported below.
sys.path.extend(str(Path(__file__).resolve().parents[3] / folder) for folder in (
    "ros2_ws/src/dynnav_c09_multi_robot",
))

import argparse
import hashlib
import json
import math
import time
from itertools import combinations
from urllib.request import urlopen

from proximity_core import forecast

REPO="1988kramer/UTIAS-practice"
REV="ed9ec8192b803c90aa0335b6c77850f17e5e8f4c"
SOURCES=(
    (4582218,"637aaf3a208a87d7825ed56aa8ee67bd058e52ab"),
    (4877839,"9df50a46074d8dc541148fa4e40c8e4385a56bff"),
    (5000487,"f4ac198ed36495f26f5902ced5731d104eba4317"),
    (5126974,"20777318eae36b45b5dce5fb9c2bc0c0878b47c8"),
    (4801688,"105db567b2a40a6dfaadca537e02cf42915edee0"),
)


def load(raw,size,blob):
    if len(raw)!=size or hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()!=blob:
        raise ValueError("pinned MR.CLAM source mismatch")
    rows=[]
    for line in raw.decode("ascii").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        row=tuple(map(float,line.split()))
        if len(row)!=4 or not all(map(math.isfinite,row)) or (rows and row[0]<=rows[-1][0]):
            raise ValueError("malformed or nonchronological groundtruth")
        rows.append(row)
    if not rows:
        raise ValueError("empty groundtruth")
    return rows


def align(datasets):
    start=math.ceil(max(a[0][0] for a in datasets)*2)/2
    end=math.floor(min(a[-1][0] for a in datasets)*2)/2
    indices=[0]*len(datasets)
    frames=[]
    for k in range(round((end-start)*2)+1):
        t=start+k*.5
        row=[]
        for i,a in enumerate(datasets):
            while indices[i]+1<len(a) and a[indices[i]+1][0]<=t:
                indices[i]+=1
            s,x,y,_=a[indices[i]]
            row.append((x,y) if 0<=t-s<=.05 else None)
        frames.append(row)
    return start,end,frames


def evaluate(frames):
    rows=[]
    for a,b in combinations(range(len(frames[0])),2):
        metrics={name:dict(abs=0.,sq=0.,tp=0,fp=0,tn=0,fn=0)
                 for name in ("persistence","velocity")}
        n=below=0
        minimum=math.inf
        for i in range(1,len(frames)-2):
            p,c,z=frames[i-1],frames[i],frames[i+2]
            if any(v is None for v in (p[a],p[b],c[a],c[b],z[a],z[b])):
                continue
            y=math.dist(z[a],z[b])
            pred=forecast(p[a],p[b],c[a],c[b])
            n+=1
            below+=y<1
            minimum=min(minimum,y)
            for name,m in metrics.items():
                v=pred[name+"_m"]
                e=v-y
                m["abs"]+=abs(e)
                m["sq"]+=e*e
                m[("tp" if y<1 else "fp") if v<1 else ("fn" if y<1 else "tn")]+=1
        if not n:
            raise ValueError("no aligned pair epochs")
        rows.append(dict(pair=f"{a+1}-{b+1}",n=n,below_1m=below,
                         minimum_future_separation=minimum,
                         models={name:dict(mae=m["abs"]/n,rmse=math.sqrt(m["sq"]/n),
                                           **{k:m[k] for k in ("tp","fp","tn","fn")})
                                 for name,m in metrics.items()}))
    return rows


def replay(frames):
    import rclpy
    from geometry_msgs.msg import Pose, PoseArray
    from rclpy.time import Time
    from std_msgs.msg import String
    rclpy.init()
    node=rclpy.create_node("c09_mrclam_replay")
    pub=node.create_publisher(PoseArray,"/dynnav/c09/aligned_poses",10)
    diagnostics=[]
    sub=node.create_subscription(String,"/dynnav/c09/coordination",
                                 lambda m:diagnostics.append(json.loads(m.data)),10)
    def wait(predicate,seconds=8):
        end=time.monotonic()+seconds
        while rclpy.ok() and time.monotonic()<end:
            rclpy.spin_once(node,timeout_sec=.05)
            val=predicate()
            if val is not None:
                return val
        raise RuntimeError("C09 diagnostic timeout")
    try:
        wait(lambda: True if pub.get_subscription_count()>0 and sub.get_publisher_count()>0 else None)
        valid=[i for i in range(1,len(frames)) if all(x is not None for x in frames[i-1]+frames[i])]
        selected=[valid[k*(len(valid)-1)//4] for k in range(5)]
        trace=[]
        def send(points,ns):
            msg=PoseArray()
            msg.header.frame_id="map"
            msg.header.stamp=Time(nanoseconds=ns).to_msg()
            for x,y in points:
                pose=Pose()
                pose.position.x,pose.position.y=x,y
                pose.orientation.w=1.
                msg.poses.append(pose)
            pub.publish(msg)
            return msg.header.stamp.sec+msg.header.stamp.nanosec/1e9
        last_ns=0
        for i in selected:
            while node.get_clock().now().nanoseconds-600_000_000<=last_ns:
                rclpy.spin_once(node,timeout_sec=.05)
            ns=node.get_clock().now().nanoseconds-100_000_000
            send(frames[i-1],ns-500_000_000)
            stamp=send(frames[i],ns)
            last_ns=ns
            d=wait(lambda:next((x for x in diagnostics if x.get("epoch_s")==stamp),None))
            assert d["status"]=="FORECAST" and len(d["pairs"])==10
            for row,(a,b) in zip(d["pairs"],combinations(range(5),2), strict=False):
                expected=forecast(frames[i-1][a],frames[i-1][b],frames[i][a],frames[i][b])
                assert (row["robot_a"],row["robot_b"])==(a+1,b+1)
                assert all(row[k]==v for k,v in expected.items())
            assert d["actuation_commanded"] is False
            trace.append(dict(epoch_index=i,diagnostic=d))
        return trace
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--download",action="store_true")
    parser.add_argument("--ros",action="store_true")
    args=parser.parse_args()
    datasets,manifest=[],[]
    for i,(size,blob) in enumerate(SOURCES,1):
        name=f"Robot{i}_Groundtruth.dat"
        local=args.data_dir/name
        if args.download and not local.exists():
            with urlopen(f"https://raw.githubusercontent.com/{REPO}/{REV}/MRCLAM_Dataset1/{name}",timeout=120) as f:
                raw=f.read(size+1)
            rows=load(raw,size,blob)
            local.parent.mkdir(parents=True,exist_ok=True)
            local.write_bytes(raw)
        else:
            raw=local.read_bytes()
            rows=load(raw,size,blob)
        datasets.append(rows)
        manifest.append(dict(path=name,git_blob=blob,sha256=hashlib.sha256(raw).hexdigest(),rows=len(rows)))
    start,end,frames=align(datasets)
    rows=evaluate(frames)
    assert len(frames)==3000 and sum(all(x is not None for x in f) for f in frames)==2969
    assert sum(r["n"] for r in rows)==29569
    assert sum(r["models"]["velocity"]["fn"] for r in rows)==13
    report=dict(scope="recorded groundtruth position forecast; no collision or actuation claim",
                source=manifest,start=start,end=end,epochs=len(frames),pairs=rows)
    if args.ros:
        report["ros"]={"source_timing_preserved":False,"trace":replay(frames)}
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")


if __name__=="__main__":
    main()
