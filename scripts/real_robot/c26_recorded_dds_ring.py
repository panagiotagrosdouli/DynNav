"""C26: five independent ROS2 processes, original MR.CLAM positions, no actuation.

A synchronous ring averaging replay, not Byzantine agreement or physical network
measurement. Each worker reads only its own initial positions. Missing-message
test suppresses one replay message deliberately; it is not a recorded fault.
"""
import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen

import numpy as np

ROOT=Path(__file__).resolve().parents[2]
N=5
ROUNDS=20
SAMPLES=12

def topic(i):
    if not 0<=i<N:raise ValueError("invalid agent")
    return f"/c26_recorded/ring/agent_{i}"

def neighbors(i):
    return ((i-1)%N,(i+1)%N)

def acquire():
    source=json.loads((ROOT/"evidence/dataset_program_c19_c26_c27_2026-12-14.json").read_text())["sources"]
    rows=sorted((s for s in source if s["group"]=="mrclam"),key=lambda s:s["path"])
    if len(rows)!=N:raise ValueError("source count")
    tables=[];provenance=[]
    for s in rows:
        url=f"https://raw.githubusercontent.com/{s['repository']}/{s['revision']}/{s['path']}"
        with urlopen(url,timeout=120) as f:raw=f.read(s["bytes"]+1)
        if len(raw)!=s["bytes"] or hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()!=s["git_blob"]:
            raise ValueError("source mismatch")
        t=np.loadtxt(raw.decode().splitlines())
        if t.ndim!=2 or t.shape[1]!=4 or not np.isfinite(t).all() or not (np.diff(t[:,0])>0).all():
            raise ValueError("invalid pose file")
        tables.append(t);provenance.append(dict(s,observed_sha256=hashlib.sha256(raw).hexdigest(),rows=len(t)))
    lo=math.ceil(max(t[0,0] for t in tables));hi=math.floor(min(t[-1,0] for t in tables))
    candidates=np.arange(lo,hi+1,dtype=float);valid=np.ones(len(candidates),dtype=bool)
    indices=[]
    for t in tables:
        ix=np.searchsorted(t[:,0],candidates,side="right")-1
        valid&=(ix>=0)&(candidates-t[np.maximum(ix,0),0]<=.25)
        indices.append(ix)
    selected=np.flatnonzero(valid)
    if len(selected)<SAMPLES:raise ValueError("insufficient common causal samples")
    selected=selected[np.linspace(0,len(selected)-1,SAMPLES,dtype=int)]
    values=np.stack([t[ix[selected],1:3] for t,ix in zip(tables,indices, strict=False)])
    stamps=np.stack([t[ix[selected],0] for t,ix in zip(tables,indices, strict=False)])
    return values,dict(sources=provenance,query_times_s=candidates[selected].tolist(),
        observed_source_times_s=stamps.tolist(),initial_xy_m=values.tolist(),max_numeric_age_s=float((candidates[selected]-stamps).max()))

def worker(i,input_path,output_path,drop):
    import rclpy
    from rclpy.node import Node
    from std_msgs.msg import Float64MultiArray
    rclpy.init();node=Node(f"c26_recorded_agent_{i}")
    state=np.asarray(json.loads(input_path.read_text()),dtype=float)
    report=dict(agent=i,pid=os.getpid(),passed=False,trace=[state.tolist()],receipts=[],suppressed_rounds=[])
    inbox={}
    pub=node.create_publisher(Float64MultiArray,topic(i),64)
    def receive(j,m):
        a=np.asarray(m.data,dtype=float)
        if a.shape!=(1+2*SAMPLES,) or not np.isfinite(a).all() or a[0]!=int(a[0]) or not 0<=a[0]<ROUNDS:return
        key=(int(a[0]),j);v=a[1:].reshape(SAMPLES,2)
        if key in inbox:
            if not np.array_equal(inbox[key],v):report["conflicting_duplicate"]=True
            return
        inbox[key]=v;report["receipts"].append(dict(round=key[0],sender=j,values=v.tolist()))
    subs=[node.create_subscription(Float64MultiArray,topic(j),lambda m,j=j:receive(j,m),64) for j in neighbors(i)]
    def wait(predicate,seconds):
        end=time.monotonic()+seconds
        while not predicate() and time.monotonic()<end:rclpy.spin_once(node,timeout_sec=.05)
        if not predicate():raise TimeoutError("missing neighbor/discovery deadline")
    try:
        if state.shape!=(SAMPLES,2) or not np.isfinite(state).all():raise ValueError("invalid own input")
        wait(lambda:pub.get_subscription_count()==2 and all(s.get_publisher_count()==1 for s in subs),30)
        for k in range(ROUNDS):
            if drop and i==0 and k==3:report["suppressed_rounds"].append(k)
            else:
                m=Float64MultiArray();m.data=[float(k),*state.ravel().tolist()];pub.publish(m)
            wait(lambda:all((k,j) in inbox for j in neighbors(i)),5)
            if report.get("conflicting_duplicate"):raise ValueError("conflicting duplicate")
            state=(state+inbox[(k,neighbors(i)[0])]+inbox[(k,neighbors(i)[1])])/3.
            report["trace"].append(state.tolist())
        report["passed"]=len(report["receipts"])==2*ROUNDS
    except Exception as e:report["failure"]=f"{type(e).__name__}: {e}"
    finally:
        output_path.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        # Give reliable DDS time to finish delivery before destroying writers.
        until=time.monotonic()+1.
        while time.monotonic()<until:rclpy.spin_once(node,timeout_sec=.05)
        node.destroy_node();rclpy.try_shutdown()
    return 0 if report["passed"] else 1

def trial(root,values,drop):
    root.mkdir(parents=True,exist_ok=True)
    jobs=[];logs=[]
    try:
        for i in range(N):
            inp=root/f"input_{i}.json";out=root/f"agent_{i}.json"
            inp.write_text(json.dumps(values[i].tolist()))
            log=(root/f"agent_{i}.log").open("w");logs.append(log)
            args=[sys.executable,str(Path(__file__).resolve()),"--agent",str(i),"--input",str(inp),"--output",str(out)]
            if drop:args.append("--drop")
            jobs.append(subprocess.Popen(args,stdout=log,stderr=subprocess.STDOUT))
        deadline=time.monotonic()+85
        for p in jobs:p.wait(timeout=max(1,deadline-time.monotonic()))
    finally:
        for p in jobs:
            if p.poll() is None:p.terminate()
        for p in jobs:
            try:p.wait(timeout=5)
            except subprocess.TimeoutExpired:p.kill();p.wait()
        for log in logs:log.close()
    reports=[json.loads((root/f"agent_{i}.json").read_text()) for i in range(N)]
    if len({r["pid"] for r in reports})!=N:raise ValueError("independent process identity mismatch")
    if drop:
        ok=(all(p.returncode!=0 for p in jobs) and all(not r["passed"] for r in reports)
            and reports[0]["suppressed_rounds"]==[3] and all("deadline" in r.get("failure","") for r in reports))
        return dict(passed=ok,controlled_missing_message=True,agent_results=reports)
    trace=np.stack([r["trace"] for r in reports],axis=1)
    mean=values.mean(axis=0)
    # Independent centralized oracle checks every received value and round.
    oracle=[values]
    for _ in range(ROUNDS):
        old=oracle[-1];oracle.append((old+np.roll(old,1,axis=0)+np.roll(old,-1,axis=0))/3.)
    parity=np.allclose(trace,np.asarray(oracle),rtol=0,atol=1e-12)
    receipt_parity=all(np.allclose(m["values"],oracle[m["round"]][m["sender"]],rtol=0,atol=1e-12)
                       for r in reports for m in r["receipts"])
    error=float(np.linalg.norm(trace[-1]-mean,axis=-1).max())
    ok=(all(p.returncode==0 and r["passed"] for p,r in zip(jobs,reports, strict=False)) and parity and receipt_parity
        and np.allclose(trace.mean(axis=1),mean,rtol=0,atol=1e-10) and error<=.01)
    return dict(passed=bool(ok),independent_processes=N,rounds=ROUNDS,snapshots=SAMPLES,
        neighbor_messages_received=sum(len(r["receipts"]) for r in reports),oracle_parity=bool(parity),
        receipt_parity=bool(receipt_parity),max_final_error_m=error,agent_results=reports)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path)
    p.add_argument("--agent",type=int);p.add_argument("--input",type=Path);p.add_argument("--output",type=Path)
    p.add_argument("--drop",action="store_true");a=p.parse_args()
    if os.environ.get("ROS_DOMAIN_ID")!="182" or os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE")!="LOCALHOST":
        p.error("isolated localhost ROS2 graph required")
    if a.agent is not None:return worker(a.agent,a.input,a.output,a.drop)
    if a.out is None:p.error("--out required")
    a.out.mkdir(parents=True,exist_ok=True)
    report=dict(passed=False,physical_dynnav_trials=0,actuation_commanded=False,scope="Original recorded physical poses replayed into independent localhost ROS2 DDS processes. Controlled message omission is a software test, not a physical fault label. No BFT, real network or navigation efficacy claim.")
    try:
        values,source=acquire();report["source"]=source
        report["honest"]=trial(a.out/"honest",values,False)
        report["missing_message"]=trial(a.out/"missing_message",values,True)
        report["passed"]=report["honest"]["passed"] and report["missing_message"]["passed"]
    except Exception as e:report["failure"]=f"{type(e).__name__}: {e}"
    (a.out/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(json.dumps({k:({x:y for x,y in v.items() if x!="agent_results"} if k in ("honest","missing_message") else v) for k,v in report.items() if k!="source"},indent=2))
    return 0 if report["passed"] else 1

if __name__=="__main__":raise SystemExit(main())
