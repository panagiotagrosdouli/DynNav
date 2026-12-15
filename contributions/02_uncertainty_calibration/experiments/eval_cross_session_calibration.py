"""C02 cross-session error-radius calibration on pinned LILocBench recordings.

No sensor covariance, clock synchronization, exchangeability or safety guarantee.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
import sys

import numpy as np
from rosbags.highlevel import AnyReader

ROOT=Path(__file__).resolve().parents[3]
for p in (ROOT,ROOT/"experiments",ROOT/"experiments/c00_recorded_history",
          ROOT/"contributions/02_uncertainty_calibration/code"):
    sys.path.insert(0,str(p))
from lilocbench_common_core import windows, upper_quantile
from evaluate import acquire, read_poses
from uncertainty_calibrator import GlobalScaleCalibrator, QuantileBinCalibrator, ece_abs_error
from scripts.audit_recorded_dingo_header_tf import stamp_ns
from radius_scores import radius_diagnostics, motion_strata


def yaw(q):
    x,y,z,w=map(float,q)
    n=math.sqrt(x*x+y*y+z*z+w*w)
    if not math.isfinite(n) or not .99<=n<=1.01:
        raise ValueError("invalid quaternion")
    x,y,z,w=x/n,y/n,z/n,w/n
    return math.atan2(2*(w*z+x*y),1-2*(y*y+z*z))


def pose_windows(bag,gt_path):
    odom=[]
    with AnyReader([bag]) as reader:
        con=[c for c in reader.connections if c.topic=="/dingo_velocity_controller/odom"
             and c.msgtype.endswith("/Odometry")]
        if len(con)!=1:
            raise ValueError("expected one recorded odometry stream")
        for c,_,raw in reader.messages(connections=con):
            m=reader.deserialize(raw,c.msgtype)
            if (m.header.frame_id.lstrip("/"),m.child_frame_id.lstrip("/"))!=("odom","base_link"):
                raise ValueError("unexpected odometry frame")
            ns=stamp_ns(m.header.stamp)
            if ns is None:
                raise ValueError("invalid odometry stamp")
            p,q=m.pose.pose.position,m.pose.pose.orientation
            odom.append([ns/1e9,p.x,p.y,yaw((q.x,q.y,q.z,q.w))])
    gt=[[t,p[0],p[1],yaw(q)] for t,p,q in read_poses(gt_path)]
    rows,attempts=windows(odom,gt,horizon=1.,tolerance=.1)
    return rows,dict(odom_rows=len(odom),gt_rows=len(gt),attempted=attempts,accepted=len(rows))


def proxy(rows):
    # Declared motion-based magnitude proxy in metres, not a sensor sigma.
    # Previous 1s body-frame speeds only; future displacement is never a feature.
    return .005+.05*np.hypot(rows[:,1],rows[:,2])+.01*rows[:,3]


def evaluate(train_session,test):
    if (train_session.ndim!=2 or test.ndim!=2 or train_session.shape[1]!=7
            or test.shape[1]!=7 or not np.isfinite(train_session).all()
            or not np.isfinite(test).all() or min(len(train_session),len(test))<50):
        raise ValueError("insufficient valid independent-session windows")
    if any(np.any(np.diff(a[:,0])<=0) or np.any(a[:,1:5]<0) for a in (train_session,test)):
        raise ValueError("invalid chronological motion rows")
    cut=train_session[int(.5*len(train_session)),0]
    fit=train_session[train_session[:,0]<cut-1.]
    cal=train_session[train_session[:,0]>cut+1.]
    if min(len(fit),len(cal))<20:
        raise ValueError("insufficient purged fit/calibration windows")
    global_scale=GlobalScaleCalibrator().fit(fit[:,4],proxy(fit))
    bins=QuantileBinCalibrator(n_bins=4).fit(fit[:,4],proxy(fit))
    cal_scales={"raw_proxy":proxy(cal),"global_scale":global_scale.transform(proxy(cal)),
                "quantile_bin_scale":bins.transform(proxy(cal))}
    test_scales={"raw_proxy":proxy(test),"global_scale":global_scale.transform(proxy(test)),
                 "quantile_bin_scale":bins.transform(proxy(test))}
    result=dict(fit_count=len(fit),calibration_count=len(cal),purged_count=len(train_session)-len(fit)-len(cal),
                test_count=len(test),fit_cutoff_s=float(cut),
                global_scale=float(global_scale.scale),bin_edges=bins.edges_.tolist(),
                bin_scales=bins.scales_.tolist(),test_mae_m=float(test[:,4].mean()),methods={})
    predictions={}
    threshold,strata=motion_strata(np.hypot(fit[:,1],fit[:,2]),np.hypot(test[:,1],test[:,2]))
    result["diagnostic_protocol"]=dict(speed_boundary_m_s=threshold,
        boundary_source="fit session median",score="upper quantile pinball loss in metres",
        interval_scope="descriptive held-out residual magnitude; no exchangeability guarantee")
    for name,p in test_scales.items():
        result["methods"][name]=dict(test_magnitude_ece_m=ece_abs_error(test[:,4],p),
                                       test_magnitude_mean_m=float(p.mean()))
    result["methods"]["fixed_radius"]={}
    for level in (.5,.9,.95):
        radii={"fixed_radius":np.full(len(test),upper_quantile(cal[:,4],level))}
        for name,p in test_scales.items():
            q=upper_quantile(cal[:,4]/cal_scales[name],level)
            radii[name]=p*q
        for name,r in radii.items():
            if not np.isfinite(r).all() or np.any(r<0):
                raise ValueError("invalid radius")
            diagnostics=radius_diagnostics(test[:,4],r,level)
            diagnostics["nominal_gap"]=diagnostics["coverage"]-level
            diagnostics["by_motion_stratum"]={
                key:radius_diagnostics(test[mask,4],r[mask],level) if mask.any() else {"n":0}
                for key,mask in strata.items()}
            result["methods"][name][str(level)]=diagnostics
            predictions[f"{name}_{level}"]=r
    # A positive global multiplier cancels in normalized split-quantile
    # calibration; do not treat these as independent interval improvements.
    result["global_scale_radius_equivalence"]={
        str(level):float(np.max(np.abs(predictions[f"raw_proxy_{level}"]-
                                       predictions[f"global_scale_{level}"])))
        for level in (.5,.9,.95)}
    return result,predictions


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    report=dict(passed=False,contribution="C02",physical_robot_trials=0,
        fit_and_calibration_session="dynamics_0",test_session="lt_changes_0",
        source_header_tolerance_s=.1,window_horizon_s=1.,window_stride_s=2.,
        same_site=True,clock_sync_validated=False,extrinsics_validated=False,
        scope="body-frame relative displacement residual radius; same-site session holdout, not calibrated covariance or guaranteed coverage")
    try:
        paths,sources,license_id=acquire(args.data)
        report.update(sources=sources,source_license=license_id)
        train,counts=pose_windows(paths["dynamics_0_bag"],paths["dynamics_0_gt"])
        test,held=pose_windows(paths["lt_changes_0_bag"],paths["lt_changes_0_gt"])
        report["source_counts"]={"dynamics_0":counts,"lt_changes_0":held}
        for name,rows in (("fit_calibration",train),("test",test)):
            np.savetxt(args.out/(name+"_windows.csv"),rows,delimiter=",",
                       header="t,abs_vx,abs_vy,abs_yaw_rate,error_m,gt_x,gt_y",comments="")
        metrics,predictions=evaluate(train,test)
        report["evaluation"]=metrics
        with (args.out/"test_radii.csv").open("w",newline="") as stream:
            writer=csv.writer(stream)
            writer.writerow(("time_s","observed_error_m",*predictions))
            writer.writerows([float(row[0]),float(row[4]),*(float(p[i]) for p in predictions.values())]
                             for i,row in enumerate(test))
        report["passed"]=True
    except (OSError,ValueError,RuntimeError) as exc:
        report["blocker"]=f"{type(exc).__name__}: {exc}"
    finally:
        (args.out/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        print(json.dumps(report,allow_nan=False),flush=True)
    return 0 if report["passed"] else 1


if __name__=="__main__":
    raise SystemExit(main())
