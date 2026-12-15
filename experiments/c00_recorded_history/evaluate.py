"""C00 observational history ablation on actual LILocBench LiDAR sessions.

Fit on dynamics_0, test on lt_changes_0; mapping poses fix grid geometry.
No synthetic closures, no fabricated future labels, no actuation.
"""
from __future__ import annotations

import argparse
from bisect import bisect_right
from collections import Counter
import csv
import hashlib
import json
import math
from pathlib import Path
import sys
from urllib.request import urlopen

import numpy as np
from rosbags.highlevel import AnyReader

ROOT=Path(__file__).resolve().parents[2]
for p in (ROOT,ROOT/"contributions/04_irreversibility_returnability/code",
          ROOT/"contributions/04_irreversibility_returnability/experiments"):
    sys.path.insert(0,str(p))
from dynnav.mapping.occupancy_grid import OccupancyBeliefGrid, OccupancyGridMetadata, PlanarLaserScan  # noqa: E402
from eval_recorded_scene_returnability import read_poses  # noqa: E402
from scripts.audit_recorded_dingo_header_tf import stamp_ns  # noqa: E402
from scripts.project_dingo_lidar_odom_offline import rotate, transform_point  # noqa: E402
from scripts.recorded_dingo_mapping_planner import read_direct_dynamic_tf  # noqa: E402
from history_core import examples, fit_predict, scores  # noqa: E402

WINDOW_S=20
SCAN_STRIDE=5
BEAM_STRIDE=10
TOLERANCE_NS=100_000_000
SEQUENCES=("dynamics_0","lt_changes_0")
SOURCE_KEYS=("mapping_gt","dynamics_0_bag","dynamics_0_gt","lt_changes_0_bag","lt_changes_0_gt")


def acquire(root):
    registry=json.loads((ROOT/"docs/lilocbench_common_sources.json").read_text())
    root.mkdir(parents=True,exist_ok=True)
    files={}
    sources={}
    for key in SOURCE_KEYS:
        item=registry["files"][key]
        expected=item["sha256"]
        if not isinstance(expected,str) or len(expected)!=64:
            raise ValueError("missing frozen SHA256 "+key)
        path=root/item["local"]
        if not path.exists():
            temp=path.with_suffix(".partial")
            try:
                with urlopen(item["uri"],timeout=240) as src,temp.open("wb") as out:
                    if not src.geturl().startswith("https://www.ipb.uni-bonn.de/"):
                        raise ValueError("unexpected source redirect")
                    for block in iter(lambda:src.read(1024*1024),b""):
                        out.write(block)
                        if out.tell()>250_000_000:
                            raise ValueError("unexpected source size")
                temp.replace(path)
            finally:
                temp.unlink(missing_ok=True)
        digest=hashlib.sha256()
        with path.open("rb") as f:
            for block in iter(lambda:f.read(1024*1024),b""):
                digest.update(block)
        size=path.stat().st_size
        if digest.hexdigest()!=expected or (item["bytes"] is not None and size!=item["bytes"]):
            raise ValueError("pinned source mismatch "+key)
        files[key]=path
        sources[key]=dict(uri=item["uri"],sha256=expected,bytes=size)
    return files,sources,registry["license"]


def prior_index(times, stamp, tolerance):
    i=bisect_right(times,stamp)-1
    return i if i>=0 and 0<=stamp-times[i]<=tolerance else None


def reconstruct_windows(bag,poses,meta):
    pose_times=[round(t*1e9) for t,_,_ in poses]
    transforms=sorted(read_direct_dynamic_tf(bag),key=lambda t:t.header_ns)
    tf_times=[t.header_ns for t in transforms]
    if not transforms:
        raise ValueError("no direct dynamic laser TF")
    origin_ns=pose_times[0]
    span=WINDOW_S*10**9
    counts=Counter()
    windows={}
    current=None
    belief=None
    mapped=0

    def finish():
        if belief is not None:
            prob=belief.probability_grid()
            labels=np.full(prob.shape,-1,dtype=np.int8)
            labels[belief.observed_mask&(prob<=.35)]=0
            labels[belief.observed_mask&(prob>=.65)]=1
            windows[current]=(labels,mapped)

    with AnyReader([bag]) as reader:
        con=[c for c in reader.connections if c.topic=="/laser_scan_front/scan"
             and c.msgtype.endswith("/LaserScan")]
        if len(con)!=1:
            raise ValueError("expected one recorded front laser")
        last_stamp=None
        for connection,_,raw in reader.messages(connections=con):
            i=counts["all_scans"]
            counts["all_scans"]+=1
            if i%SCAN_STRIDE:
                continue
            counts["selected"]+=1
            scan=reader.deserialize(raw,connection.msgtype)
            if scan.header.frame_id.lstrip("/")!="scan_front_link":
                raise ValueError("unexpected frame")
            ns=stamp_ns(scan.header.stamp)
            if ns is None or ns<origin_ns:
                counts["invalid_or_early_stamp"]+=1
                continue
            if last_stamp is not None and ns<=last_stamp:
                counts["nonadvancing_stamp"]+=1
                continue
            last_stamp=ns
            window=(ns-origin_ns)//span
            if window!=current:
                finish()
                current=window
                belief=OccupancyBeliefGrid(meta)
                mapped=0
            pi=prior_index(pose_times,ns,TOLERANCE_NS)
            ti=prior_index(tf_times,ns,TOLERANCE_NS)
            if pi is None or ti is None:
                counts["no_prior_pose_or_tf"]+=1
                continue
            _,pos,q=poses[pi]
            tf=transforms[ti]
            normal=rotate(rotate((0.,0.,1.),tf.quaternion),q)
            if normal[2]<math.cos(math.radians(5)):
                counts["tilt_rejected"]+=1
                continue
            xy=transform_point(tf.translation,pos,q)
            forward=rotate(rotate((1.,0.,0.),tf.quaternion),q)
            if belief.world_to_grid(xy[:2]) is None:
                counts["outside_grid"]+=1
                continue
            ranges=tuple(float(v) if math.isfinite(v) and scan.range_min<=v<=scan.range_max
                         else float("nan") for v in scan.ranges[::BEAM_STRIDE])
            sample=PlanarLaserScan(ranges,float(scan.angle_min),
                float(scan.angle_increment)*BEAM_STRIDE,float(scan.range_min),float(scan.range_max),ns/1e9)
            stat=belief.update_scan(xy[:2],math.atan2(forward[1],forward[0]),sample)
            if stat.processed_beams:
                mapped+=1
                counts["mapped"]+=1
                counts["processed_beams"]+=stat.processed_beams
            else:
                counts["no_beams"]+=1
    finish()
    summaries=[dict(window=int(k),mapped_scans=n,free=int((a==0).sum()),
                    occupied=int((a==1).sum()),unknown_or_ambiguous=int((a<0).sum()))
               for k,(a,n) in sorted(windows.items())]
    return windows,dict(counts),summaries


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--route-report",type=Path,default=None)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    files,sources,license_id=acquire(args.data)
    report=dict(passed=False,contribution="C00",dataset="LILocBench",
        evidence_class="real_recorded_observational_history_prediction_not_action_triggered_hazard",
        sources=sources,source_license=license_id,physical_robot_trials=0,
        fit_session=SEQUENCES[0],test_session=SEQUENCES[1],same_site=True,
        observed_action_triggered_hazards=0,synthetic_closures=0,
        core_planner_executed=False,clock_sync_validated=False,extrinsics_validated=False,
        protocol=dict(window_s=WINDOW_S,scan_stride=SCAN_STRIDE,beam_stride=BEAM_STRIDE,
            max_prior_numeric_header_gap_ms=100,free_probability_max=.35,occupied_probability_min=.65,
            minimum_mapped_scans_per_window=4,shrinkage_strength=10.),
        scope="next-window scan-derived occupancy at currently free cells; previous window is history. Unknown excluded; not ground truth, causal closure, or return-feasibility label.")
    try:
        # Extent is fixed only from the published mapping trajectory.
        mapping=read_poses(files["mapping_gt"])
        xy=np.asarray([r[1][:2] for r in mapping])
        lower=np.floor(xy.min(0)-10)
        upper=np.ceil(xy.max(0)+10)
        w,h=(int(math.ceil(v/.2)) for v in upper-lower)
        if w*h>500_000:
            raise ValueError("oversized map")
        meta=OccupancyGridMetadata(w,h,.2,float(lower[0]),float(lower[1]),"public_gt")
        report["geometry"]=dict(width=w,height=h,resolution_m=.2,origin_xy_m=lower.tolist())
        arrays=[]
        route_windows=None
        report["sessions"]={}
        for seq in SEQUENCES:
            windows,counts,summaries=reconstruct_windows(files[seq+"_bag"],read_poses(files[seq+"_gt"]),meta)
            if seq==SEQUENCES[1]:
                route_windows=windows
            rows=examples(windows)
            arrays.append(rows)
            report["sessions"][seq]=dict(scan_counts=counts,windows=summaries,n=len(rows),
                positives=int(rows[:,3].sum()),history_occupied_rows=int(rows[:,2].sum()))
        train,test=arrays
        for seq,rows in zip(SEQUENCES,arrays,strict=True):
            with (args.out/(seq+"_derived_labels.csv")).open("w",newline="") as f:
                writer=csv.writer(f)
                writer.writerow(("decision_window","cell_id","prior_occupied","next_occupied"))
                writer.writerows(rows.tolist())
        if any(len(a)<100 or len(np.unique(a[:,3]))!=2 or len(np.unique(a[:,2]))!=2 for a in arrays):
            raise ValueError("insufficient two-class outcome/history support; retain blocked result")
        predictions,fit=fit_predict(train,test,w*h)
        report["fit_summary"]=fit
        report["metrics"]={k:scores(test[:,3],p) for k,p in predictions.items()}
        report["per_test_window"]=[]
        for t in np.unique(test[:,0]):
            mask=test[:,0]==t
            report["per_test_window"].append(dict(window=int(t),
                metrics={k:scores(test[mask,3],p[mask]) for k,p in predictions.items()}))
        with (args.out/"test_predictions.csv").open("w",newline="") as f:
            writer=csv.writer(f)
            writer.writerow(("decision_window","cell_id","prior_occupied","next_occupied",*predictions))
            writer.writerows([*row.tolist(),*(float(p[i]) for p in predictions.values())]
                             for i,row in enumerate(test))
        report["passed"]=True
    except (ValueError,RuntimeError) as exc:
        report["blocker"]=f"{type(exc).__name__}: {exc}"
    finally:
        (args.out/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        print(json.dumps({k:v for k,v in report.items() if k not in ("sessions","per_test_window")}),flush=True)
    if report["passed"] and args.route_report is not None:
        from route_evaluation import evaluate_routes
        try:
            routes=evaluate_routes(train,route_windows)
        except (ValueError,RuntimeError) as exc:
            routes=dict(passed=False,blocker=f"{type(exc).__name__}: {exc}",physical_dynnav_trials=0)
        routes.update(sources=sources,geometry=report["geometry"],fit_session=SEQUENCES[0],test_session=SEQUENCES[1])
        args.route_report.write_text(json.dumps(routes,indent=2,allow_nan=False)+"\n")
        return 0 if routes["passed"] else 1
    return 0 if report["passed"] else 1


if __name__=="__main__":
    raise SystemExit(main())
