"""Actual ROS2 DDS C02 held-out prediction on verified recorded motion windows.

The worker receives only past-motion features, never the held-out residuals.
Ground truth stays in the evaluation process. No actuation.
"""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time

import numpy as np
import rclpy
from rclpy.node import Node
from std_msgs.msg import String

from eval_cross_session_calibration import (
    acquire, evaluate, pose_windows, proxy, upper_quantile,
    GlobalScaleCalibrator, QuantileBinCalibrator,
)

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/"scripts/dedicated_robot"))
from record_mission import stop_process

REQUEST="/c02/recorded/features"
RESPONSE="/c02/recorded/predictions"
LEVELS=(.5,.9,.95)


class FrozenModel:
    def __init__(self,train):
        if train.ndim!=2 or train.shape[1]!=7 or len(train)<50 or not np.isfinite(train).all():
            raise ValueError("invalid calibration data")
        cut=train[len(train)//2,0]
        fit=train[train[:,0]<cut-1.]
        cal=train[train[:,0]>cut+1.]
        if min(len(fit),len(cal))<20:
            raise ValueError("insufficient fit/calibration windows")
        self.global_scale=GlobalScaleCalibrator().fit(fit[:,4],proxy(fit))
        self.bins=QuantileBinCalibrator(n_bins=4).fit(fit[:,4],proxy(fit))
        scales=self.scales(cal)
        self.quantiles={name:{str(k):upper_quantile(cal[:,4]/v,k) for k in LEVELS}
                        for name,v in scales.items()}
        self.fixed={str(k):upper_quantile(cal[:,4],k) for k in LEVELS}

    def scales(self,rows):
        p=proxy(rows)
        return {"raw_proxy":p,"global_scale":self.global_scale.transform(p),
                "quantile_bin_scale":self.bins.transform(p)}

    def predict(self,features):
        if len(features)!=3 or not all(math.isfinite(x) and x>=0 for x in features):
            raise ValueError("invalid past-motion features")
        row=np.zeros((1,7))
        row[0,1:4]=features
        out={}
        for level in LEVELS:
            k=str(level)
            out["fixed_radius_"+k]=float(self.fixed[k])
            for name,p in self.scales(row).items():
                out[name+"_"+k]=float(p[0]*self.quantiles[name][k])
        if not all(math.isfinite(x) and x>=0 for x in out.values()):
            raise ValueError("invalid radius")
        return out


class Worker(Node):
    def __init__(self,model):
        super().__init__("c02_real_recorded_calibration_worker")
        self.model=model
        self.pub=self.create_publisher(String,RESPONSE,10)
        self.create_subscription(String,REQUEST,self.receive,10)

    def receive(self,msg):
        row=json.loads(msg.data)
        if set(row)!={"query_id","stamp_s","past_motion"} or not isinstance(row["query_id"],int):
            raise ValueError("unexpected held-out request field")
        result=dict(query_id=row["query_id"],stamp_s=row["stamp_s"],
                    radii_m=self.model.predict(row["past_motion"]),
                    scope="recorded_dataset_diagnostic",actuation_commanded=False)
        self.pub.publish(String(data=json.dumps(result,allow_nan=False)))


class Observer(Node):
    def __init__(self):
        super().__init__("c02_real_recorded_calibration_evaluator")
        self.pub=self.create_publisher(String,REQUEST,10)
        self.responses={}
        self.create_subscription(String,RESPONSE,self.receive,10)

    def receive(self,msg):
        row=json.loads(msg.data)
        key=row["query_id"]
        if key in self.responses:
            raise ValueError("duplicate response")
        self.responses[key]=row

    def until(self,condition,child,seconds):
        end=time.monotonic()+seconds
        while time.monotonic()<end and child.poll() is None:
            if condition():
                return
            rclpy.spin_once(self,timeout_sec=.05)
        if not condition():
            raise RuntimeError("DDS readiness/response deadline or worker exit")


def run_worker(model_path):
    train=np.loadtxt(model_path,delimiter=",")
    model=FrozenModel(train)
    rclpy.init()
    node=Worker(model)
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


def run_evaluator(args):
    args.out.mkdir(parents=True,exist_ok=False)
    report=dict(passed=False,physical_robot_trials=0,actual_ros2_dds=True,
        source="verified physical Dingo recordings",ground_truth_sent_to_worker=False,
        scope="recorded past-motion features to native C02 calibration worker; no sensor covariance claim or motion")
    child=node=None
    try:
        paths,sources,license_id=acquire(args.data)
        report.update(sources=sources,source_license=license_id)
        train,c1=pose_windows(paths["dynamics_0_bag"],paths["dynamics_0_gt"])
        test,c2=pose_windows(paths["lt_changes_0_bag"],paths["lt_changes_0_gt"])
        expected,reference=evaluate(train,test)
        report["source_counts"]={"fit_calibration":c1,"test":c2}
        report["offline_reference"]=expected
        # The worker file contains only training/calibration session; no test rows.
        model_path=args.out/"fit_calibration_only.csv"
        np.savetxt(model_path,train,delimiter=",")
        rclpy.init()
        node=Observer()
        with (args.out/"worker.log").open("w") as log:
            child=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),
                "--worker",str(model_path.resolve())],stdin=subprocess.DEVNULL,
                stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            node.until(lambda:node.pub.get_subscription_count()>0
                       and node.count_publishers(RESPONSE)>0,child,20)
            max_error=0.
            for i,row in enumerate(test):
                request=dict(query_id=i,stamp_s=float(row[0]),past_motion=row[1:4].tolist())
                node.pub.publish(String(data=json.dumps(request,allow_nan=False)))
                node.until(lambda:i in node.responses,child,5)
                response=node.responses[i]
                if (response["stamp_s"]!=request["stamp_s"] or response["actuation_commanded"]
                        or set(response["radii_m"])!=set(reference)):
                    raise ValueError("invalid DDS response")
                for name,pred in response["radii_m"].items():
                    error=abs(pred-float(reference[name][i]))
                    max_error=max(max_error,error)
                    if not math.isclose(pred,float(reference[name][i]),rel_tol=1e-10,abs_tol=1e-12):
                        raise ValueError("DDS model disagrees with offline reference")
            report.update(received=len(node.responses),expected=len(test),
                          max_radius_difference_m=max_error)
            report["coverage_from_dds"]={}
            for name in reference:
                values=np.asarray([node.responses[i]["radii_m"][name] for i in range(len(test))])
                report["coverage_from_dds"][name]=dict(covered=int((test[:,4]<=values).sum()),
                    n=len(test),mean_radius_m=float(values.mean()))
            report["passed"]=len(node.responses)==len(test) and child.poll() is None
            (args.out/"test_truth_evaluator_only.json").write_text(json.dumps(
                [{"query_id":i,"stamp_s":float(r[0]),"observed_error_m":float(r[4])}
                 for i,r in enumerate(test)],allow_nan=False)+"\n")
    except (OSError,ValueError,RuntimeError,KeyError) as exc:
        report["blocker"]=f"{type(exc).__name__}: {exc}"
    finally:
        if child is not None:
            report["worker_shutdown"]=stop_process(child)
        if node is not None:
            (args.out/"dds_predictions.json").write_text(json.dumps(node.responses,allow_nan=False)+"\n")
            node.destroy_node()
            rclpy.try_shutdown()
        (args.out/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        print(json.dumps({k:v for k,v in report.items() if k!="offline_reference"}),flush=True)
    return 0 if report["passed"] else 1


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker",type=Path)
    parser.add_argument("--data",type=Path)
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    if os.environ.get("ROS_DOMAIN_ID")!="76" or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")!="LOCALHOST":
        parser.error("isolated recorded replay only")
    if args.worker:
        run_worker(args.worker)
        return 0
    if not args.data or not args.out:
        parser.error("--data and --out are required")
    return run_evaluator(args)


if __name__=="__main__":
    raise SystemExit(main())
