"""C23: passive nominally calibrated RGB-D geometry diagnostic, not trained 3DGS."""
import argparse
from collections import deque
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time
import xml.etree.ElementTree as ET

import numpy as np
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "scripts/dedicated_robot"))
sys.path.insert(0, str(HERE.parent))
from local_research_inputs import rgb_array
from gaussian_splatting_map import GaussianSplattingMap

MAX_SKEW_NS = 100_000_000


def calibration(path=HERE / "model.sdf"):
    """Read nominal camera geometry, explicitly reject unsupported rotations."""
    root = ET.parse(path).getroot()
    link = root.find("./model/link[@name='base_link']")
    result = {}
    for kind in ("rgb", "depth"):
        sensor = link.find(f"sensor[@name='{kind}']")
        cam = sensor.find("camera")
        pose = np.fromstring(sensor.findtext("pose"), sep=" ")
        if pose.shape != (6,) or not np.isfinite(pose).all() or not np.allclose(pose[3:], 0):
            raise ValueError("unsupported camera pose")
        w, h = int(cam.findtext("image/width")), int(cam.findtext("image/height"))
        hfov = float(cam.findtext("horizontal_fov"))
        near, far = float(cam.findtext("clip/near")), float(cam.findtext("clip/far"))
        if min(w, h) < 2 or not 0 < hfov < math.pi or not 0 < near < far:
            raise ValueError("invalid nominal camera calibration")
        focal = w / (2 * math.tan(hfov / 2))
        result[kind] = dict(width=w, height=h, fx=focal, fy=focal, cx=(w-1)/2,
                            cy=(h-1)/2, near=near, far=far, position=pose[:3].tolist())
    return result


def depth_array(data, h, w, step, encoding, bigendian=False):
    """Decode ROS image rows without silently ignoring padding or endianness."""
    if encoding not in ("32FC1", "16UC1") or min(h, w) < 2:
        raise ValueError("unsupported metric depth encoding")
    dtype = np.dtype((">" if bigendian else "<") + ("f4" if encoding == "32FC1" else "u2"))
    if step < w * dtype.itemsize or len(data) != h * step:
        raise ValueError("invalid depth stride or byte count")
    rows = np.ndarray((h, w), dtype=dtype, buffer=bytes(data), strides=(step, dtype.itemsize))
    return rows.astype(np.float32) * (1.0 if encoding == "32FC1" else .001)


def align(rgb, depth):
    pairs = [(abs(a["stamp_ns"] - b["stamp_ns"]), a, b) for a in rgb for b in depth
             if min(a["stamp_ns"], b["stamp_ns"]) > 0]
    if not pairs:
        return None
    skew, a, b = min(pairs, key=lambda x: x[0])
    return (a, b) if skew <= MAX_SKEW_NS else None


def colored_points(rgb, depth, cal):
    """Optical z is forward; optical x/y point right/down in base_link."""
    d, c = cal["depth"], cal["rgb"]
    if depth.shape != (d["height"], d["width"]) or rgb.shape != (c["height"], c["width"], 3):
        raise ValueError("image geometry differs from nominal SDF")
    v, u = np.where(np.isfinite(depth) & (depth > d["near"]) & (depth < d["far"]))
    z = depth[v, u].astype(float)
    xyz = np.column_stack((z, -(u-d["cx"])*z/d["fx"], -(v-d["cy"])*z/d["fy"]))
    xyz += np.asarray(d["position"])
    rel = xyz - np.asarray(c["position"])
    ok = (rel[:, 0] > c["near"]) & (rel[:, 0] < c["far"])
    xyz, rel, u, v = xyz[ok], rel[ok], u[ok], v[ok]
    px = np.rint(c["cx"] - c["fx"] * rel[:, 1] / rel[:, 0]).astype(int)
    py = np.rint(c["cy"] - c["fy"] * rel[:, 2] / rel[:, 0]).astype(int)
    ok = (px >= 0) & (px < c["width"]) & (py >= 0) & (py < c["height"])
    xyz, rel, u, v, px, py = (a[ok] for a in (xyz, rel, u, v, px, py))
    ids = py * c["width"] + px
    nearest = np.full(c["width"] * c["height"], np.inf)
    np.minimum.at(nearest, ids, rel[:, 0])
    visible = rel[:, 0] <= nearest[ids] + 1e-6
    return xyz[visible], rgb[py[visible], px[visible]].astype(float)/255, np.column_stack((u, v))[visible]


def evaluate(rgb, depth, cal):
    points, colors, pixels = colored_points(rgb, depth, cal)
    if len(points) < 100:
        raise ValueError("insufficient valid overlapping RGB-D pixels")
    # Disjoint deterministic pixel sets; evaluation is same-frame, not novel-view.
    train = np.flatnonzero((pixels[:, 0] + pixels[:, 1]) % 2 == 0)
    test = np.flatnonzero((pixels[:, 0] + pixels[:, 1]) % 2 == 1)
    if min(len(train), len(test)) < 32:
        raise ValueError("insufficient split support")
    train = train[np.linspace(0, len(train)-1, min(320, len(train)), dtype=int)]
    test = test[np.linspace(0, len(test)-1, min(640, len(test)), dtype=int)]
    mapper = GaussianSplattingMap()
    mapper.add_frame(points[train], colors[train])
    g = mapper.gaussians
    mu = np.array([x.mu for x in g])
    cov = np.array([x.cov for x in g])
    alpha = np.array([x.alpha for x in g])
    rgb_g = np.array([x.color for x in g])
    if not len(g) or not np.isfinite(mu).all() or not np.isfinite(cov).all() or np.any(np.linalg.eigvalsh(cov) <= 0):
        raise ValueError("invalid Gaussian geometry")

    def metrics(cloud):
        dist = cKDTree(cloud).query(points[test])[0]
        return dict(points=len(cloud), rmse_m=float(np.sqrt(np.mean(dist**2))),
                    median_m=float(np.median(dist)), fraction_within_5cm=float(np.mean(dist <= .05)))

    arrays = dict(train_points=points[train], train_colors=colors[train], train_pixels=pixels[train],
                  test_points=points[test], test_pixels=pixels[test], gaussian_mu=mu,
                  gaussian_cov=cov, gaussian_alpha=alpha, gaussian_rgb=rgb_g)
    result = dict(passed=True, nominal_calibration=cal, coordinate_frame="base_link",
                  overlapping_pixels=len(points), train_points=len(train), test_points=len(test),
                  gaussian=metrics(mu), raw_cloud=metrics(points[train]), trained_renderer=False,
                  novel_view_validation=False, physical_robot_trials=0,
                  scope="Same-frame simulated RGB-D pixel holdout; native incremental Gaussian geometry only. Nominal SDF pinhole and camera offsets, approximate RGB visibility; no learned renderer, independent view, calibrated uncertainty or navigation efficacy.")
    return result, arrays


def main(robot_id="C23", evaluator=None, model_path=None, artifact_name="gaussians.npz"):
    if robot_id not in ("C23", "C24"):
        raise ValueError("unsupported RGB-D robot")
    if model_path is None:
        model_path = HERE / "model.sdf"
    if evaluator is None:
        evaluator = lambda rgb, depth, cal, out: evaluate(rgb, depth, cal)
    p = argparse.ArgumentParser(description=f"{robot_id} passive RGB-D research diagnostic")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--clearance", type=float, required=True)
    args = p.parse_args()
    if os.environ.get("ROS_DOMAIN_ID") != "76" or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE") != "LOCALHOST":
        p.error("isolated simulation only")
    if not math.isfinite(args.clearance) or args.clearance <= 0:
        p.error("invalid clearance")
    import rclpy
    from rclpy.node import Node
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import Image

    args.out.mkdir(parents=True, exist_ok=True)
    report = dict(id=robot_id, passed=False, actuation_commanded=False, physical_robot_trials=0)
    frames = {k: deque(maxlen=12) for k in ("rgb", "depth")}
    rejected = {k: 0 for k in frames}

    def collect(msg, kind):
        t = msg.header.stamp.sec*10**9 + msg.header.stamp.nanosec
        q = frames[kind]
        if msg.header.frame_id != kind+"_optical_frame" or t <= 0 or (q and t <= q[-1]["stamp_ns"]) or msg.height*msg.width > 2_000_000:
            rejected[kind] += 1
            return
        try:
            a = (rgb_array(msg.data,msg.height,msg.width,msg.step,msg.encoding) if kind == "rgb"
                 else depth_array(msg.data,msg.height,msg.width,msg.step,msg.encoding,msg.is_bigendian))
            q.append(dict(stamp_ns=t, array=a, encoding=msg.encoding,
                          sha256=hashlib.sha256(bytes(msg.data)).hexdigest()))
        except ValueError:
            rejected[kind] += 1

    rclpy.init()
    node = Node(robot_id.lower()+"_live_rgbd")
    try:
        subs = [node.create_subscription(Image, "/"+k, lambda m,k=k:collect(m,k), qos_profile_sensor_data)
                for k in frames]
        deadline = time.monotonic()+60
        pair = None
        while rclpy.ok() and time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=.1)
            pair = align(frames["rgb"],frames["depth"])
            if pair is not None:
                break
        if pair is None:
            raise RuntimeError("no synchronized RGB-D observations")
        a,b = pair
        np.savez_compressed(args.out/"observations.npz", rgb=a["array"], depth_m=b["array"])
        report.update(stamps_ns=[a["stamp_ns"],b["stamp_ns"]], synchronization_skew_ns=abs(a["stamp_ns"]-b["stamp_ns"]),
                      source_sha256={k:x["sha256"] for k,x in zip(frames,pair)},
                      source_encoding={k:x["encoding"] for k,x in zip(frames,pair)},
                      model_sdf_sha256=hashlib.sha256(model_path.read_bytes()).hexdigest())
        result, arrays = evaluator(a["array"],b["array"],calibration(model_path),args.out)
        np.savez_compressed(args.out/artifact_name, **arrays)
        report.update(result)
        json.dumps(report, allow_nan=False)
    except Exception as exc:
        report.update(passed=False, failure=f"{type(exc).__name__}: {exc}")
    finally:
        report["rejected_observations"] = rejected
        (args.out/"research.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        node.destroy_node()
        rclpy.try_shutdown()
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
