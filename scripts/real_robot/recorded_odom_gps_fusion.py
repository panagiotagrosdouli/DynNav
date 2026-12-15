"""C02 same-robot wheel odometry/GPS fusion on original Maidana ROS bags.

Use GPS only through the current fix; predict the next accepted fix before
updating. The held-out GPS is a reference observation, not independent truth.
No commands, fabricated IMU extrinsics, or physical deployment.
"""
import argparse
import bisect
import hashlib
import json
import math
from pathlib import Path
import tempfile
import zipfile
import numpy as np
from c06_external_observations import acquire

MEMBERS=("experiment_1/A_w/A_w.bag","experiment_1/A_wo/A_wo.bag",
         "experiment_1/B_w/B_w.bag","experiment_1/B_wo/B_wo.bag",
         "experiment_1/C_w/C_w.bag","experiment_1/C_wo/C_wo.bag")


def align(source,target):
    a=source-source.mean(0);b=target-target.mean(0)
    if np.linalg.norm(a)<1. or np.linalg.norm(b)<1.:
        raise ValueError("insufficient translation for prefix alignment")
    u,_,v=np.linalg.svd(a.T@b)
    r=u@np.diag([1.,np.linalg.det(u@v)])@v
    return r,target.mean(0)-source.mean(0)@r


def local_enu(latlon,origin):
    # Local tangent approximation, fixed initial GPS reference; not survey calibration.
    lat,lon=np.radians(np.asarray(latlon)-origin).T
    return np.column_stack((6378137.*math.cos(math.radians(origin[0]))*lon,6378137.*lat))


def evaluate(odom,gps):
    """Odom and fix rows use original bag timestamps, not assumed common sensor clocks."""
    o=np.asarray(odom,dtype=float);g=np.asarray(gps,dtype=float)
    if o.ndim!=2 or g.ndim!=2 or o.shape[1]!=3 or g.shape[1]!=3 or not np.isfinite(o).all() or not np.isfinite(g).all():
        raise ValueError("invalid numeric source rows")
    if len(o)<100 or len(g)<40 or np.any(np.diff(o[:,0])<=0) or np.any(np.diff(g[:,0])<=0):
        raise ValueError("nonmonotone/insufficient source rows")
    ix=np.searchsorted(o[:,0],g[:,0],side="left")-1
    keep=(ix>=0)&(g[:,0]-o[np.maximum(ix,0),0]<=.25)
    g=g[keep];o=o[ix[keep]]
    if len(g)<40:raise ValueError("insufficient strictly prior odometry matches")
    y=local_enu(g[:,1:],g[0,1:]);x=o[:,1:]
    n=int(.4*len(g))
    r,t=align(x[:n],y[:n]);x=x@r+t
    # Fixed illustrative covariance; do not describe as sensor calibration.
    # State: position in candidate local ENU, predict with odometry increments.
    # No held-out GPS observation is available before its prediction is scored.
    state=y[n-1].copy();cov=np.eye(2)*4.;base=x[n-1].copy()
    rows=[]
    for i in range(n,len(g)):
        dt=g[i,0]-g[i-1,0];delta=x[i]-x[i-1]
        q=np.eye(2)*(.05+.1*np.linalg.norm(delta)+.01*dt)**2
        pred=state+delta;prior_cov=cov+q
        target=y[i];base+=delta
        rows.append(dict(stamp_s=float(g[i,0]),gps_reference_xy_m=target.tolist(),
            fused_prior_xy_m=pred.tolist(),odom_only_xy_m=(base+y[n-1]-x[n-1]).tolist(),
            gps_persistence_xy_m=y[i-1].tolist()))
        k=prior_cov@np.linalg.inv(prior_cov+np.eye(2)*4.)
        state=pred+k@(target-pred)
        cov=(np.eye(2)-k)@prior_cov@(np.eye(2)-k).T+k@(np.eye(2)*4.)@k.T
        rows[-1]["fused_posterior_xy_m"]=state.tolist()
    def metric(name):
        e=np.linalg.norm(np.array([row[name] for row in rows])-y[n:],axis=1)
        return dict(rmse_m=float(np.sqrt(np.mean(e**2))),median_m=float(np.median(e)),p95_m=float(np.percentile(e,95)))
    return dict(paired_fixes=len(g),alignment_prefix=n,prediction_fixes=len(rows),
        numeric_bag_age_limit_s=.25,rotation=r.tolist(),translation_m=t.tolist(),
        metrics={k:metric(k) for k in ("fused_prior_xy_m","odom_only_xy_m","gps_persistence_xy_m")},rows=rows)


def load_bag(path):
    from rosbags.highlevel import AnyReader
    odom=[];gps=[];rejected=0;frames=set()
    with AnyReader([path]) as reader:
        selected=[c for c in reader.connections if c.topic in ("/RosAria/odom","/gps/fix")]
        if len(selected)!=2:raise ValueError("required original topics absent/ambiguous")
        start=None
        for c,stamp,raw in reader.messages(connections=selected):
            if start is None:start=stamp
            t=(stamp-start)/1e9;m=reader.deserialize(raw,c.msgtype)
            if c.topic=="/RosAria/odom":
                p=m.pose.pose.position;frames.add((m.header.frame_id,m.child_frame_id))
                if math.isfinite(p.x) and math.isfinite(p.y):odom.append((t,p.x,p.y))
                else:rejected+=1
            else:
                if m.status.status>=0 and math.isfinite(m.latitude) and math.isfinite(m.longitude) and abs(m.latitude)<=90 and abs(m.longitude)<=180:
                    gps.append((t,m.latitude,m.longitude))
                else:rejected+=1
    if len(frames)!=1:raise ValueError("odometry frame changed")
    return odom,gps,dict(odom_rows=len(odom),gps_rows=len(gps),rejected_rows=rejected,odom_frames=list(frames)[0])


def dds_verify(rows):
    import rclpy
    from rclpy.node import Node
    from geometry_msgs.msg import PointStamped
    from rclpy.executors import SingleThreadedExecutor
    import os,time
    if os.environ.get("ROS_DOMAIN_ID")!="180" or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")!="LOCALHOST":
        raise RuntimeError("isolated ROS graph required")
    rclpy.init();tx=Node("dynnav_fusion_replay");rx=Node("dynnav_fusion_observer")
    ex=SingleThreadedExecutor();ex.add_node(tx);ex.add_node(rx)
    received=[]
    pub=tx.create_publisher(PointStamped,"/dynnav/fusion/position",10)
    sub=rx.create_subscription(PointStamped,"/dynnav/fusion/position",lambda m:received.append((m.header.stamp.sec,m.header.stamp.nanosec,m.point.x,m.point.y,m.header.frame_id)),10)
    def wait(pred,sec):
        end=time.monotonic()+sec
        while not pred() and time.monotonic()<end:ex.spin_once(timeout_sec=.05)
        if not pred():raise RuntimeError("fusion DDS receipt timeout")
    try:
        wait(lambda:pub.get_subscription_count()==1,20)
        expected=[]
        for row in rows:
            x,y=row["fused_posterior_xy_m"];ns=round(row["stamp_s"]*1e9)
            msg=PointStamped();msg.header.stamp.sec,msg.header.stamp.nanosec=divmod(ns,10**9)
            msg.header.frame_id="candidate_local_enu";msg.point.x=x;msg.point.y=y
            expected.append((msg.header.stamp.sec,msg.header.stamp.nanosec,x,y,msg.header.frame_id))
            pub.publish(msg);wait(lambda:len(received)>=len(expected),3)
        if received!=expected:raise ValueError("fusion DDS output mismatch")
        return len(received)
    finally:
        ex.remove_node(tx);ex.remove_node(rx);tx.destroy_node();rx.destroy_node();ex.shutdown();rclpy.try_shutdown()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--data",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    report=dict(passed=False,physical_dynnav_trials=0,clock_calibration_validated=False,
        absolute_accuracy_validated=False,actuation_commanded=False,reference="next recorded GPS fix before update; not independent ground truth",
        scope="same-session actual odometry/GPS position Kalman fusion, prefix-only geometric alignment, fixed candidate noise model, output transported by ROS2 DDS; IMU not fused without validated extrinsics",sessions=[],failures={})
    try:
        path,source=acquire(a.data,"radio1");report["source"]=source
        with tempfile.TemporaryDirectory() as tmp,zipfile.ZipFile(path) as z:
            for i,name in enumerate(MEMBERS):
                try:
                    info=z.getinfo(name)
                    if info.file_size>128*1024**2:raise ValueError("oversized source")
                    local=Path(tmp)/f"{i}.bag";local.write_bytes(z.read(info))
                    with local.open("rb") as f:sha=hashlib.file_digest(f,"sha256").hexdigest()
                    odom,gps,inventory=load_bag(local)
                    result=evaluate(odom,gps)
                    result.update(source_member=name,bag_sha256=sha,inventory=inventory,
                                  dds_received=dds_verify(result["rows"]))
                    report["sessions"].append(result)
                except Exception as exc:report["failures"][name]=f"{type(exc).__name__}: {exc}"
        report["passed"]=len(report["sessions"])==len(MEMBERS) and not report["failures"]
    except Exception as exc:report["failure"]=f"{type(exc).__name__}: {exc}"
    (a.out/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(json.dumps({**report,"sessions":[{k:v for k,v in s.items() if k!="rows"} for s in report["sessions"]]},indent=2))
    return 0 if report["passed"] else 1


if __name__=="__main__":raise SystemExit(main())
