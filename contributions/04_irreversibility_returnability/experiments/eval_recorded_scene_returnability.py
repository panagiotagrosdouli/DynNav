"""C04 offline topology comparison of two genuine LILocBench recordings.

Require the existing pinned source digests, including direct CLI runs. Both maps
use public base_link ground truth and recorded direct laser TF. No interventions
are fabricated and no executed return, certified clock alignment, or safety
claim is made.
"""
from __future__ import annotations

import sys
from pathlib import Path

# Folders of the repository modules imported below.
sys.path.extend(str(Path(__file__).resolve().parents[3] / folder) for folder in (
    ".",
    "contributions/03_belief_risk_planning/experiments",
    "contributions/04_irreversibility_returnability/code",
))

import argparse
import hashlib
import json
import math
from bisect import bisect_left
from collections import Counter

import numpy as np
from dynnav.mapping.occupancy_grid import (
    OccupancyBeliefGrid,
    OccupancyGridMetadata,
    PlanarLaserScan,
)
from eval_real_office_returnability import return_distances
from returnability_map import compute_return_cost_grid
from rosbags.highlevel import AnyReader
from scripts.audit_recorded_dingo_header_tf import stamp_ns
from scripts.project_dingo_lidar_odom_offline import quaternion, rotate, transform_point
from scripts.recorded_dingo_mapping_planner import read_direct_dynamic_tf


def read_poses(path):
    rows = []
    for line in path.read_text().splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        v = tuple(float(x) for x in line.split())
        if len(v) != 8 or not all(math.isfinite(x) for x in v):
            raise ValueError("Invalid official TUM pose")
        if rows and v[0] <= rows[-1][0]:
            raise ValueError("Nonmonotonic ground truth")
        rows.append((v[0], v[1:4], quaternion(v[4:])))
    if len(rows) < 100:
        raise ValueError("Insufficient ground truth")
    return rows


def nearest(times, t, tolerance):
    i = bisect_left(times, t)
    choices = [j for j in (i-1, i) if 0 <= j < len(times)]
    if not choices:
        return None
    j = min(choices, key=lambda x: (abs(times[x]-t), x))
    return j if abs(times[j]-t) <= tolerance else None


def reconstruct(bag, poses, meta):
    belief = OccupancyBeliefGrid(meta)
    times = [p[0] for p in poses]
    transforms = sorted(read_direct_dynamic_tf(bag), key=lambda t: t.header_ns)
    tf_times = [t.header_ns for t in transforms]
    counts = Counter()
    with AnyReader([bag]) as reader:
        connections = [c for c in reader.connections if c.topic == "/laser_scan_front/scan"
                       and c.msgtype.endswith("/LaserScan")]
        if len(connections) != 1 or not transforms:
            raise ValueError("Missing official front laser or direct dynamic TF")
        for conn, _, raw in reader.messages(connections=connections):
            index = counts["all_scans"]
            counts["all_scans"] += 1
            if index % 20:
                continue
            counts["selected"] += 1
            scan = reader.deserialize(raw, conn.msgtype)
            if scan.header.frame_id.lstrip("/") != "scan_front_link":
                raise ValueError("Unexpected scan frame")
            ns = stamp_ns(scan.header.stamp)
            if ns is None:
                counts["invalid_stamp"] += 1
                continue
            pi = nearest(times, ns/1e9, .1)
            ti = nearest(tf_times, ns, 100_000_000)
            if pi is None or ti is None:
                counts["unmatched_pose_or_tf"] += 1
                continue
            _, pos, q = poses[pi]
            tf = transforms[ti]
            normal = rotate(rotate((0.,0.,1.), tf.quaternion), q)
            if normal[2] < math.cos(math.radians(5)):
                counts["tilt_rejected"] += 1
                continue
            origin = transform_point(tf.translation, pos, q)
            forward = rotate(rotate((1.,0.,0.), tf.quaternion), q)
            if belief.world_to_grid(origin[:2]) is None:
                counts["outside_grid"] += 1
                continue
            ranges = tuple(float(v) if math.isfinite(v) and scan.range_min <= v <= scan.range_max
                           else float("nan") for v in scan.ranges[::10])
            scan2 = PlanarLaserScan(ranges, float(scan.angle_min), float(scan.angle_increment)*10,
                                    float(scan.range_min), float(scan.range_max), ns/1e9)
            stat = belief.update_scan(origin[:2], math.atan2(forward[1],forward[0]), scan2)
            if stat.processed_beams:
                counts["mapped"] += 1
                counts["processed_beams"] += stat.processed_beams
            else:
                counts["no_beams"] += 1
    if not counts["mapped"]:
        raise ValueError("No usable real scan observations")
    return belief, dict(counts)


def compare_topology(before, after, anchors):
    if before.metadata != after.metadata:
        raise ValueError("Common geometry required")
    p, q = before.probability_grid(), after.probability_grid()
    prior_free = before.observed_mask & (p <= .35)
    later_free = after.observed_mask & (q <= .35)
    later_blocked = after.observed_mask & (q >= .65)
    lost = prior_free & later_blocked
    # Optimistic update retains prior-free cells unless later observed blocked;
    # strict update requires both maps to observe free. Neither is ground truth.
    optimistic = prior_free & ~later_blocked
    strict = prior_free & later_free
    rows = []
    for base in anchors:
        x,y = base
        if not before.in_bounds(base) or not prior_free[y,x]:
            rows.append({"base":base,"status":"prior_base_not_free"})
            continue
        d0 = return_distances(prior_free, base)
        masks = {"prior":prior_free, "observed_block_only":optimistic, "common_free_only":strict}
        counts = {}
        for name, mask in masks.items():
            if not mask[y,x]:
                counts[name] = {"base_admissible":False,"reachable_cells":None}
                continue
            d = return_distances(mask, base)
            # Exercise original C04 returnability Dijkstra, independent BFS check.
            cost = compute_return_cost_grid(mask, np.zeros(mask.shape), (y,x))
            reach = d >= 0
            if not np.array_equal(reach, cost < 5e8) or not np.allclose(cost[reach], d[reach]):
                raise AssertionError("C04 Dijkstra differs from BFS")
            counts[name] = {"base_admissible":True,"reachable_cells":int(reach.sum()),
                            "prior_reachable_cells_now_unreachable":int(((d0>=0)&~reach).sum())}
        lower=counts["common_free_only"]["reachable_cells"] or 0
        upper=counts["observed_block_only"]["reachable_cells"] or 0
        initial=counts["prior"]["reachable_cells"]
        if not 0 <= lower <= upper <= initial:
            raise AssertionError("return-connectivity nesting violated")
        rows.append({"base":base,"status":"evaluated","graphs":counts,
                     "later_base_observation":"free" if later_free[y,x] else
                         "occupied" if later_blocked[y,x] else "unknown_or_ambiguous",
                     "prior_graph_reachable_fraction_bounds":[lower/initial,upper/initial],
                     "prior_graph_loss_fraction_bounds":[1-upper/initial,1-lower/initial]})
    return {"prior_free_cells":int(prior_free.sum()),"later_free_cells":int(later_free.sum()),
            "prior_free_later_occupied_cells":int(lost.sum()),
            "prior_free_later_free_cells":int(strict.sum()),
            "prior_free_later_unknown_or_ambiguous_cells":int((prior_free&~later_free&~later_blocked).sum()),
            "anchors":rows}


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1024*1024), b""):
            h.update(b)
    return h.hexdigest()


def verify_sources(files, pins_path):
    """Require the registered sizes and hashes before parsing source recordings."""
    pins=json.loads(pins_path.read_text(encoding="utf-8"))["files"]
    result={}
    for name,path in files.items():
        pin=pins[name.replace("changed_","lt_changes_0_")]
        actual={"sha256":sha(path),"bytes":path.stat().st_size}
        if actual["sha256"]!=pin["sha256"] or actual["bytes"]!=pin["bytes"]:
            raise ValueError("original source differs from registered pin: "+name)
        result[name]=actual
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("mapping_bag","mapping_gt","changed_bag","changed_gt"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--output",type=Path,required=True)
    args = parser.parse_args()
    files = {name:getattr(args,name) for name in ("mapping_bag","mapping_gt","changed_bag","changed_gt")}
    source = verify_sources(files,Path(__file__).resolve().parents[3]/"docs/lilocbench_common_sources.json")
    mapping, changed = read_poses(args.mapping_gt), read_poses(args.changed_gt)
    xy = np.asarray([p[1][:2] for p in mapping])
    lower = np.floor(xy.min(axis=0)-10)
    upper = np.ceil(xy.max(axis=0)+10)
    width,height = (int(math.ceil(v/.2)) for v in upper-lower)
    if width*height > 500_000:
        raise ValueError("Unexpected map extent")
    meta = OccupancyGridMetadata(width,height,.2,float(lower[0]),float(lower[1]),"public_gt")
    before,c0 = reconstruct(args.mapping_bag,mapping,meta)
    after,c1 = reconstruct(args.changed_bag,changed,meta)
    # Anchors fixed by mapping trajectory fractions, not by changed-map outcomes.
    anchors = [before.world_to_grid(mapping[int((len(mapping)-1)*f)][1][:2])
               for f in (.1,.3,.5,.7,.9)]
    result = compare_topology(before,after,anchors)
    report = {
        "contribution":"C04","evidence_class":"real_recorded_cross_sequence_topology_diagnostic",
        "dataset":"LILocBench","sequences":["mapping","lt_changes_0"],
        "source_license":"CC-BY-NC-SA-4.0","source_hashes_first_acquisition":source,
        "registered_source_pins_verified":True,
        "connectivity_bounds_scope":"Restricted to prior-free graph; strict assumes unobserved cells unavailable, optimistic retains them unless observed occupied. Not physical returnability.",
        "public_ground_truth_frame":"base_link poses in common global frame per dataset authors",
        "map_shape":[height,width],"origin_xy_m":lower.tolist(),"resolution_m":.2,
        "scan_stride":20,"beam_stride":10,"nearest_numeric_header_tolerance_ms":100,
        "scan_counts":{"mapping":c0,"lt_changes_0":c1},
        "physical_robot_trials":0,"action_triggered_change_observed":False,
        "clock_sync_validated":False,"extrinsics_validated":False,"deskew_performed":False,
        "limitations":"Observed scan-derived labels, model-dependent occupancy; unknown is distinct from blocked. No causal or physical return inference.",
        **result,
    }
    args.output.parent.mkdir(parents=True,exist_ok=True)
    encoded=json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n"
    args.output.write_text(encoded)
    print(encoded)
    if not (result["prior_free_later_free_cells"]+result["prior_free_later_occupied_cells"]):
        raise RuntimeError("No decisive common observation")


if __name__=="__main__":
    main()
