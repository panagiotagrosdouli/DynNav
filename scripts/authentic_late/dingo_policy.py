"""C20 descriptive motion disagreement and C21/C22 actual offline supervised policy training."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT=Path(__file__).resolve().parents[2]

def load(path,name):
    spec=importlib.util.spec_from_file_location(name,ROOT/path)
    m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m
    spec.loader.exec_module(m)
    return m

def history_windows(seq,indices,lo,hi,window=8):
    """Preserve original interval adjacency after rejected measurements."""
    seq=np.asarray(seq)
    indices=np.asarray(indices)
    if seq.ndim!=2 or seq.shape[1]!=6 or not np.isfinite(seq).all() or np.any(seq[:,5]<=0):
        raise ValueError("Invalid aligned motion rows")
    if indices.shape!=(len(seq),) or not np.issubdtype(indices.dtype,np.integer) or np.any(np.diff(indices)<=0):
        raise ValueError("Invalid original interval indices")
    if not 0<=lo<hi<=len(seq) or type(window) is not int or window<1:
        raise ValueError("Invalid temporal split")
    X=[];Y=[];prev=[];difficulty=[]
    for i in range(lo+window,hi):
        if indices[i]-indices[i-window]!=window:
            continue
        h=seq[i-window:i]
        X.append((h[:,:3]/h[:,5:6]).flatten())
        Y.append(seq[i,3:5])
        prev.append(seq[i-1,3:5])
        difficulty.append(float(np.mean(np.abs(h[:,2]/h[:,5]))))
    if not X:
        raise ValueError("No consecutive history windows in split")
    out=tuple(np.asarray(x,dtype=np.float32) for x in (X,Y,prev,difficulty))
    if not all(np.isfinite(x).all() for x in out):
        raise ValueError("Nonfinite history features")
    return out

def main():
    import torch
    from torch import nn
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("bag",type=Path);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    digest=hashlib.sha256(a.bag.read_bytes()).hexdigest()
    if digest!="df4abb923df1bb1ff46326abab8667188f4bc17e7ae12ea16905e9d632470c58":
        raise ValueError("Original Dingo bag checksum changed")
    source=load("contributions/13_latent_world_model/experiments/train_real_dingo_action_dynamics.py","native_dingo_reader")
    odom,commands=source.read_original_bag(a.bag)
    seq,indices=source.aligned_steps(odom,commands,return_indices=True)
    # Predict the historical command from prior body motion only. No current
    # or future command, future odometry, map or goal included in inputs.
    n=len(seq);window=8
    split={"train":(0,int(.65*n)),"validation":(int(.65*n),int(.8*n)),"test":(int(.8*n),n)}
    pieces={}
    for name,(lo,hi) in split.items():
        pieces[name]=history_windows(seq,indices,lo,hi,window)
    X,Y,_,D=pieces["train"];mu=X.mean(0);sd=np.maximum(X.std(0),1e-5)
    ym=Y.mean(0);ys=np.maximum(Y.std(0),1e-5)
    torch.set_num_threads(2)
    def score(yhat,y):
        return {"linear_rmse_m_s":float(np.sqrt(np.mean((yhat[:,0]-y[:,0])**2))),"angular_rmse_rad_s":float(np.sqrt(np.mean((yhat[:,1]-y[:,1])**2)))}
    result={}
    for seed in (2026,2027,2028):
        result[str(seed)]={}
        for name in ("uniform","curriculum"):
            torch.manual_seed(seed);rng=np.random.default_rng(seed)
            model=nn.Sequential(nn.Linear(X.shape[1],32),nn.Tanh(),nn.Linear(32,32),nn.Tanh(),nn.Linear(32,2))
            opt=torch.optim.Adam(model.parameters(),lr=.002)
            x=torch.tensor((X-mu)/sd);y=torch.tensor((Y-ym)/ys)
            order=np.argsort(D,kind="stable")
            losses=[];best=None;bestloss=float("inf")
            for epoch in range(12):
                # Same 40 gradient steps, batch size and architecture per epoch.
                frac=min(1.,.35+.65*epoch/5) if name=="curriculum" else 1.
                pool=order[:max(64,int(frac*len(order)))]
                for _ in range(40):
                    i=rng.choice(pool,64,replace=True)
                    loss=((model(x[i])-y[i])**2).mean()
                    if not torch.isfinite(loss):
                        raise ValueError("Nonfinite training loss")
                    opt.zero_grad();loss.backward();opt.step()
                vx,vy,_,_=pieces["validation"]
                with torch.no_grad():
                    val=float(((model(torch.tensor((vx-mu)/sd))-torch.tensor((vy-ym)/ys))**2).mean())
                if not math.isfinite(val):
                    raise ValueError("Nonfinite validation loss")
                losses.append(val)
                if val<bestloss:
                    bestloss=val;best={k:v.detach().clone() for k,v in model.state_dict().items()}
            model.load_state_dict(best)
            tx,ty,previous,_=pieces["test"]
            with torch.no_grad():pred=model(torch.tensor((tx-mu)/sd)).numpy()*ys+ym
            result[str(seed)][name]={"test":score(pred,ty),"validation_mse":losses,"gradient_steps":480}
            torch.save({"state_dict":best,"x_mean":mu.tolist(),"x_std":sd.tolist(),"y_mean":ym.tolist(),"y_std":ys.tolist()},a.out/f"{name}_{seed}.pt")
    # C20 event descriptions on independently observed command/odometry
    # discrepancies. No causal labels are invented and VLM is not called.
    expl=load("contributions/20_multimodal_failure_explainer/multimodal_failure_explainer.py","native_failure_explainer")
    engine=expl.MultimodalFailureExplainer(use_vlm=False,use_causal=False)
    error=np.abs(seq[:,0]/seq[:,5]-seq[:,3])
    lo,hi=split["train"];threshold=float(np.quantile(error[lo:hi],.95))
    lo,hi=split["test"];ix=np.flatnonzero(error[lo:hi]>threshold)+lo
    descriptions=[]
    for i in ix[:30]:
        # Original aligned_steps omits absolute timestamp and world pose.
        # Report relative body-motion proxy only; no fabricated scene or cause.
        vx=float(seq[i,0]/seq[i,5]);vy=float(seq[i,1]/seq[i,5])
        descriptions.append({"aligned_step_index":int(i),"original_interval_index":int(indices[i]),"observed_body_velocity_m_s":[vx,vy],"recorded_command_m_s":float(seq[i,3]),"absolute_disagreement_m_s":float(error[i]),"root_cause":None,"status":"unlabeled discrepancy; cause unknown"})
    # Exercise original text report only on a documented diagnostic condition,
    # with explicit missing location/time; do not emit its unsupported advice.
    if not descriptions: raise RuntimeError("No heldout discrepancy events")
    d=descriptions[0]
    event=expl.FailureEvent(expl.FailureType.SENSOR_FAULT,float("nan"),(float("nan"),float("nan")),tuple(d["observed_body_velocity_m_s"]))
    raw=engine.explain(event)
    adapter_audit={"original_rule_based_report_requires_location_and_failure_type":True,"causal_disabled":not engine.use_causal,"vlm_disabled":not engine.use_vlm,"original_root_cause_count":len(raw.root_causes),"original_report_not_retained_as_truth":True}
    tx,ty,prev,_=pieces["test"]
    report={"source":{"url":"https://www.ipb.uni-bonn.de/html/projects/localization_benchmark/data/bagfiles_no_cams/dynamics_0.bag","sha256":digest,"odom_messages":len(odom),"command_messages":len(commands),"aligned_steps":n},"splits":split,"windows_require_consecutive_original_intervals":True,"samples":{k:len(v[0]) for k,v in pieces.items()},"C20":{"train_95th_percentile_disagreement_m_s":threshold,"test_discrepancies":len(ix),"test_steps":hi-lo,"examples":descriptions,"adapter_audit":adapter_audit,"scope":"real command/odometry discrepancies; no labeled failure, causal truth or multimodal VLM validation"},"C21_C22":{"scope":"actual offline supervised command prediction, NOT PPO and NOT a closed-loop navigation policy; existing PPO simulation is separate","seeds":result,"last_command_persistence":score(prev,ty),"training_mean":score(np.broadcast_to(ym,ty.shape),ty),"difficulty":"mean absolute past angular velocity; fixed equal update budgets","physical_robot_trials":0}}
    (a.out/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print("AUTHENTIC_DINGO_RESULT "+json.dumps({**report,"C20":{k:v for k,v in report["C20"].items() if k!="examples"}},allow_nan=False),flush=True)

if __name__=="__main__":main()
