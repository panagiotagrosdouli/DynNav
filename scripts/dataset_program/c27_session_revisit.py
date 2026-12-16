"""Predeclared session-disjoint observed-revisit prediction on MR.CLAM mirrors.

No observed revisit is not evidence that returning was impossible.
No causal intervention or C00/C27 theorem validation is claimed.
"""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path
from urllib.request import urlopen

import numpy as np

REPO="OriginalPou/Probabilistic-Robotics-Algorithms-Sequential-Analysis-SSM"
REV="ed4ef56e801cf841752f32c25481542f857d2837"
SOURCES=[
    dict(session=4,robot=3,path="0.Dataset0/Groundtruth.dat",bytes=4812695,
         blob="0a58f51ae0b4dafbfaea747ea3563980993fec86",split="fit"),
    dict(session=9,robot=3,path="0.Dataset1/Groundtruth.dat",bytes=7206122,
         blob="a3fee36036087ce31443ea1b530150176835d379",split="test"),
]
# Freeze before acquisition. Same protocol for both sessions.
PAST=10
FUTURE=30
STRIDE=40
RADIUS=.30
MAX_GAP=.25


def load(source):
    url=f"https://raw.githubusercontent.com/{REPO}/{REV}/{source['path']}"
    with urlopen(url,timeout=120) as f:
        raw=f.read(source["bytes"]+1)
    blob=hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
    if len(raw)!=source["bytes"] or blob!=source["blob"]:
        raise ValueError("source mismatch")
    table=np.loadtxt(io.BytesIO(raw))
    if (table.ndim!=2 or table.shape[1]!=4 or not np.isfinite(table).all()
            or not (np.diff(table[:,0])>0).all()):
        raise ValueError("unexpected pose data")
    return table,dict(**source,url=url,sha256=hashlib.sha256(raw).hexdigest(),raw_rows=len(table))


def cases(table, diagnostics=None):
    t=table[:,0]
    start=math.ceil(t[0])+1
    end=math.floor(t[-1])-1
    ts=np.arange(start,end+1)
    indices=np.searchsorted(t,ts,side="left")
    if not ((indices>0)&(indices<len(t))).all():
        raise ValueError("missing brackets")
    # Count every raw interval in the window, not just integer-sample brackets.
    gap_prefix=np.r_[0,np.cumsum(np.diff(t)>MAX_GAP)]
    counts=dict(candidate_windows=0,excluded_gap=0,excluded_already_home=0,retained=0)
    points=np.column_stack([np.interp(ts,t,table[:,j]) for j in (1,2)])
    rows=[]
    for i in range(PAST,len(ts)-FUTURE,STRIDE):
        counts["candidate_windows"]+=1
        if gap_prefix[indices[i+FUTURE]]!=gap_prefix[indices[i-PAST]-1]:
            counts["excluded_gap"]+=1
            continue
        home=points[i-PAST]
        d=float(np.linalg.norm(points[i]-home))
        if d<=RADIUS:
            counts["excluded_already_home"]+=1
            continue
        traveled=float(np.linalg.norm(np.diff(points[i-PAST:i+1],axis=0),axis=1).sum())
        last=float(np.linalg.norm(points[i]-points[i-1]))
        change=d-float(np.linalg.norm(points[i-1]-home))
        # Evaluation-only proxy from 1 Hz interpolation, not continuous return feasibility.
        future=float(np.linalg.norm(points[i+1:i+FUTURE+1]-home,axis=1).min())
        rows.append(dict(time_s=int(ts[i]),features=[d,traveled,last,change],
                         observed_min_return_distance_m=future,label=int(future<=RADIUS)))
    counts["retained"]=len(rows)
    if diagnostics is not None:
        diagnostics.update(counts)
    return rows


def metrics(y,p):
    from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
    return dict(n=len(y),positive=int(y.sum()),brier=float(brier_score_loss(y,p)),
                roc_auc=float(roc_auc_score(y,p)) if len(set(y))==2 else None,
                average_precision=float(average_precision_score(y,p)) if len(set(y))==2 else None)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    datasets=[]
    manifest=[]
    case_diagnostics=[]
    for src in SOURCES:
        table,meta=load(src)
        counts={}
        rows=cases(table,counts)
        case_diagnostics.append(counts)
        datasets.append(rows)
        manifest.append(meta)
    result=dict(scope="observed revisit only; two recording sessions, same robot identity, preprocessed mirror",
                physical_robot_trials=0,source_repository=REPO,source_revision=REV,sources=manifest,
                protocol=dict(past_s=PAST,future_s=FUTURE,stride_s=STRIDE,radius_m=RADIUS,max_gap_s=MAX_GAP),
                cases=datasets,metrics={},causal_hazard_labels=False,
                case_diagnostics=case_diagnostics,protocol_revision="raw_gap_integrity_v2",
                label_scope="1 Hz interpolated observed-revisit proxy; not continuous return feasibility")
    train,test=datasets
    y=np.array([r["label"] for r in train])
    yt=np.array([r["label"] for r in test])
    result["class_support"]={"fit":len(y),"fit_positive":int(y.sum()),
                             "test":len(yt),"test_positive":int(yt.sum())}
    # Retain a blocked result, do not tune the protocol to manufacture positives.
    if len(y)<10 or len(yt)<10 or len(set(y))!=2 or len(set(yt))!=2:
        result.update(passed=False,blocker="insufficient two-class support")
    else:
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler
        x=np.array([r["features"] for r in train])
        xt=np.array([r["features"] for r in test])
        result["metrics"]["fit_prevalence"]=metrics(yt,np.full(len(yt),y.mean()))
        for name,cols in (("distance_only",[0]),("motion_history",[0,1,2,3])):
            model=make_pipeline(StandardScaler(),LogisticRegression(C=1.,max_iter=1000,random_state=2026))
            model.fit(x[:,cols],y)
            pred=model.predict_proba(xt[:,cols])[:,1]
            result["metrics"][name]=metrics(yt,pred)
            result["metrics"][name]["probabilities"]=pred.tolist()
        result["passed"]=True
    (a.out/"c27_session_revisit.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k!="cases"}))
    return 0 if result["passed"] else 1


if __name__=="__main__":
    raise SystemExit(main())
