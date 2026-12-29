"""Actual ROS2 replay of pinned TUM physical Kinect RGB-D, with visual motion scoring."""
import argparse
import bisect
import hashlib
import json
import os
import tarfile
import tempfile
import time
from array import array
from decimal import Decimal
from pathlib import Path

import numpy as np
from PIL import Image as PILImage
from rgbd_geometry import K, cloud, estimate, relative_error

SHA="a0236d97b8c30cd93b653656d2b6c293ff7c982a4130ef2a1a8beecdb124ef98"
SOURCE="https://cvg.cit.tum.de/rgbd/dataset/freiburg1/rgbd_dataset_freiburg1_xyz.tgz"
FRAME="tum_recorded_rgb_optical_frame"


def stamp(value):
    return int(Decimal(value)*1_000_000_000)


def records(path):
    rows=[s.split() for s in path.read_text().splitlines() if s.strip() and not s.lstrip().startswith("#")]
    times=[stamp(r[0]) for r in rows]
    if not rows or any(a>=b for a,b in zip(times,times[1:], strict=False)):
        raise ValueError("missing or nonmonotone original timestamps")
    return rows,times


def nearest(t,times):
    i=bisect.bisect_left(times,t)
    return min((j for j in (i-1,i) if 0<=j<len(times)),key=lambda j:(abs(times[j]-t),j))


def pairs(root):
    rgb,rt=records(root/"rgb.txt")
    dep,dt=records(root/"depth.txt")
    gt,gtimes=records(root/"groundtruth.txt")
    selected=[];last=-1
    # Fixed chronological frame stride; reject absent pairs rather than filling them.
    for i in range(0,len(rgb),3):
        j=nearest(rt[i],dt)
        if j<=last or abs(dt[j]-rt[i])>20_000_000:
            continue
        a=np.array(PILImage.open(root/rgb[i][1]).convert("RGB"),dtype=np.uint8)
        d=np.asarray(PILImage.open(root/dep[j][1]))
        if a.shape!=(480,640,3) or d.shape!=(480,640) or not np.issubdtype(d.dtype,np.integer) or d.min()<0 or d.max()>65535:
            raise ValueError("invalid original image shape or depth encoding")
        d=np.ascontiguousarray(d,dtype="<u2")
        k=nearest(rt[i],gtimes)
        reference=None if abs(gtimes[k]-rt[i])>20_000_000 else [float(x) for x in gt[k][1:]]
        selected.append((rt[i],dt[j],a,d,reference,dict(rgb_file=rgb[i][1],depth_file=dep[j][1],
            reference_stamp_ns=gtimes[k] if reference is not None else None)))
        last=j
        if len(selected)==48:break
    if len(selected)!=48:
        raise ValueError("fewer than 48 original synchronized image pairs")
    return selected


def run(root,out):
    import cv2
    import rclpy
    from rclpy.executors import SingleThreadedExecutor
    from rclpy.node import Node
    from sensor_msgs.msg import CameraInfo, Image, PointCloud2, PointField
    cv2.setNumThreads(1)
    selected=pairs(root)
    rows=[];received={};cloud_received={}
    previous=None
    rclpy.init()
    tx=Node("dynnav_tum_original_image_source")
    rx=Node("dynnav_tum_rgbd_perception")
    executor=SingleThreadedExecutor()
    executor.add_node(tx);executor.add_node(rx)
    topics={"rgb":"/dynnav/recorded_rgbd/rgb","depth":"/dynnav/recorded_rgbd/depth","info":"/dynnav/recorded_rgbd/camera_info"}
    pubs={k:tx.create_publisher(CameraInfo if k=="info" else Image,v,10) for k,v in topics.items()}
    cp=rx.create_publisher(PointCloud2,"/dynnav/recorded_rgbd/points",10)

    def ns(h):return h.stamp.sec*1_000_000_000+h.stamp.nanosec

    def callback(kind,m):
        t=ns(m.header);key=(kind,t)
        if key in received or m.header.frame_id!=FRAME:
            raise ValueError("duplicate or wrong frame on recorded DDS stream")
        received[key]=m

    [rx.create_subscription(CameraInfo if k=="info" else Image,v,lambda m,k=k:callback(k,m),10)
          for k,v in topics.items()]
    def on_cloud(m):
        t=ns(m.header)
        if t in cloud_received:raise ValueError("duplicate point cloud")
        cloud_received[t]=m
    tx.create_subscription(PointCloud2,"/dynnav/recorded_rgbd/points",on_cloud,10)

    def wait(predicate,seconds):
        deadline=time.monotonic()+seconds
        while rclpy.ok() and time.monotonic()<deadline:
            if predicate():return
            executor.spin_once(timeout_sec=.05)
        if not predicate():raise RuntimeError("ROS2 discovery or delivery timeout")

    def header(m,t):
        m.header.stamp.sec,m.header.stamp.nanosec=divmod(t,1_000_000_000)
        m.header.frame_id=FRAME
        return m

    def image(a,t,encoding):
        m=header(Image(),t);m.height,m.width=480,640
        m.encoding=encoding;m.is_bigendian=0
        m.step=int(a.strides[0]);m.data=array("B",a.tobytes())
        return m

    try:
        wait(lambda:all(p.get_subscription_count()==1 for p in pubs.values()) and cp.get_subscription_count()==1,30)
        for t,td,rgb,depth,gt,meta in selected:
            rgb=np.ascontiguousarray(rgb)
            info=header(CameraInfo(),t)
            info.width=640;info.height=480;info.distortion_model="plumb_bob"
            info.k=K.ravel().tolist();info.d=[0.]*5;info.r=np.eye(3).ravel().tolist()
            info.p=np.column_stack((K,np.zeros(3))).ravel().tolist()
            pubs["rgb"].publish(image(rgb,t,"rgb8"))
            pubs["depth"].publish(image(depth,td,"16UC1"))
            pubs["info"].publish(info)
            keys=(("rgb",t),("depth",td),("info",t))
            wait(lambda:all(k in received for k in keys),5)
            a,b,c=(received.pop(k) for k in keys)
            if (a.encoding,b.encoding)!=("rgb8","16UC1") or a.step!=1920 or b.step!=1280 or a.is_bigendian or b.is_bigendian:
                raise ValueError("encoding changed over DDS")
            if list(c.k)!=K.ravel().tolist() or bytes(a.data)!=rgb.tobytes() or bytes(b.data)!=depth.tobytes():
                raise ValueError("actual sensor payload mismatch")
            ra=np.frombuffer(bytes(a.data),dtype=np.uint8).reshape(480,640,3)
            rd=np.frombuffer(bytes(b.data),dtype="<u2").reshape(480,640)
            pts=cloud(rd)
            if not len(pts):raise ValueError("no valid original depth returns")
            msg=header(PointCloud2(),t);msg.height=1;msg.width=len(pts)
            msg.fields=[PointField(name=k,offset=4*i,datatype=PointField.FLOAT32,count=1) for i,k in enumerate("xyz")]
            msg.is_bigendian=False;msg.point_step=12;msg.row_step=12*len(pts);msg.is_dense=True
            msg.data=array("B",pts.tobytes());cp.publish(msg)
            wait(lambda:t in cloud_received,5)
            pc=cloud_received.pop(t)
            if pc.width!=len(pts) or bytes(pc.data)!=pts.tobytes():raise ValueError("point cloud DDS mismatch")
            row=dict(rgb_stamp_ns=t,depth_stamp_ns=td,point_count=len(pts),
                rgb_sha256=hashlib.sha256(bytes(a.data)).hexdigest(),depth_sha256=hashlib.sha256(bytes(b.data)).hexdigest(),**meta)
            if previous is not None:
                pr,pd,pg,pt=previous
                est=estimate(pr,pd,ra)
                est["previous_rgb_stamp_ns"]=pt
                if est["ok"] and pg is not None and gt is not None:
                    est.update(relative_error(est,pg,gt))
                row["visual_odometry"]=est
            previous=(ra,rd,gt,t);rows.append(row)
        estimates=[r["visual_odometry"] for r in rows[1:]]
        evaluated=[e for e in estimates if "translation_error_m" in e]
        report=dict(passed=len(rows)==48 and bool(evaluated),transport_passed=len(rows)==48,
            original_pairs_received=len(rows),point_clouds_received=len(rows),
            motion_attempts=len(estimates),motion_estimates=sum(e["ok"] for e in estimates),
            motion_groundtruth_evaluated=len(evaluated),rows=rows,
            metrics=None if not evaluated else dict(translation_rmse_m=float(np.sqrt(np.mean([e["translation_error_m"]**2 for e in evaluated]))),
            rotation_rmse_deg=float(np.sqrt(np.mean([e["rotation_error_deg"]**2 for e in evaluated])))))
        return report
    finally:
        executor.remove_node(tx);executor.remove_node(rx);tx.destroy_node();rx.destroy_node();executor.shutdown();rclpy.try_shutdown()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive",required=True,type=Path)
    parser.add_argument("--out",required=True,type=Path)
    args=parser.parse_args()
    if os.environ.get("ROS_DOMAIN_ID")!="178" or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")!="LOCALHOST":
        parser.error("isolated ROS2 replay only")
    args.out.mkdir(parents=True,exist_ok=True)
    report=dict(passed=False,source=SOURCE,sequence="freiburg1_xyz",license="CC-BY-3.0",
        source_sha256=None,physical_dynnav_trials=0,actuation_commanded=False,
        scope="physical Kinect data, actual ROS2 nodes and DDS, derived point clouds, adjacent-frame ORB/PnP baseline; no closed-loop SLAM or physical DynNav deployment",
        calibration="TUM recommended ROS-default registered pinhole; no independent extrinsic or clock validation",
        groundtruth_policy="nearest actual pose within 20 ms, evaluation only; never supplied to PnP")
    try:
        with args.archive.open("rb") as f:actual=hashlib.file_digest(f,"sha256").hexdigest()
        if actual!=SHA:raise ValueError("official archive SHA-256 mismatch")
        report["source_sha256"]=actual
        with tempfile.TemporaryDirectory() as tmp:
            with tarfile.open(args.archive,"r:gz") as t:t.extractall(tmp,filter="data")
            report.update(run(Path(tmp)/"rgbd_dataset_freiburg1_xyz",args.out))
    except Exception as exc:
        report.update(passed=False,failure=f"{type(exc).__name__}: {exc}")
    (args.out/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k!="rows"},indent=2))
    return 0 if report["passed"] else 1


if __name__=="__main__":
    raise SystemExit(main())
