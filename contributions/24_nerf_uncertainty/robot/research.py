"""C24: train the existing small volumetric field on live Gazebo RGB-D rays."""
import argparse
import hashlib
import importlib.util
import json
import math
import os
import sys
import time
from collections import deque
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
spec = importlib.util.spec_from_file_location(
    "c23_rgbd_helpers", ROOT / "contributions/23_gaussian_splatting_mapper/robot/research.py")
geometry = importlib.util.module_from_spec(spec)
spec.loader.exec_module(geometry)


def split_rays(rgb, depth, cal):
    """Split by projected RGB pixel column, not by repeated depth sample."""
    points, colors, _ = geometry.colored_points(rgb, depth, cal)
    camera = cal["rgb"]
    origin = np.asarray(camera["position"])
    rel = points - origin
    z = rel[:, 0]
    ok = np.isfinite(rel).all(axis=1) & (z > .1) & (z < 5.)
    points, colors, rel, z = points[ok], colors[ok], rel[ok], z[ok]
    px = np.rint(camera["cx"] - camera["fx"] * rel[:, 1] / z).astype(int)
    py = np.rint(camera["cy"] - camera["fy"] * rel[:, 2] / z).astype(int)
    # Reserve every fifth image column for evaluation; no RGB-pixel overlap.
    held = px % 5 == 0
    parts = []
    for mask in (~held, held):
        i = np.flatnonzero(mask)
        if len(i) < 128:
            raise ValueError("insufficient valid rays per split")
        i = i[np.linspace(0, len(i)-1, min(len(i), 4096), dtype=int)]
        parts.append(dict(origin=origin, directions=rel[i]/z[i, None],
                          depth=z[i], rgb=colors[i], points=points[i],
                          pixels=np.column_stack((px[i], py[i]))))
    return parts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--clearance", type=float, required=True)
    args = parser.parse_args()
    if os.environ.get("ROS_DOMAIN_ID") != "76" or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE") != "LOCALHOST":
        parser.error("isolated simulation only")
    if not math.isfinite(args.clearance) or args.clearance <= 0:
        parser.error("invalid clearance")
    import rclpy
    from rclpy.node import Node
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import Image

    args.out.mkdir(parents=True, exist_ok=True)
    report = dict(id="C24", passed=False, physical_robot_trials=0,
                  actuation_commanded=False, novel_view_validation=False,
                  uncertainty_calibrated=False)
    frames = {k: deque(maxlen=12) for k in ("rgb", "depth")}
    rejected = {k: 0 for k in frames}

    def collect(msg, kind):
        t = msg.header.stamp.sec*10**9 + msg.header.stamp.nanosec
        q = frames[kind]
        if (msg.header.frame_id != kind+"_optical_frame" or t <= 0
                or (q and t <= q[-1]["stamp_ns"]) or msg.height*msg.width > 2_000_000):
            rejected[kind] += 1
            return
        try:
            a = (geometry.rgb_array(msg.data,msg.height,msg.width,msg.step,msg.encoding)
                 if kind == "rgb" else geometry.depth_array(msg.data,msg.height,msg.width,
                                                            msg.step,msg.encoding,msg.is_bigendian))
            q.append(dict(stamp_ns=t, array=a, encoding=msg.encoding,
                          sha256=hashlib.sha256(bytes(msg.data)).hexdigest()))
        except ValueError:
            rejected[kind] += 1

    rclpy.init()
    node = Node("c24_live_radiance_training")
    try:
        [node.create_subscription(Image, "/"+k, lambda m,k=k:collect(m,k),
                                         qos_profile_sensor_data) for k in frames]
        deadline = time.monotonic()+60
        pair = None
        while rclpy.ok() and time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=.1)
            pair = geometry.align(frames["rgb"],frames["depth"])
            if pair is not None:
                break
        if pair is None:
            raise RuntimeError("no synchronized RGB-D observations")
        a,b = pair
        np.savez_compressed(args.out/"observations.npz", rgb=a["array"], depth_m=b["array"])
        cal = geometry.calibration(HERE/"model.sdf")
        report.update(stamps_ns=[a["stamp_ns"], b["stamp_ns"]],
                      synchronization_skew_ns=abs(a["stamp_ns"]-b["stamp_ns"]),
                      source_sha256={k:x["sha256"] for k,x in zip(frames,pair, strict=False)},
                      source_encoding={k:x["encoding"] for k,x in zip(frames,pair, strict=False)},
                      nominal_calibration=cal,
                      model_sdf_sha256=hashlib.sha256((HERE/"model.sdf").read_bytes()).hexdigest())
        train,test = split_rays(a["array"], b["array"], cal)
        np.savez_compressed(args.out/"ray_split.npz", **{
            f"{tag}_{k}":v for tag,part in (("train",train),("test",test)) for k,v in part.items()})
        sys.path.insert(0,str(ROOT/"scripts/authentic_late"))
        import torch
        from rgbd_mapping import nerf
        torch.set_num_threads(2)
        result = nerf([train],[test],args.out)
        json.dumps(result,allow_nan=False)
        report.update(field_training=result, passed=True,
                      scope="Actual two-seed depth-supervised volumetric field fit from live simulated RGB-D; same-frame RGB-column holdout, nominal SDF camera alignment, no novel-view or physical calibration claim.")
    except Exception as exc:
        report.update(passed=False, failure=f"{type(exc).__name__}: {exc}")
    finally:
        report["rejected_observations"] = rejected
        (args.out/"research.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        print(json.dumps({k:v for k,v in report.items() if k!="field_training"}),flush=True)
        node.destroy_node()
        rclpy.try_shutdown()
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
